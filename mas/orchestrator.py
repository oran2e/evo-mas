"""Orchestrator: routing, decomposition and bounded Contract-Net delegation.

This module implements the control plane described in ``architecture.md`` §5:

1. **Route first** — single-agent by default; fan-out only when subtasks are
   genuinely independent or need named specialisation.
2. **Decompose** — one structured-output LLM call that produces subtasks with
   ``done_when`` predicates; subtasks lacking predicates are rejected.
3. **Bounded Contract-Net** — announce → bid → award → report, with hard caps
   on depth (2), total subtasks (12) and rounds (3).

No shell, network or untrusted code executes. The orchestrator reuses the
existing ``run_agent`` loop for each worker and the existing verifier for each
subtask. All LLM interactions go through the same ``Budget`` and ``FakeLLM``
interfaces as the single-agent baseline, so the entire flow is testable offline.
"""
from __future__ import annotations

import copy
import json
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from mas.agent import run_agent
from mas.llm import Budget, BudgetExceeded, LLMError, Reply
from mas.tools.fs import FileTools

# ── Bounded caps (architecture.md §5) ────────────────────────────────────────
MAX_DEPTH = 2
MAX_SUBTASKS = 12
MAX_ROUNDS = 3
BID_FLOOR = 0.3

DECOMPOSE_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "decompose",
            "description": "Decompose a goal into independent subtasks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subtasks": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "goal": {"type": "string"},
                                "artifact": {"type": "string"},
                                "inputs": {"type": "array", "items": {"type": "string"}},
                                "done_when": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "kind": {"type": "string"},
                                            "path": {"type": "string"},
                                            "text": {"type": "string"},
                                        },
                                    },
                                },
                            },
                            "required": ["goal", "artifact", "inputs", "done_when"],
                        },
                    }
                },
                "required": ["subtasks"],
            },
        },
    }
]

BID_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "bid",
            "description": "Bid on a subtask.",
            "parameters": {
                "type": "object",
                "properties": {
                    "score": {"type": "number"},
                    "rationale": {"type": "string"},
                },
                "required": ["score", "rationale"],
            },
        },
    }
]


# ── Routing ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RoutingDecision:
    """The topology chosen for a task."""
    topology: str  # "single" | "fan_out" | "specialists"
    reason: str


def route(
    goal: str,
    *,
    has_inputs: bool = False,
    max_subtasks_hint: int = 0,
) -> RoutingDecision:
    """Decide the execution topology before any LLM call.

    The default is **single-agent** because multi-agent adds failure surface
    and turns, and both graded metrics punish that (MAST F2). Fan-out is only
    chosen when the goal explicitly references multiple independent artifacts
    or clearly parallel sub-goals.

    This is a heuristic pre-filter, not a claim about model capability. The
    honest gate is the Phase 3 comparison: multi-agent ships only if
    ``TCR_multi >= TCR_base`` and ``Time_multi < Time_base``.
    """
    # Heuristic markers for genuine parallelism.
    # ``并`` is deliberately excluded — it appears in sequential goals like
    # "计算...并将结果写入" far more often than in genuine parallel instructions.
    parallel_markers = ("分别", "各自", "同时", "两条", "两个文件", "两个产物")
    multi_artifact_markers = ("以及", "并写出", "再写")
    if any(marker in goal for marker in parallel_markers):
        return RoutingDecision("fan_out", "goal references parallel sub-goals")
    if max_subtasks_hint >= 2 and any(marker in goal for marker in multi_artifact_markers):
        return RoutingDecision("fan_out", "goal references multiple artifacts")
    return RoutingDecision("single", "single artifact, no parallelism detected")


# ── Decomposition ────────────────────────────────────────────────────────────

@dataclass
class Subtask:
    """A decomposed sub-task with its own done_when predicates."""
    goal: str
    artifact: str
    inputs: list[str]
    done_when: list[dict[str, Any]]
    assignee: str | None = None
    status: str = "pending"  # pending | running | done | failed
    depth: int = 0


class DecomposeError(ValueError):
    """Invalid decomposition output."""


def _validate_predicate(predicate: Any) -> dict[str, Any]:
    if not isinstance(predicate, dict):
        raise DecomposeError("predicate must be an object")
    kind = predicate.get("kind")
    if kind not in {"file_exists", "file_contains", "no_conflict_marker"}:
        raise DecomposeError(f"unsupported predicate kind: {kind}")
    if not isinstance(predicate.get("path"), str) or not predicate["path"]:
        raise DecomposeError("predicate path required")
    result = {"kind": kind, "path": predicate["path"]}
    if kind == "file_contains":
        text = predicate.get("text")
        if not isinstance(text, str) or not text.strip():
            raise DecomposeError("file_contains requires non-empty text")
        result["text"] = text
    return result


