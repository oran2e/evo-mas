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
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

from mas.agent import run_agent
from mas.llm import (
    Budget,
    BudgetExceeded,
    LLMError,
    Reply,
    ToolCall,
    estimate_prompt_tokens,
)
from mas.tools.fs import _WINDOWS_RESERVED_NAMES, FileTools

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
            "description": (
                "Decompose into independent subtasks using only the declared inputs. "
                "Exactly one subtask must produce the requested top-level artifact. "
                "Every artifact needs file_contains or no_conflict_marker validation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "subtasks": {
                        "type": "array",
                        "minItems": 1,
                        "maxItems": MAX_SUBTASKS,
                        "items": {
                            "type": "object",
                            "properties": {
                                "goal": {"type": "string"},
                                "artifact": {"type": "string"},
                                "inputs": {"type": "array", "items": {"type": "string"}},
                                "done_when": {
                                    "type": "array",
                                    "minItems": 1,
                                    "maxItems": 63,
                                    "description": (
                                        "Include file_contains or no_conflict_marker on the artifact. "
                                        "Paths must be the artifact or declared inputs. "
                                        "file_contains requires non-empty literal text; "
                                        "do not invent predicate kinds or unknown expected contents."
                                    ),
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "kind": {
                                                "type": "string",
                                                "enum": ["file_exists", "file_contains", "no_conflict_marker"],
                                            },
                                            "path": {"type": "string"},
                                            "text": {"type": "string"},
                                        },
                                        "required": ["kind", "path"],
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
    # The Chinese conjunction bing (U+5E76, "and") is deliberately excluded; it occurs in sequential goals like
    # "calculate ... and write the result" far more often than in genuine parallel instructions.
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
    """Invalid decomposition output with an allowlisted public diagnostic."""

    def __init__(self, message: str, *, code: str = "invalid_decomposition") -> None:
        super().__init__(message)
        self.code = code if code in {
            "unsupported_predicate", "missing_final_artifact",
        } else "invalid_decomposition"


class _SafetyError(ValueError):
    pass


class _VerifierError(ValueError):
    pass


def _safe_path(value: Any) -> str:
    if (
        not isinstance(value, str) or not 1 <= len(value) <= 512
        or "\\" in value or PureWindowsPath(value).drive or value.startswith("/")
        or any(
            part in {"", ".", ".."} or part.endswith((" ", "."))
            or part.split(".", 1)[0].strip().upper() in _WINDOWS_RESERVED_NAMES
            or any(c in ':<>"|?*' or ord(c) < 32 or ord(c) == 127 for c in part)
            for part in value.split("/")
        )
    ):
        raise DecomposeError("path must be a canonical safe relative filename")
    return value


def _object_arguments(reply: Reply, name: str, error_type: type[ValueError]) -> dict:
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("non-finite JSON number")

    if (
        not isinstance(reply, Reply) or len(reply.tool_calls) != 1
        or not isinstance(reply.tool_calls[0], ToolCall)
        or reply.tool_calls[0].name != name
    ):
        raise error_type(f"expected exactly one {name} call")
    arguments = reply.tool_calls[0].arguments
    if not isinstance(arguments, str) or len(arguments) > 128_000:
        raise error_type("arguments must be bounded JSON text")
    try:
        args = json.loads(arguments, object_pairs_hook=object_pairs,
                          parse_constant=invalid_constant)
    except (ValueError, TypeError, RecursionError):
        raise error_type("arguments are not valid JSON") from None
    if not isinstance(args, dict):
        raise error_type("arguments must be a JSON object")
    return args


def _validate_predicate(predicate: Any) -> dict[str, Any]:
    if not isinstance(predicate, dict):
        raise DecomposeError("predicate must be an object")
    kind = predicate.get("kind")
    if not isinstance(kind, str) or kind not in {
        "file_exists", "file_contains", "no_conflict_marker",
    }:
        raise DecomposeError("unsupported predicate kind", code="unsupported_predicate")
    if not isinstance(predicate.get("path"), str) or not predicate["path"]:
        raise DecomposeError("predicate path required")
    result = {"kind": kind, "path": _safe_path(predicate["path"])}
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
    artifact = _safe_path(artifact)
    inputs = [_safe_path(path) for path in inputs]
    if len(inputs) > 64 or len(done_when) > 63 or len(goal) > 8000:
        raise DecomposeError("subtask fields exceed limits")
    if Path(artifact).suffix.lower() not in {".md", ".txt"}:
        raise DecomposeError("artifact must be a writable text file")
    predicates = [_validate_predicate(p) for p in done_when]
    if any(p["path"] not in {artifact, *inputs} for p in predicates):
        raise DecomposeError("predicate path is not declared by the subtask")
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
    args = _object_arguments(reply, "decompose", DecomposeError)
    if type(depth) is not int or not 1 <= depth <= MAX_DEPTH:
        raise DecomposeError("invalid subtask depth")
    raw_subtasks = args.get("subtasks")
    if not isinstance(raw_subtasks, list) or not raw_subtasks:
        raise DecomposeError("decompose must produce at least one subtask")
    if len(raw_subtasks) > MAX_SUBTASKS:
        raise DecomposeError(f"decompose produced too many subtasks (>{MAX_SUBTASKS})")
    subtasks = [_validate_subtask(s, depth=depth) for s in raw_subtasks]
    artifacts = [s.artifact.casefold() for s in subtasks]
    input_paths = {path.casefold() for s in subtasks for path in s.inputs}
    if len(set(artifacts)) != len(artifacts) or set(artifacts) & input_paths:
        raise DecomposeError("duplicate artifacts or dependent subtasks")
    paths = set(artifacts) | input_paths
    if any(parent.as_posix() in paths for path in paths
           for parent in Path(path).parents if parent != Path(".")):
        raise DecomposeError("file and directory paths collide")
    return subtasks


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
    args = _object_arguments(reply, "bid", BidError)
    score = args.get("score")
    rationale = args.get("rationale")
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise BidError("bid score must be a number")
    if not 0.0 <= score <= 1.0:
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
    crashed: bool = False
    # The runner should expand telemetry first, then overwrite matching metadata with top-level orchestrator fields.
    telemetry: dict[str, Any] = field(default_factory=dict)


def _bounded_transcript(messages: list[dict]) -> list[dict]:
    """Retain only the latest messages from the current phase, bounding both message count and serialized byte size."""
    bounded = []
    remaining = 128_000 - 2
    for message in reversed(messages[-128:]):
        size = len(json.dumps(message, ensure_ascii=False).encode("utf-8")) + 2
        if size > remaining:
            break
        bounded.append(copy.deepcopy(message))
        remaining -= size
    return list(reversed(bounded))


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
    feedback_mode: str = "plain",
    stall_limit: int = 0,
) -> OrchestratorResult:
    """Run a task through the orchestrator with routing and bounded delegation.

    When the routing decision is ``single`` (the default), this delegates
    directly to ``run_agent`` — the same code path as the P2 baseline. When
    ``fan_out`` or ``specialists``, it decomposes, bids, awards and supervises.

    The orchestrator shares one ``Budget`` across all phases (decompose, bid,
    workers). This ensures matched-budget comparisons: a multi-agent run cannot
    silently use more tokens than a single-agent run.
    """
    if feedback_mode not in ("plain", "structured"):
        raise ValueError("feedback_mode must be plain or structured")
    if type(stall_limit) is not int or not 0 <= stall_limit <= 8:
        raise ValueError("stall_limit must be an integer in [0, 8]")
    started = time.monotonic()
    initial_calls = budget.calls
    decision = routing or route(goal, has_inputs=bool(inputs))

    if decision.topology == "single":
        result = run_agent(
            goal, artifact, inputs, llm, tools, budget, verifier,
            max_turns=max_turns, max_repairs=max_repairs,
            max_output_tokens=max_output_tokens, progress=progress,
            feedback_mode=feedback_mode, stall_limit=stall_limit,
        )
        return OrchestratorResult(
            topology="single",
            subtask_count=0,
            passed=result["passed"],
            failure_class=result["failure_class"],
            routing_reason=decision.reason,
            worker_calls=budget.calls - initial_calls,
            total_calls=budget.calls - initial_calls,
            crashed=result.get("crashed", False),
            elapsed_s=result["elapsed_s"],
            trace=result.get("trace", []),
            telemetry=copy.deepcopy(result),
        )

    # fan_out is a routing label; independent subtasks currently run sequentially, without parallel scheduling.
    trace: list[dict[str, Any]] = []
    subtask_results: list[dict[str, Any]] = []
    counts = {"decompose": 0, "bid": 0, "worker": 0}
    passed = False
    failure_class = None
    crashed = False
    error_type = None
    decomposition_error = None
    in_flight = False
    phase = "decompose"
    predicates: list[dict] = []
    transcript: list[dict] = []
    worker_state: dict = {}
    usage_unknown = False
    worker_totals = {key: 0 for key in ("turn", "repairs", "stall_events", "repeated_writes")}
    worker_diagnostics: dict[str, dict] = {}
    active_worker_start: int | None = None
    idx = None
    total_subtasks = 0

    def gate_time() -> None:
        if budget.remaining_seconds <= 0:
            raise BudgetExceeded("wall-clock budget exhausted")

    def snapshot(event: str) -> dict:
        stage_counts = dict(counts)
        totals = dict(worker_totals)
        if active_worker_start is not None:
            stage_counts["worker"] += budget.calls - active_worker_start
            for key in totals:
                totals[key] += worker_state.get(key, 0)
        usage_complete = not in_flight and not usage_unknown
        state = {
            "event": event, "phase": phase, "idx": idx,
            "topology": decision.topology, "execution": "serial",
            "passed": passed, "failure_class": failure_class, "crashed": crashed,
            "elapsed_s": max(0.0, time.monotonic() - started),
            "calls": budget.calls, "total_calls": budget.calls - initial_calls,
            "tokens": budget.total_tokens if usage_complete else None,
            "known_tokens": budget.total_tokens,
            "prompt_tokens": budget.prompt_tokens,
            "completion_tokens": budget.completion_tokens,
            "in_flight": in_flight, "usage_complete": usage_complete,
            "decompose_calls": stage_counts["decompose"],
            "bid_calls": stage_counts["bid"], "worker_calls": stage_counts["worker"],
            "trace": trace,
            "predicates": (worker_state.get("predicates", [])
                           if phase == "worker" and event != "complete" else predicates),
            "transcript": transcript,
            "subtask_results": subtask_results, "total_subtasks": total_subtasks,
            **totals,
            "feedback_mode": feedback_mode, "stall_limit": stall_limit,
            "diagnostics": {"workers": worker_diagnostics, **(
                {"decomposition_error": decomposition_error}
                if decomposition_error is not None else {}
            )},
            "worker": worker_state,
        }
        if error_type is not None:
            state["error_type"] = error_type
        return copy.deepcopy(state)

    def notify(event: str) -> None:
        if progress is not None:
            progress(snapshot(event))

    def complete(messages: list[dict], schema: list[dict], output_tokens: int) -> Reply:
        nonlocal in_flight, transcript
        transcript = _bounded_transcript(messages)
        notify("before_call")
        gate_time()
        if (budget.calls >= budget.max_calls
                or estimate_prompt_tokens(messages, schema) + output_tokens
                > budget.remaining_tokens):
            raise BudgetExceeded("model call budget exhausted before request")
        before_calls, before_tokens = budget.calls, budget.total_tokens
        call_started = time.monotonic()
        call_error = None
        in_flight = True
        try:
            notify("in_flight")
            return llm.complete(copy.deepcopy(messages), copy.deepcopy(schema), budget,
                                max_output_tokens=output_tokens)
        except Exception as error:
            call_error = type(error).__name__
            raise
        finally:
            in_flight = False
            counts[phase] += budget.calls - before_calls
            trace.append({
                "event": "llm", "phase": phase, "idx": idx,
                "ok": call_error is None, "error_type": call_error,
                "calls": budget.calls,
                "tokens": None if usage_unknown else budget.total_tokens,
                "prompt_tokens": budget.prompt_tokens,
                "completion_tokens": budget.completion_tokens,
                "known_tokens": budget.total_tokens, "usage_complete": not usage_unknown,
                "call_delta": budget.calls - before_calls,
                "token_delta": budget.total_tokens - before_tokens,
                "elapsed_ms": max(0.0, time.monotonic() - call_started) * 1000,
            })
            notify("after_call")

    try:
        artifact = _safe_path(artifact)
        if not isinstance(inputs, list) or len(inputs) > 64:
            raise DecomposeError("invalid top-level inputs")
        allowed_inputs = {_safe_path(path) for path in inputs}
        if artifact.casefold() in {path.casefold() for path in allowed_inputs}:
            raise DecomposeError("artifact collides with an input")
        if not tools.list(".").ok or tools.root is None:
            raise _SafetyError("invalid workspace")
        # 1. Decompose
        decompose_messages = [
            {"role": "system", "content": (
                "你是任务分解器。将目标分解为独立的子任务，每个子任务必须有明确的产物文件"
                "和至少一个内容验证谓词。只调用一次 decompose，不执行文件工具。"
                "验证谓词 kind 只允许 file_exists、file_contains、no_conflict_marker；"
                "每个产物必须包含 file_contains（text 为非空字面文本）或 no_conflict_marker。"
                "未知输入内容时不要编造预期文本，可以使用 no_conflict_marker。"
                "产物只能为安全相对路径的 .md/.txt；inputs 只能来自顶层 inputs。"
                "子任务产物不可重复，不可读取其他子任务产物；"
                "必须有且只有一个子任务产物精确等于顶层 artifact，系统不会自动合并其他产物。"
            )},
            {"role": "user", "content": json.dumps(
                {"goal": goal, "artifact": artifact, "inputs": inputs},
                ensure_ascii=False,
            )},
        ]
        reply = complete(decompose_messages, DECOMPOSE_SCHEMA, max_output_tokens)
        gate_time()
        subtasks = parse_decomposition(reply, depth=1)
        total_subtasks = len(subtasks)
        input_names = {path.casefold() for path in allowed_inputs}
        for subtask in subtasks:
            if not set(subtask.inputs) <= allowed_inputs:
                raise DecomposeError("subtask inputs must come from top-level inputs")
            if subtask.artifact.casefold() in input_names:
                raise DecomposeError("subtask artifact collides with top-level input")
        all_paths = {artifact.casefold(), *input_names,
                     *(st.artifact.casefold() for st in subtasks)}
        if any(parent.as_posix() in all_paths for path in all_paths
               for parent in Path(path).parents if parent != Path(".")):
            raise DecomposeError("file and directory paths collide")
        if sum(st.artifact == artifact for st in subtasks) != 1:
            raise DecomposeError("exact top-level artifact required", code="missing_final_artifact")
        # Read everything before bidding or execution to avoid truncated input or discovering invalid decomposition midway through execution.
        source = FileTools(tools.root, max_bytes=tools.max_bytes,
                           max_output=tools.max_bytes)
        input_contents = {}
        for path in allowed_inputs:
            gate_time()
            data = source.read(path)
            if not data.ok:
                raise _SafetyError("input read refused")
            input_contents[path] = data.stdout
        trace.append({
            "event": "decompose", "subtask_count": len(subtasks),
            "calls": counts["decompose"], "execution": "serial",
        })
        notify("decompose")
        staged: list[tuple[Subtask, FileTools]] = []

        # 2. For each subtask: announce → bid → award → execute
        for idx, subtask in enumerate(subtasks):
            phase = "bid"
            worker_state = {}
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
                bid_reply = complete(bid_messages, BID_SCHEMA, 256)
                gate_time()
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

            gate_time()
            if not tools.list(".").ok:
                raise _SafetyError("workspace became unsafe")
            # mkdtemp creates atomically; never reuse old directories, symlinks, or preexisting artifacts.
            sub_workspace = Path(tempfile.mkdtemp(prefix=f"subtask_{idx:02d}-", dir=tools.root))
            for path in [subtask.artifact, *subtask.inputs]:
                (sub_workspace / path).parent.mkdir(parents=True, exist_ok=True)
            staging = FileTools(sub_workspace, max_bytes=tools.max_bytes,
                                writable_paths=tuple(subtask.inputs))
            for inp in subtask.inputs:
                if not staging.write(inp, input_contents[inp]).ok:
                    raise _SafetyError("input staging refused")
            sub_tools = FileTools(sub_workspace, max_bytes=tools.max_bytes,
                                  writable_paths=(subtask.artifact,))
            sub_grader = FileTools(sub_workspace, max_bytes=tools.max_bytes,
                                   max_output=tools.max_bytes)
            staged.append((subtask, sub_grader))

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

            phase = "worker"
            active_worker_start = budget.calls
            worker_trace_start = len(trace)

            def worker_progress(
                state: dict, *, forward: bool = True,
                trace_start: int = worker_trace_start, subtask_idx: int = idx,
            ) -> None:
                nonlocal worker_state, in_flight, crashed, transcript, usage_unknown
                worker_state = copy.deepcopy(state)
                in_flight = state.get("in_flight", False)
                # Temporary unknown usage during a call must not taint later results; unknown usage after a completed call cannot be recovered.
                if not in_flight or not forward:
                    usage_unknown = usage_unknown or (
                        state.get("usage_complete") is False
                        or ("tokens" in state and state["tokens"] is None)
                    )
                crashed = crashed or state.get("crashed", False)
                transcript = _bounded_transcript(state.get("transcript", []))
                worker_state["transcript"] = transcript
                worker_diagnostics[str(subtask_idx)] = copy.deepcopy(state.get("diagnostics", {}))
                trace[trace_start:] = [
                    {**copy.deepcopy(item), "phase": "worker", "subtask_idx": subtask_idx}
                    for item in state.get("trace", [])
                ]
                if forward:
                    notify("worker_progress")

            try:
                worker_result = run_agent(
                    subtask.goal, subtask.artifact, subtask.inputs,
                    llm, sub_tools, budget, sub_verifier,
                    max_turns=max_turns, max_repairs=max_repairs,
                    max_output_tokens=max_output_tokens, progress=worker_progress,
                    feedback_mode=feedback_mode, stall_limit=stall_limit,
                )
                worker_progress(worker_result, forward=False)
            finally:
                worker_delta = budget.calls - active_worker_start
                counts["worker"] += worker_delta
                for key in worker_totals:
                    worker_totals[key] += worker_state.get(key, 0)
                usage_unknown = usage_unknown or in_flight
                active_worker_start = None
                in_flight = False

            subtask_results.append({
                "idx": idx,
                "goal": subtask.goal,
                "artifact": subtask.artifact,
                "assignee": winner.worker_id if winner else "orchestrator",
                "passed": worker_result["passed"],
                "failure_class": worker_result["failure_class"],
                "calls": worker_delta,
                "crashed": worker_result.get("crashed", False),
                "workspace": sub_workspace.relative_to(tools.root).as_posix(),
                "elapsed_s": worker_result["elapsed_s"],
            })
            trace.append({
                "event": "subtask_complete", "idx": idx,
                "passed": worker_result["passed"],
                "calls": worker_delta,
                "crashed": worker_result.get("crashed", False),
            })

            notify("subtask")
            gate_time()
            if worker_result.get("crashed", False):
                break

        phase = "publish"
        all_subtasks_passed = (
            len(subtask_results) == len(subtasks)
            and all(r["passed"] is True and not r["crashed"] for r in subtask_results)
        )
        if all_subtasks_passed:
            for st, grader in staged:
                if st.artifact != artifact:
                    continue
                gate_time()
                content = grader.read(artifact)
                if not content.ok or not tools.write(artifact, content.stdout).ok:
                    raise _SafetyError("artifact publication refused")
                gate_time()

        phase = "verify"
        notify("before_verify")
        gate_time()
        try:
            final_checks = verifier()
        except Exception as error:  # noqa: BLE001 - Retain only the exception type at the verifier boundary.
            raise _VerifierError(type(error).__name__) from None
        gate_time()
        if (not isinstance(final_checks, list) or len(final_checks) > 64
                or any(not isinstance(check, dict) for check in final_checks)):
            raise _VerifierError("InvalidVerification")
        for check in final_checks:
            accepted = type(check.get("passed")) is bool and check["passed"] is True
            kind = check.get("kind")
            path = check.get("path")
            predicates.append({
                "kind": kind if isinstance(kind, str) and kind in {
                    "artifact_nonempty", "file_exists", "file_contains",
                    "no_conflict_marker", "script_exits_zero", "tests_pass",
                } else "predicate",
                "path": path if isinstance(path, str) and path in {artifact, *inputs}
                else artifact,
                "passed": accepted, "reason": "ok" if accepted else "predicate_miss",
            })
        passed = bool(predicates) and all(p["passed"] for p in predicates) and all_subtasks_passed
        failure_class = None if passed else "subtask_failed"
        trace.append({"event": "verify", "passed": passed,
                      "predicates": copy.deepcopy(predicates)})
    except BudgetExceeded:
        failure_class = "budget_exceeded"
    except LLMError:
        failure_class = "llm_error"
    except DecomposeError as error:
        failure_class = "decomposeerror"
        decomposition_error = error.code
        trace.append({"event": "decompose_rejected", "code": decomposition_error})
    except _SafetyError:
        failure_class = "safety_error"
    except _VerifierError as error:
        failure_class = "verifier_error"
        error_type = error.args[0]
    except Exception as error:  # noqa: BLE001 - Preserve the ledger and mark crashes at the run boundary.
        failure_class = "orchestrator_exception"
        crashed = True
        error_type = type(error).__name__
    in_flight = False
    passed = passed and failure_class is None and not crashed
    try:
        notify("complete")
    except Exception as error:  # noqa: BLE001 - Callback exceptions must not discard the final ledger.
        passed = False
        failure_class = "orchestrator_exception"
        crashed = True
        error_type = type(error).__name__
        trace.append({"event": "progress_error", "error_type": error_type})
    return OrchestratorResult(
        topology=decision.topology,
        subtask_count=len(subtask_results),
        passed=passed,
        failure_class=failure_class,
        subtask_results=subtask_results,
        routing_reason=decision.reason,
        decompose_calls=counts["decompose"],
        bid_calls=counts["bid"],
        worker_calls=counts["worker"],
        total_calls=budget.calls - initial_calls,
        elapsed_s=time.monotonic() - started,
        trace=trace,
        crashed=crashed,
        telemetry=snapshot("complete"),
    )
