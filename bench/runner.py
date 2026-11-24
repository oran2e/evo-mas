"""Bounded text-task harness: stub smoke, scripted fake, or explicit HKGAI live.

JSON task contracts live in .md files. Only public goals and input filenames enter
the model context; fixtures and expected predicate text stay outside the planner.
Workers emit progress and can be terminated by the parent task/run deadline.
No shell/untrusted code executes. Replays measure plumbing, not model accuracy.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import multiprocessing as mp
import os
import queue
import sys
import threading
import time
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from bench.metrics import aggregate
from bench.splits import SplitError, load_manifest, split_ids
from mas.llm import Budget, Config, FakeLLM, LiveLLM, Reply, ToolCall
from mas.tools.fs import FileTools

MAX_TASK_BYTES = 128_000
MAX_TASKS = 1000
PREDICATE_KINDS = {"file_exists", "file_contains", "no_conflict_marker"}


class TaskError(ValueError):
    """Invalid task contract (no execution)."""


def positive_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TaskError(f"invalid_{name}")
    if not math.isfinite(value) or value <= 0:
        raise TaskError(f"invalid_{name}")
    return float(value)


def valid_path(value: Any) -> bool:
    # Lexical check independent of the operating system running the harness.
    if not isinstance(value, str) or not value or "\\" in value or ":" in value or "\x00" in value:
        return False
    p = Path(value)
    return not p.is_absolute() and all(part not in {"", ".", ".."} for part in value.split("/"))


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise TaskError("duplicate_json_key")
        result[key] = value
    return result


def read_task_object(path: Path) -> dict[str, Any]:
    """Parse the single JSON fence without contract validation (used for split filtering)."""
    if path.is_symlink() or path.stat().st_size > MAX_TASK_BYTES:
        raise TaskError("invalid_task_file")
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    openings = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == "```json"]
    if len(openings) != 1:
        raise TaskError("expected_one_json_block")
    start = openings[0] + 1
    endings = [i for i in range(start, len(lines)) if lines[i].rstrip("\r\n") == "```"]
    if not endings:
        raise TaskError("json_block_not_closed")
    body = "".join(lines[start:endings[0]])
    task = json.loads(body, object_pairs_hook=unique_object)
    if not isinstance(task, dict):
        raise TaskError("invalid_task_object")
    return task


def load_task(path: Path, *, backend: str = "stub") -> dict[str, Any]:
    task = read_task_object(path)
    required = {"id", "goal", "artifact", "done_when"}
    optional = {"seconds", "split", "family", "inputs"}
    if backend == "stub":
        required.add("actions")
    if not required <= set(task) or set(task) - required - optional:
        raise TaskError("invalid_task_fields")
    if not isinstance(task.get("id"), str) or not task["id"] or len(task["id"]) > 128:
        raise TaskError("invalid_id")
    if not isinstance(task.get("goal"), str) or not task["goal"].strip():
        raise TaskError("invalid_goal")
    if not valid_path(task.get("artifact")) or Path(task["artifact"]).suffix not in {".md", ".txt"}:
        raise TaskError("invalid_artifact")
    positive_number(task.get("seconds", 5), "seconds")
    predicates = task.get("done_when")
    if not isinstance(predicates, list) or not 1 <= len(predicates) <= 32:
        raise TaskError("invalid_predicates")
    # Strong positive evidence is required for the declared artifact; neither
    # existence nor absence of conflict markers proves content correctness.
    positive_content = False
    for predicate in predicates:
        if not isinstance(predicate, dict) or predicate.get("kind") not in PREDICATE_KINDS:
            raise TaskError("unsupported_predicate")
        if not valid_path(predicate.get("path")):
            raise TaskError("invalid_predicate_path")
        expected = {"kind", "path"}
        if predicate["kind"] == "file_contains":
            expected.add("text")
            needle = predicate.get("text")
            if not isinstance(needle, str) or not needle.strip() or len(needle) > 4096:
                raise TaskError("invalid_content_text")
            positive_content |= predicate["path"] == task["artifact"]
        if set(predicate) != expected:
            raise TaskError("invalid_predicate_arguments")
    if not positive_content:
        raise TaskError("artifact_requires_positive_content")
    inputs = task.get("inputs", {})
    if not isinstance(inputs, dict) or len(inputs) > 16:
        raise TaskError("invalid_inputs")
    input_bytes = 0
    input_paths = set()
    for name, content in inputs.items():
        if (not valid_path(name) or Path(name).suffix.lower() not in {".md", ".txt"}
                or not isinstance(content, str)):
            raise TaskError("invalid_input")
        if name.casefold() == task["artifact"].casefold() or name.casefold() in input_paths:
            raise TaskError("input_artifact_collision")
        input_paths.add(name.casefold())
        input_bytes += len(content.encode("utf-8"))
    if input_bytes > MAX_TASK_BYTES:
        raise TaskError("input_size_limit")
    if backend == "stub":
        actions = task.get("actions")
        if not isinstance(actions, list) or len(actions) > 32:
            raise TaskError("invalid_stub_actions")
        for action in actions:
            if (not isinstance(action, dict) or set(action) != {"tool", "arguments"}
                    or not isinstance(action["tool"], str)
                    or not isinstance(action["arguments"], dict)):
                raise TaskError("invalid_action")
        if task.get("split", "smoke") != "smoke":
            raise TaskError("stub_harness_requires_smoke_split")
    else:
        if task.get("split") not in {"development", "selection", "heldout"}:
            raise TaskError("invalid_evaluation_split")
        if not isinstance(task.get("family"), str) or not task["family"].strip():
            raise TaskError("task_family_required")
        if backend == "fake" and task["split"] != "development":
            raise TaskError("fake_only_for_development")
    return task


def verify(task: dict[str, Any], tools: FileTools) -> list[dict[str, Any]]:
    checks = []
    artifact = tools.read(task["artifact"])
    checks.append({"kind": "artifact_nonempty", "path": task["artifact"],
                   "passed": artifact.ok and bool(artifact.stdout.strip())})
    for predicate in task["done_when"]:
        result = tools.read(predicate["path"])
        kind = predicate["kind"]
        if kind == "file_exists":
            passed = result.ok
        elif kind == "file_contains":
            passed = result.ok and predicate["text"] in result.stdout
        else:
            passed = result.ok and not any(marker in result.stdout for marker in
                                           ("<<<<<<<", "=======", ">>>>>>>"))
        checks.append({**predicate, "passed": passed,
                       "reason": "ok" if passed else "predicate_miss"})
    return checks


def execute_stub(task: dict[str, Any], workspace: Path) -> dict[str, Any]:
    started = time.monotonic()
    tools = FileTools(workspace)
    trace = []
    for action in task["actions"]:
        if not isinstance(action, dict) or set(action) != {"tool", "arguments"}:
            raise TaskError("invalid_action")
        result = tools.call(action["tool"], json.dumps(action["arguments"]))
        trace.append({"tool": action["tool"], "ok": result.ok,
                      "stderr": result.stderr, "elapsed_ms": result.elapsed_ms})
        if not result.ok:
            return {"passed": False, "failure_class": "tool_error", "crashed": False,
                    "predicates": [], "trace": trace, "elapsed_s": time.monotonic() - started}
    # Verification reads full bounded content, not the agent's truncated view.
    checks = verify(task, FileTools(workspace, max_output=1_000_000))
    passed = all(check["passed"] for check in checks)
    return {"passed": passed, "failure_class": None if passed else "predicate_miss",
            "crashed": False, "predicates": checks, "trace": trace,
            "elapsed_s": time.monotonic() - started}


def load_fixture(path: Path) -> dict[str, Any]:
    if not path.is_file() or path.stat().st_size > 1_000_000:
        raise TaskError("invalid_fixture_file")
    fixture = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(fixture, dict):
        raise TaskError("invalid_fixture")
    return fixture


def scripted_replies(records: Any) -> list[Reply]:
    if not isinstance(records, list) or len(records) > 32:
        raise TaskError("invalid_fixture_records")
    replies = []
    for record in records:
        if not isinstance(record, dict) or set(record) != {
            "content", "tool_calls", "prompt_tokens", "completion_tokens"
        }:
            raise TaskError("invalid_fixture_reply")
        if not isinstance(record["tool_calls"], list):
            raise TaskError("invalid_fixture_calls")
        calls = [ToolCall(**call) for call in record["tool_calls"]]
        replies.append(Reply(record["content"], tuple(calls),
                             record["prompt_tokens"], record["completion_tokens"]))
    return replies


def execute_agent(task: dict[str, Any], workspace: Path, options: dict[str, Any],
                  progress: Any = None) -> dict[str, Any]:
    from mas.agent import run_agent
    llm = (FakeLLM(scripted_replies(options["records"])) if options["backend"] == "fake"
           else LiveLLM(Config.from_env(options.get("env_file"))))
    budget = Budget(options["max_calls"], options["max_tokens"], options["seconds"])
    tools = FileTools(workspace, writable_paths=(task["artifact"],))
    grader = FileTools(workspace, max_output=1_000_000)

    if options.get("multi_agent"):
        from mas.orchestrator import run_orchestrated
        telemetry: dict[str, Any] = {}

        def orchestrator_progress(state: dict[str, Any]) -> None:
            nonlocal telemetry
            telemetry = copy.deepcopy(state)
            if progress is not None:
                progress(state)

        orch_result = run_orchestrated(
            task["goal"], task["artifact"], sorted(task.get("inputs", {})),
            llm, tools, budget, lambda: verify(task, grader),
            max_turns=options["max_turns"], max_repairs=options["max_repairs"],
            max_output_tokens=options["max_output_tokens"], progress=orchestrator_progress,
            feedback_mode=options.get("feedback_mode", "plain"),
            stall_limit=options.get("stall_limit", 0),
        )
        # Prefer final results; retain the last progress snapshot for telemetry not yet exposed in the result object.
        final = asdict(orch_result)
        final_telemetry = final.pop("telemetry", {})
        result = {**telemetry, **final_telemetry, **final}
        result["calls"] = orch_result.total_calls
        result.setdefault("known_tokens", budget.total_tokens)
        result.setdefault("prompt_tokens", budget.prompt_tokens)
        result.setdefault("completion_tokens", budget.completion_tokens)
        result.setdefault("usage_complete", False)
        result.setdefault("tokens", None)
        if not result["usage_complete"]:
            result["tokens"] = None
        return result

    return run_agent(task["goal"], task["artifact"], sorted(task.get("inputs", {})),
                     llm, tools, budget, lambda: verify(task, grader),
                     max_turns=options["max_turns"], max_repairs=options["max_repairs"],
                     max_output_tokens=options["max_output_tokens"], progress=progress,
                     feedback_mode=options.get("feedback_mode", "plain"),
                     stall_limit=options.get("stall_limit", 0))


def worker(task: dict[str, Any], workspace: str, connection: Any,
           options: dict[str, Any] | None = None) -> None:
    try:
        if options is None or options["backend"] == "stub":
            result = execute_stub(task, Path(workspace))
        else:
            def progress(state: dict[str, Any]) -> None:
                connection.send({"event": "progress", "state": state})
            result = execute_agent(task, Path(workspace), options, progress)
        connection.send({"event": "result", "state": result})
    except Exception as error:
        connection.send({"event": "result", "state": {
            "passed": False, "failure_class": "worker_exception", "crashed": True,
            "error_type": type(error).__name__, "predicates": [], "trace": [],
            "elapsed_s": 0.0, "calls": 0, "tokens": None, "known_tokens": 0,
            "usage_complete": False}})
    finally:
        connection.close()


def failed_row(task_id: str, failure: str, elapsed: float = 0.0) -> dict[str, Any]:
    return {"id": task_id, "passed": False, "failure_class": failure,
            "crashed": False, "elapsed_s": elapsed, "calls": 0, "tokens": 0,
            "predicates": [], "trace": []}


def receive_messages(receiver: Any, mailbox: queue.Queue) -> None:
    # recv may wait for a partial IPC frame; the parent deadline must not block on it.
    for _ in range(512):
        try:
            message = receiver.recv()
        except (EOFError, OSError) as error:
            mailbox.put({"event": "ipc_error", "error_type": type(error).__name__})
            return
        mailbox.put(message)
        if message.get("event") == "result":
            return


def isolated_task(task: dict[str, Any], workspace: Path, timeout: float,
                  options: dict[str, Any] | None = None) -> dict[str, Any]:
    context = mp.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=worker, args=(task, str(workspace), sender, options))
    started = time.monotonic()
    deadline = started + timeout
    state: dict[str, Any] = {"calls": 0, "tokens": 0, "known_tokens": 0,
                             "usage_complete": True, "trace": [], "predicates": []}
    row = failed_row(task["id"], "task_deadline")
    mailbox: queue.Queue = queue.Queue()
    reader: threading.Thread | None = None
    is_agent = options is not None and options["backend"] != "stub"
    try:
        process.start()
        sender.close()
        reader = threading.Thread(target=receive_messages, args=(receiver, mailbox), daemon=True)
        reader.start()
        # Waiting on a bounded queue timeout also bounds partial IPC-frame stalls.
        for _ in range(512):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                message = mailbox.get(timeout=remaining)
            except queue.Empty:
                break
            if message.get("event") == "ipc_error":
                raise EOFError("worker_closed_without_result")
            previous_state = state
            state = message["state"]
            if message["event"] == "result" and state.get("failure_class") == "worker_exception":
                state.update({"calls": previous_state.get("calls", 0)
                              + int(previous_state.get("in_flight", False)),
                              "known_tokens": previous_state.get("known_tokens", 0),
                              "trace": previous_state.get("trace", []),
                              "predicates": previous_state.get("predicates", [])})
            if time.monotonic() > deadline:
                break
            if message["event"] == "result":
                row = state
                process.join(timeout=max(0.0, deadline - time.monotonic()))
                break
        if row["failure_class"] == "task_deadline":
            row.update(state)
            row.update({"passed": False, "failure_class": "task_deadline",
                        "crashed": False})
            if is_agent:
                row.update({"tokens": None, "usage_complete": False,
                            "call_count_estimated": bool(state.get("in_flight", False)),
                            "calls": state.get("calls", 0) + int(state.get("in_flight", False))})
        row.setdefault("calls", 0)
        row.setdefault("tokens", 0)
        row.update({"id": task["id"], "elapsed_s": time.monotonic() - started})
        return row
    except Exception as error:
        row = {**failed_row(task["id"], "worker_exception", time.monotonic() - started), **state}
        row.update({"passed": False, "failure_class": "worker_exception", "crashed": True,
                    "elapsed_s": time.monotonic() - started, "error_type": type(error).__name__})
        if is_agent:
            row.update({"calls": state.get("calls", 0) + int(state.get("in_flight", False)),
                        "tokens": None, "call_count_estimated": bool(state.get("in_flight", False)),
                        "known_tokens": state.get("known_tokens", 0), "usage_complete": False})
        return row
    finally:
        if process.pid is not None and process.is_alive():
            process.terminate()
            process.join(timeout=0.2)
            if process.is_alive():
                process.kill()
                process.join(timeout=0.2)
        if reader is not None:
            reader.join(timeout=0.2)
        receiver.close()
        sender.close()


def checkpoint(out: Path, report: dict[str, Any]) -> None:
    report["aggregate"] = aggregate(report["tasks"])
    temporary = out.with_name(out.name + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, out)


def dependency_versions() -> dict[str, str]:
    dependencies = {}
    for package in ("openai", "python-dotenv", "pytest", "ruff"):
        try:
            dependencies[package] = version(package)
        except PackageNotFoundError:
            dependencies[package] = "not_installed"
    return dependencies


def run(tasks_dir: Path, out: Path, run_seconds: float = 60.0, *,
        backend: str = "stub", fixture: Path | None = None, allow_live: bool = False,
        env_file: Path | None = None, repeats: int = 1, max_turns: int = 8,
        max_calls: int = 8, max_tokens: int = 32_000, max_repairs: int = 1,
        max_output_tokens: int = 1024, feedback_mode: str = "plain",
        stall_limit: int = 0, split_manifest: Path | None = None,
        split: str | None = None, multi_agent: bool = False) -> dict[str, Any]:
    started = time.monotonic()
    deadline = started
    out.parent.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex
    work_root = out.parent / "workspaces" / run_id
    report: dict[str, Any] = {
        "schema_version": 2, "backend": backend, "split": "smoke" if backend == "stub" else None,
        "run_id": run_id, "repeats": repeats,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0], "dependencies": dependency_versions(),
        "run_seconds": run_seconds,
        "notice": ("Real model evaluation; predicates are bounded text checks, not semantic guarantees."
                   if backend == "live" else
                   "Engineering replay only: scripted actions/responses and synthetic usage are not LLM accuracy or SOTA evidence."),
        "token_source": "provider_usage_or_conservative_reservation" if backend == "live" else
                        ("synthetic_fixture" if backend == "fake" else "none"),
        "budget": {"max_turns": max_turns, "max_calls": max_calls, "max_tokens": max_tokens,
                   "max_repairs": max_repairs, "max_output_tokens": max_output_tokens,
                   "feedback_mode": feedback_mode, "stall_limit": stall_limit,
                   "multi_agent": multi_agent},
        "tasks": [], "errors": [], "status": "running",
    }
    checkpoint(out, report)
    try:
        deadline = started + positive_number(run_seconds, "run_seconds")
        if backend not in {"stub", "fake", "live"}:
            raise TaskError("invalid_backend")
        if type(repeats) is not int or not 1 <= repeats <= 20:
            raise TaskError("invalid_repeats")
        for value in (max_turns, max_calls, max_tokens, max_output_tokens):
            if type(value) is not int or value <= 0:
                raise TaskError("invalid_agent_budget")
        if (max_turns > 32 or max_calls > 32 or max_tokens > 1_000_000
                or max_output_tokens > 8192 or type(max_repairs) is not int
                or not 0 <= max_repairs <= 1):
            raise TaskError("agent_budget_cap")
        if not isinstance(feedback_mode, str) or feedback_mode not in {"plain", "structured"}:
            raise TaskError("invalid_feedback_mode")
        if type(stall_limit) is not int or not 0 <= stall_limit <= 8:
            raise TaskError("invalid_stall_limit")
        if not isinstance(multi_agent, bool):
            raise TaskError("invalid_multi_agent")
        if multi_agent and backend == "stub":
            raise TaskError("multi_agent_requires_fake_or_live")

        # Evaluation protocol: opt-in. Without a manifest the runner is unchanged.
        allowed_ids: set[str] | None = None
        if split is not None and split_manifest is None:
            raise TaskError("split_requires_manifest")
        if split_manifest is not None:
            if not isinstance(split, str) or not split:
                raise TaskError("split_required_with_manifest")
            try:
                manifest = load_manifest(split_manifest)
            except (SplitError, ValueError, OSError) as error:
                raise TaskError("invalid_split_manifest") from error
            if split not in manifest["names"]:
                raise TaskError("unknown_split")
            # The fake backend replays scripted development fixtures only; it has
            # no business touching selection or held-out evaluation tasks.
            if backend in {"stub", "fake"} and split != "development":
                raise TaskError("nonlive_backend_requires_development_split")
            allowed_ids = split_ids(manifest, split)
            if not allowed_ids:
                raise TaskError("empty_split")
            report["split"] = split
            report["evaluation_protocol"] = {
                **{key: manifest[key] for key in (
                    "schema_version", "strategy", "task_disjoint", "template_disjoint",
                    "family_overlap", "all_splits_nonempty", "empty_splits",
                    "counts", "family_coverage", "warnings",
                )},
                "manifest_sha256": manifest["digest"],
                "manifest_name": split_manifest.name,
                "seed": manifest["seed"],
                "split": split,
                "split_task_count": len(allowed_ids),
                "family_disjoint": manifest.get("family_disjoint", False),
                "underpopulated_families": manifest.get("underpopulated_families", []),
                "heldout_locked": split == "heldout",
                "heldout_lock_notice": (
                    "Policy label only; not a technical leakage-prevention guarantee. "
                    "Public development/selection tasks are not an independent holdout."
                ),
            }
            if split == "heldout":
                report["notice"] = (
                    "HELD-OUT FINAL EVALUATION ONLY: these tasks must not be used for "
                    "reflection, memory retrieval or prompt evolution; freeze prompts and "
                    "memory before scoring. " + report["notice"]
                )
        records = {}
        if backend == "fake":
            if fixture is None:
                raise TaskError("fake_fixture_required")
            records = load_fixture(fixture)
            report["fixture_sha256"] = hashlib.sha256(fixture.read_bytes()).hexdigest()
        if backend == "live" and not allow_live:
            raise TaskError("live_requires_explicit_allow_live")
        if not tasks_dir.is_dir():
            raise TaskError("tasks_directory_missing")
        files = sorted(tasks_dir.glob("*.md"))
        if allowed_ids is not None:
            selected: list[Path] = []
            matched_ids: set[str] = set()
            pool_ids: set[str] = set()
            entries = {entry["id"]: entry for entry in manifest["tasks"]}
            for path in files:
                contract = read_task_object(path)
                contract_id = contract.get("id")
                if not isinstance(contract_id, str) or not contract_id:
                    raise TaskError("invalid_id")
                if contract_id in pool_ids:
                    raise TaskError("duplicate_task_id")
                pool_ids.add(contract_id)
                entry = entries.get(contract_id)
                if entry is not None:
                    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                        raise TaskError("manifest_task_sha256_mismatch")
                    if contract.get("family") != entry["family"]:
                        raise TaskError("manifest_task_family_mismatch")
                if contract_id in allowed_ids:
                    if (backend == "live" and split == "heldout"
                            and contract.get("split") != "heldout"):
                        raise TaskError("public_pool_cannot_be_live_heldout")
                    selected.append(path)
                    matched_ids.add(contract_id)
            missing = allowed_ids - matched_ids
            if missing:
                raise TaskError("manifest_task_missing")
            files = selected
        if not 1 <= len(files) <= MAX_TASKS:
            raise TaskError("invalid_task_count")
        if backend == "live":
            # Read the live configuration only after fully validating task bindings and provenance.
            live_config = Config.from_env(env_file)
            report["model"] = live_config.model
        seen: dict[str, Path] = {}
        splits: set[str] = set()
        for index, path in enumerate(files):
            for repetition in range(repeats):
                if time.monotonic() >= deadline:
                    row = failed_row(path.stem, "run_deadline")
                    row["repetition"] = repetition
                    report["tasks"].append(row)
                    checkpoint(out, report)
                    continue
                try:
                    task = load_task(path, backend=backend)
                    if allowed_ids is not None:
                        if task["id"] not in allowed_ids:
                            raise TaskError("manifest_task_not_in_split")
                        entry = entries[task["id"]]
                        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                            raise TaskError("manifest_task_sha256_mismatch")
                        if task.get("family") != entry["family"]:
                            raise TaskError("manifest_task_family_mismatch")
                        if backend == "live" and split == "heldout" and task["split"] != "heldout":
                            raise TaskError("public_pool_cannot_be_live_heldout")
                    else:
                        if task["id"] in seen and seen[task["id"]] != path:
                            raise TaskError("duplicate_task_id")
                        splits.add(task.get("split", "smoke"))
                        if len(splits) > 1:
                            raise TaskError("mixed_splits_are_forbidden")
                        report["split"] = next(iter(splits))
                    seen[task["id"]] = path
                    if backend == "fake" and task["id"] not in records:
                        raise TaskError("missing_task_fixture")
                    if backend == "fake":
                        scripted_replies(records[task["id"]])
                    workspace = work_root / f"task_{index:04d}_r{repetition:02d}"
                    workspace.mkdir(parents=True)
                    initial = FileTools(workspace)
                    for name, content in task.get("inputs", {}).items():
                        (workspace / name).parent.mkdir(parents=True, exist_ok=True)
                        if not initial.write(name, content).ok:
                            raise TaskError("input_setup_failed")
                    (workspace / task["artifact"]).parent.mkdir(parents=True, exist_ok=True)
                    remaining = deadline - time.monotonic()
                    options = {"backend": backend, "records": records.get(task["id"]),
                               "env_file": str(env_file) if env_file else None,
                               "max_turns": max_turns, "max_calls": max_calls,
                               "max_tokens": max_tokens, "max_repairs": max_repairs,
                               "max_output_tokens": max_output_tokens,
                               "feedback_mode": feedback_mode, "stall_limit": stall_limit,
                               "multi_agent": multi_agent,
                               "seconds": min(task.get("seconds", 5), max(0, remaining))}
                    if remaining <= 0:
                        row = failed_row(task["id"], "run_deadline")
                    else:
                        row = isolated_task(task, workspace, options["seconds"], options)
                    row["task_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                    row["family"] = task.get("family")
                    row["workspace"] = workspace.relative_to(out.parent).as_posix()
                except Exception as error:
                    row = failed_row(path.stem, "invalid_task")
                    row["error_type"] = type(error).__name__
                row["repetition"] = repetition
                report["tasks"].append(row)
                checkpoint(out, report)
        report["status"] = "completed" if all(r["passed"] for r in report["tasks"]) else "failed"
    except (Exception, KeyboardInterrupt) as error:
        report["status"] = "aborted"
        report["errors"].append({"error_type": type(error).__name__})
    finally:
        report["elapsed_s"] = time.monotonic() - started
        checkpoint(out, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, default=Path("bench/tasks"))
    parser.add_argument("--out", type=Path, default=Path("runs/dev/report.json"))
    parser.add_argument("--run-seconds", type=float, default=60)
    parser.add_argument("--backend", choices=("stub", "fake", "live"), default="stub")
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--max-calls", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=32000)
    parser.add_argument("--max-repairs", type=int, default=1)
    parser.add_argument("--feedback-mode", choices=("plain", "structured"), default="plain",
                        help="plain reproduces the recorded live baseline; structured adds "
                             "answer-free diagnostics to verification feedback")
    parser.add_argument("--stall-limit", type=int, default=0,
                        help="abort after N consecutive verifications with unchanged failed "
                             "checks (0 disables; an ablation switch, not a default)")
    parser.add_argument("--split-manifest", type=Path,
                        help="opt-in evaluation protocol: deterministic split manifest; "
                             "restricts the run to one split and records a frozen-set notice")
    parser.add_argument("--split", choices=("development", "selection", "heldout"),
                        help="split to run; requires --split-manifest")
    parser.add_argument("--multi-agent", action="store_true",
                        help="opt-in multi-agent orchestrator: routes to single-agent by "
                             "default, decomposes and delegates only for parallel goals; "
                             "requires fake or live backend")
    args = parser.parse_args()
    report = run(args.tasks, args.out, args.run_seconds, backend=args.backend,
                 fixture=args.fixture, allow_live=args.allow_live, env_file=args.env_file,
                 repeats=args.repeats, max_turns=args.max_turns, max_calls=args.max_calls,
                 max_tokens=args.max_tokens, max_repairs=args.max_repairs,
                 feedback_mode=args.feedback_mode, stall_limit=args.stall_limit,
                 split_manifest=args.split_manifest, split=args.split,
                 multi_agent=args.multi_agent)
    metrics = report["aggregate"]
    print(f"{metrics['passed_tasks']}/{metrics['total_tasks']} passed ({args.backend}); {args.out}")
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