def _validate_subtask(raw: Any, *, depth: int = 1) -> Subtask:
    if not isinstance(raw, dict):
        raise DecomposeError("subtask must be an object")
    goal = raw.get("goal")
    artifact = raw.get("artifact")
    inputs = raw.get("inputs", [])
    done_when = raw.get("done_when", [])
    if not isinstance(goal, str) or not goal.strip():
        raise DecomposeError("subtask goal must be a non-empty string")
    if not isinstance(artifact, str) or not artifact.strip():
        raise DecomposeError("subtask artifact must be a non-empty string")
    if not isinstance(inputs, list) or not all(
        isinstance(f, str) for f in inputs
    ):
        raise DecomposeError("subtask inputs must be a list of strings")
    if not isinstance(done_when, list) or not done_when:
        raise DecomposeError("subtask must have at least one done_when predicate")
    predicates = [_validate_predicate(p) for p in done_when]
    # Content predicate required (architecture.md A1).
    has_content = any(
        p["kind"] in {"file_contains", "no_conflict_marker"} and p["path"] == artifact
        for p in predicates
    )
    if not has_content:
        raise DecomposeError("subtask artifact requires a content predicate")
    return Subtask(
        goal=goal, artifact=artifact, inputs=list(inputs),
        done_when=predicates, depth=depth,
    )


def parse_decomposition(reply: Reply, *, depth: int = 1) -> list[Subtask]:
    """Extract and validate subtasks from a decompose LLM reply."""
    if not reply.tool_calls:
        raise DecomposeError("decompose reply has no tool calls")
    call = reply.tool_calls[0]
    if call.name != "decompose":
        raise DecomposeError(f"expected decompose call, got {call.name}")
    try:
        args = json.loads(call.arguments)
    except (ValueError, TypeError):
        raise DecomposeError("decompose arguments are not valid JSON") from None
    raw_subtasks = args.get("subtasks")
    if not isinstance(raw_subtasks, list) or not raw_subtasks:
        raise DecomposeError("decompose must produce at least one subtask")
    if len(raw_subtasks) > MAX_SUBTASKS:
        raise DecomposeError(f"decompose produced too many subtasks (>{MAX_SUBTASKS})")
    return [_validate_subtask(s, depth=depth) for s in raw_subtasks]


# ── Bidding ──────────────────────────────────────────────────────────────────

@dataclass
class Bid:
    """A worker's bid on a subtask."""
    worker_id: str
    score: float
    rationale: str


class BidError(ValueError):
    """Invalid bid output."""


def parse_bid(reply: Reply, worker_id: str) -> Bid:
    """Extract and validate a bid from an LLM reply."""
    if not reply.tool_calls:
        raise BidError("bid reply has no tool calls")
    call = reply.tool_calls[0]
    if call.name != "bid":
        raise BidError(f"expected bid call, got {call.name}")
    try:
        args = json.loads(call.arguments)
    except (ValueError, TypeError):
        raise BidError("bid arguments are not valid JSON") from None
    score = args.get("score")
    rationale = args.get("rationale")
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise BidError("bid score must be a number")
    if not 0.0 <= float(score) <= 1.0:
        raise BidError("bid score must be in [0, 1]")
    if not isinstance(rationale, str) or not rationale.strip():
        raise BidError("bid rationale must be a non-empty string")
    return Bid(worker_id=worker_id, score=float(score), rationale=rationale)


def award(bids: Sequence[Bid]) -> Bid | None:
    """Select the winning bid, or None if no bid exceeds the floor."""
    eligible = [b for b in bids if b.score >= BID_FLOOR]
    if not eligible:
        return None
    return max(eligible, key=lambda b: b.score)


# ── Orchestrator ─────────────────────────────────────────────────────────────

@dataclass
class OrchestratorResult:
    """The result of an orchestrated task."""
    topology: str
    subtask_count: int
    passed: bool
    failure_class: str | None
    subtask_results: list[dict[str, Any]] = field(default_factory=list)
    routing_reason: str = ""
    decompose_calls: int = 0
    bid_calls: int = 0
    worker_calls: int = 0
    total_calls: int = 0
    elapsed_s: float = 0.0
    trace: list[dict[str, Any]] = field(default_factory=list)


def run_orchestrated(
    goal: str,
    artifact: str,
    inputs: list[str],
    llm: Any,
    tools: FileTools,
    budget: Budget,
    verifier: Callable[[], list[dict]],
    *,
    max_turns: int = 8,
    max_calls: int = 8,
    max_tokens: int = 32_000,
    max_repairs: int = 1,
    max_output_tokens: int = 1024,
    worker_ids: Sequence[str] = ("worker_a", "worker_b"),
    routing: RoutingDecision | None = None,
    progress: Callable[[dict], None] | None = None,
) -> OrchestratorResult:
    """Run a task through the orchestrator with routing and bounded delegation.

    When the routing decision is ``single`` (the default), this delegates
    directly to ``run_agent`` — the same code path as the P2 baseline. When
    ``fan_out`` or ``specialists``, it decomposes, bids, awards and supervises.

    The orchestrator shares one ``Budget`` across all phases (decompose, bid,
    workers). This ensures matched-budget comparisons: a multi-agent run cannot
    silently use more tokens than a single-agent run.
    """
    started = time.monotonic()
    decision = routing or route(goal, has_inputs=bool(inputs))

    if decision.topology == "single":
        result = run_agent(
            goal, artifact, inputs, llm, tools, budget, verifier,
            max_turns=max_turns, max_repairs=max_repairs,
            max_output_tokens=max_output_tokens, progress=progress,
        )
        return OrchestratorResult(
            topology="single",
            subtask_count=0,
            passed=result["passed"],
            failure_class=result["failure_class"],
            routing_reason=decision.reason,
            worker_calls=result["calls"],
            total_calls=result["calls"],
            elapsed_s=result["elapsed_s"],
            trace=result.get("trace", []),
        )

    # ── Fan-out / specialists path ───────────────────────────────────────────
    trace: list[dict[str, Any]] = []
    subtask_results: list[dict[str, Any]] = []
    decompose_calls = 0
    bid_calls = 0
    worker_calls = 0

    try:
        # 1. Decompose
        decompose_messages = [
            {"role": "system", "content": (
                "你是任务分解器。将目标分解为独立的子任务，每个子任务必须有明确的产物文件"
                "和至少一个验证谓词。不要执行任何工具，只调用 decompose 返回结果。"
            )},
            {"role": "user", "content": json.dumps(
                {"goal": goal, "artifact": artifact, "inputs": inputs},
                ensure_ascii=False,
            )},
        ]
        from mas.llm import estimate_prompt_tokens
        est = estimate_prompt_tokens(decompose_messages, DECOMPOSE_SCHEMA)
        if est + max_output_tokens > budget.remaining_tokens:
            raise BudgetExceeded("token budget insufficient for decompose")
        reply = llm.complete(
            copy.deepcopy(decompose_messages),
            copy.deepcopy(DECOMPOSE_SCHEMA),
            budget, max_output_tokens=max_output_tokens,
        )
        decompose_calls = budget.calls
        subtasks = parse_decomposition(reply, depth=1)
        trace.append({
            "event": "decompose", "subtask_count": len(subtasks),
            "calls": decompose_calls,
        })

        if len(subtasks) > MAX_SUBTASKS:
            raise DecomposeError(f"too many subtasks: {len(subtasks)} > {MAX_SUBTASKS}")

        # 2. For each subtask: announce → bid → award → execute
        for idx, subtask in enumerate(subtasks):
            # Bidding phase
            bids: list[Bid] = []
            for wid in worker_ids:
                bid_messages = [
                    {"role": "system", "content": (
                        "你是任务竞标者。评估你是否适合执行给定子任务，"
                        "返回 0 到 1 的分数和一句话理由。"
                    )},
                    {"role": "user", "content": json.dumps(
                        {"subtask_goal": subtask.goal, "worker_id": wid},
                        ensure_ascii=False,
                    )},
                ]
                bid_reply = llm.complete(
                    copy.deepcopy(bid_messages),
                    copy.deepcopy(BID_SCHEMA),
                    budget, max_output_tokens=256,
                )
                bid_calls = budget.calls - decompose_calls
                try:
                    bids.append(parse_bid(bid_reply, wid))
                except BidError:
                    bids.append(Bid(wid, 0.0, "invalid_bid"))

            winner = award(bids)
            trace.append({
                "event": "bidding", "subtask_idx": idx,
                "bids": [{"worker": b.worker_id, "score": b.score} for b in bids],
                "winner": winner.worker_id if winner else None,
            })

            # Execute the subtask
            sub_workspace = tools.root / f"subtask_{idx:02d}"
            sub_workspace.mkdir(parents=True, exist_ok=True)
            sub_tools = FileTools(sub_workspace, writable_paths=(subtask.artifact,))
            sub_grader = FileTools(sub_workspace, max_output=1_000_000)

            # Set up input files in the sub-workspace
            for inp in subtask.inputs:
                src = tools.root / inp
                if src.exists():
                    (sub_workspace / inp).parent.mkdir(parents=True, exist_ok=True)
                    (sub_workspace / inp).write_text(
                        src.read_text(encoding="utf-8"), encoding="utf-8",
                    )

            def sub_verifier(st=subtask, grader=sub_grader) -> list[dict]:
                checks = []
                artifact_content = grader.read(st.artifact)
                checks.append({"kind": "artifact_nonempty", "path": st.artifact,
                              "passed": artifact_content.ok and bool(artifact_content.stdout.strip())})
                for predicate in st.done_when:
                    result = grader.read(predicate["path"])
                    kind = predicate["kind"]
                    if kind == "file_exists":
                        passed = result.ok
                    elif kind == "file_contains":
                        passed = result.ok and predicate.get("text", "") in result.stdout
                    else:
                        passed = result.ok and not any(
                            marker in result.stdout
                            for marker in ("<<<<<<<", "=======", ">>>>>>>")
                        )
                    checks.append({**predicate, "passed": passed,
                                 "reason": "ok" if passed else "predicate_miss"})
                return checks

            worker_result = run_agent(
                subtask.goal, subtask.artifact, subtask.inputs,
                llm, sub_tools, budget, sub_verifier,
                max_turns=max_turns, max_repairs=max_repairs,
                max_output_tokens=max_output_tokens,
            )
            worker_calls = budget.calls

            subtask_results.append({
                "idx": idx,
                "goal": subtask.goal,
                "artifact": subtask.artifact,
                "assignee": winner.worker_id if winner else "orchestrator",
                "passed": worker_result["passed"],
                "failure_class": worker_result["failure_class"],
                "calls": worker_result["calls"],
                "elapsed_s": worker_result["elapsed_s"],
            })
            trace.append({
                "event": "subtask_complete", "idx": idx,
                "passed": worker_result["passed"],
                "calls": worker_result["calls"],
            })

            if progress is not None:
                progress({
                    "event": "subtask", "idx": idx,
                    "passed": worker_result["passed"],
                    "total_subtasks": len(subtasks),
                })

        # 3. Collect subtask artifacts into the root workspace so the
        #    caller-supplied verifier can see them.
        for idx, r in enumerate(subtask_results):
            if not r["passed"]:
                continue
            sub_ws = tools.root / f"subtask_{idx:02d}"
            src = sub_ws / r["artifact"]
            if src.exists():
                dst = tools.root / r["artifact"]
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

        # 4. Final verification on the primary artifact
        final_checks = verifier()
        all_passed = all(c.get("passed") for c in final_checks)

        # Also check that all subtasks passed
        all_subtasks_passed = all(r["passed"] for r in subtask_results)
        overall_passed = all_passed and all_subtasks_passed

    except BudgetExceeded:
        return OrchestratorResult(
            topology=decision.topology,
            subtask_count=len(subtask_results),
            passed=False,
            failure_class="budget_exceeded",
            subtask_results=subtask_results,
            routing_reason=decision.reason,
            decompose_calls=decompose_calls,
            bid_calls=bid_calls,
            worker_calls=worker_calls,
            total_calls=budget.calls,
            elapsed_s=time.monotonic() - started,
            trace=trace,
        )
    except (LLMError, DecomposeError) as error:
        return OrchestratorResult(
            topology=decision.topology,
            subtask_count=len(subtask_results),
            passed=False,
            failure_class=type(error).__name__.lower(),
            subtask_results=subtask_results,
            routing_reason=decision.reason,
            decompose_calls=decompose_calls,
            bid_calls=bid_calls,
            worker_calls=worker_calls,
            total_calls=budget.calls,
            elapsed_s=time.monotonic() - started,
            trace=trace,
        )

    return OrchestratorResult(
        topology=decision.topology,
        subtask_count=len(subtask_results),
        passed=overall_passed,
        failure_class=None if overall_passed else "subtask_failed",
        subtask_results=subtask_results,
        routing_reason=decision.reason,
        decompose_calls=decompose_calls,
        bid_calls=bid_calls,
        worker_calls=worker_calls,
        total_calls=budget.calls,
        elapsed_s=time.monotonic() - started,
        trace=trace,
    )
