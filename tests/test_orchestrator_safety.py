"""Offline regression tests for orchestrator security boundaries and the shared budget ledger."""
import json
import os
from dataclasses import asdict
from unittest.mock import Mock

import pytest

from mas.agent import run_agent
from mas.llm import Budget, FakeLLM, LLMError, Reply, ToolCall
from mas.orchestrator import (
    BidError,
    DecomposeError,
    RoutingDecision,
    parse_bid,
    parse_decomposition,
    run_orchestrated,
)
from mas.tools.fs import FileTools


def reply(name, arguments):
    return Reply(None, (ToolCall("call", name, json.dumps(arguments)),), 10, 5)


def task(artifact="result.md", inputs=None):
    return {
        "goal": "写入结果", "artifact": artifact, "inputs": inputs or [],
        "done_when": [{"kind": "file_contains", "path": artifact, "text": "done"}],
    }


def script(tasks):
    responses = [reply("decompose", {"subtasks": tasks})]
    for item in tasks:
        responses += [reply("bid", {"score": 0.8, "rationale": "适合"}),
                      reply("fs_write", {"path": item["artifact"], "content": "done"})]
    return responses


def run(root, tasks=None, *, tools=None, budget=None, inputs=None, verifier=None,
        llm=None, **kwargs):
    tasks = tasks if tasks is not None else [task()]
    return run_orchestrated(
        "分别完成", "result.md", inputs or [],
        llm or FakeLLM(script(tasks)), tools or FileTools(root),
        budget or Budget(50, 4_000_000, 120),
        verifier or (lambda: [{"passed": True}]),
        routing=RoutingDecision("fan_out", "测试"), worker_ids=("worker",), **kwargs,
    )


@pytest.mark.parametrize("arguments", [
    "null", "[]", "true", "1", '"string"', "{", "{} trailing",
    '{"score":0.5,"score":0.9,"rationale":"x"}',
    '{"subtasks":[],"subtasks":[]}', '{"score":NaN,"rationale":"x"}',
    '{"score":Infinity,"rationale":"x"}',
])
@pytest.mark.parametrize("name,error", [("bid", BidError), ("decompose", DecomposeError)])
def test_reject_malformed_json(arguments, name, error):
    response = Reply(None, (ToolCall("x", name, arguments),))
    with pytest.raises(error):
        if name == "bid":
            parse_bid(response, "worker")
        else:
            parse_decomposition(response)


@pytest.mark.parametrize("path", [
    "../outside.md", "/tmp/outside.md", "C:/outside.md", "a/../x.md",  # rejected path test data, never accessed; noqa: robustness
    "a//x.md", "./x.md", "a\\x.md", "NUL.md", "a./x.md", "bad\x00.md",
])
@pytest.mark.parametrize("field", ["artifact", "inputs", "predicate"])
def test_reject_unsafe_paths_before_bidding(tmp_path, path, field):
    item = task()
    if field == "artifact":
        item = task(path)
    elif field == "inputs":
        item["inputs"] = [path]
    else:
        item["done_when"].append({"kind": "file_exists", "path": path})
    result = run(tmp_path, [item])
    assert not result.passed
    assert result.failure_class == "decomposeerror"
    assert result.total_calls == 1
    assert list(tmp_path.iterdir()) == []


def test_undeclared_input_cannot_read_existing_root_file(tmp_path):
    (tmp_path / "private.md").write_text("不可交给子任务", encoding="utf-8")
    result = run(tmp_path, [task(inputs=["private.md"])])
    assert result.failure_class == "decomposeerror"
    assert result.bid_calls == result.worker_calls == 0
    assert not list(tmp_path.glob("subtask_*"))


@pytest.mark.parametrize("kind", ["symlink", "parent_symlink", "directory", "fifo", "oversize", "missing"])
def test_input_must_be_bounded_regular_file(tmp_path, kind):
    path = "input.md"
    target = tmp_path / path
    if kind == "symlink":
        (tmp_path / "other.md").write_text("data")
        target.symlink_to(tmp_path / "other.md")
    elif kind == "parent_symlink":
        (tmp_path / "actual").mkdir()
        (tmp_path / "actual/input.md").write_text("data")
        (tmp_path / "link").symlink_to(tmp_path / "actual", target_is_directory=True)
        path = "link/input.md"
    elif kind == "directory":
        target.mkdir()
    elif kind == "fifo":
        os.mkfifo(target)
    elif kind == "oversize":
        target.write_text("x" * 33)
    result = run(tmp_path, [task(inputs=[path])], inputs=[path],
                 tools=FileTools(tmp_path, max_bytes=32))
    assert result.failure_class == "safety_error"
    assert result.total_calls == 1
    assert not list(tmp_path.glob("subtask_*"))


@pytest.mark.parametrize("tasks,inputs", [
    ([task(), task()], []),
    ([task(), task("RESULT.md")], []),
    ([task("input.md")], ["input.md"]),
    ([task("a.md"), task(inputs=["a.md"])], []),
    ([task("a.md"), task("a.md/b.md")], []),
    ([task(), task("input.md/a.md")], ["input.md"]),
    ([task(), task(inputs=["missing.md"])], []),
])
def test_entire_plan_rejected_before_any_worker(tmp_path, tasks, inputs):
    (tmp_path / "input.md").write_text("原始输入")
    result = run(tmp_path, tasks, inputs=inputs)
    assert result.failure_class == "decomposeerror"
    assert result.total_calls == 1
    assert not list(tmp_path.glob("subtask_*"))
    assert (tmp_path / "input.md").read_text() == "原始输入"


@pytest.mark.parametrize("existing", ["directory", "symlink", "file"])
def test_staging_never_reuses_predictable_directory(tmp_path, existing):
    old = tmp_path / "subtask_00"
    if existing == "directory":
        old.mkdir()
        (old / "result.md").write_text("旧产物")
    elif existing == "symlink":
        old.symlink_to(tmp_path, target_is_directory=True)
    else:
        old.write_text("旧文件")
    result = run(tmp_path)
    assert result.passed
    workspace = tmp_path / result.subtask_results[0]["workspace"]
    assert workspace != old
    assert (workspace / "result.md").read_text() == "done"
    if existing == "directory":
        assert (old / "result.md").read_text() == "旧产物"
    elif existing == "symlink":
        assert old.is_symlink()
    else:
        assert old.read_text() == "旧文件"


def test_full_input_staged_without_output_truncation(tmp_path):
    content = "资料" * 5000
    (tmp_path / "input.md").write_text(content, encoding="utf-8")
    result = run(tmp_path, [task(inputs=["input.md"])], inputs=["input.md"],
                 tools=FileTools(tmp_path, max_output=8))
    assert result.passed
    workspace = tmp_path / result.subtask_results[0]["workspace"]
    assert (workspace / "input.md").read_text() == content


def test_only_top_artifact_published_through_original_tools(tmp_path):
    (tmp_path / "intermediate.md").write_text("保留根文件")
    tools = FileTools(tmp_path, writable_paths=("result.md",))
    tools.write = Mock(wraps=tools.write)
    result = run(tmp_path, [task(), task("intermediate.md")], tools=tools)
    assert result.passed
    tools.write.assert_called_once_with("result.md", "done")
    assert (tmp_path / "intermediate.md").read_text() == "保留根文件"
    workspace = tmp_path / result.subtask_results[1]["workspace"]
    assert (workspace / "intermediate.md").read_text() == "done"


@pytest.mark.parametrize("blocked", ["whitelist", "symlink", "directory"])
def test_root_publication_cannot_bypass_filetools(tmp_path, blocked):
    tools = FileTools(tmp_path, writable_paths=() if blocked == "whitelist" else None)
    if blocked == "symlink":
        (tmp_path / "protected.md").write_text("保留")
        (tmp_path / "result.md").symlink_to(tmp_path / "protected.md")
    elif blocked == "directory":
        (tmp_path / "result.md").mkdir()
    verifier = Mock(return_value=[{"passed": True}])
    result = run(tmp_path, tools=tools, verifier=verifier)
    assert not result.passed
    assert result.failure_class == "safety_error"
    verifier.assert_not_called()
    if blocked == "symlink":
        assert (tmp_path / "protected.md").read_text() == "保留"


@pytest.mark.parametrize("checks", [[], [{"passed": 1}], [{"passed": "true"}],
                                    [{"passed": []}], [{}], [{"passed": False}]])
def test_verifier_requires_nonempty_strict_boolean_checks(tmp_path, checks):
    result = run(tmp_path, verifier=lambda: checks)
    assert not result.passed
    assert not result.crashed


@pytest.mark.parametrize("checks", [None, {}, [True], [{"passed": True}] * 65])
def test_malformed_verifier_classified(tmp_path, checks):
    result = run(tmp_path, verifier=lambda: checks)
    assert result.failure_class == "verifier_error"
    assert not result.crashed


def test_verifier_exception_sanitized(tmp_path):
    verifier = Mock(side_effect=RuntimeError("敏感异常正文"))
    snapshots = []
    result = run(tmp_path, verifier=verifier, progress=snapshots.append)
    assert result.failure_class == "verifier_error"
    assert not result.crashed
    assert "敏感异常正文" not in repr(result) + repr(snapshots)
    assert snapshots[-1]["error_type"] == "RuntimeError"


@pytest.mark.parametrize("when", ["before", "after"])
def test_verifier_deadline_checked_both_sides(tmp_path, when):
    clock = [0.0]
    budget = Budget(50, 4_000_000, 10, clock=lambda: clock[0])
    def verify():
        if when == "after":
            clock[0] = 11
        return [{"passed": True}]
    verifier = Mock(side_effect=verify)
    def progress(state):
        if when == "before" and state["event"] == "before_verify":
            clock[0] = 11
    result = run(tmp_path, budget=budget, verifier=verifier, progress=progress)
    assert result.failure_class == "budget_exceeded"
    assert not result.passed
    assert verifier.call_count == (when == "after")


def test_phase_deltas_and_complete_progress_with_preused_budget(tmp_path):
    budget = Budget(50, 4_000_000, 120)
    reservation = budget.reserve(10, 5)
    budget.finish(reservation, 10, 5)
    snapshots = []
    result = run(tmp_path, [task(), task("other.md")], budget=budget,
                 progress=snapshots.append, feedback_mode="structured", stall_limit=2)
    assert result.passed
    assert (result.decompose_calls, result.bid_calls, result.worker_calls) == (1, 2, 2)
    assert result.total_calls == 5
    assert [r["calls"] for r in result.subtask_results] == [1, 1]
    required = {
        "passed", "failure_class", "crashed", "elapsed_s", "calls", "tokens",
        "prompt_tokens", "completion_tokens", "known_tokens", "usage_complete",
        "in_flight", "turn", "trace", "predicates", "repairs", "transcript",
        "feedback_mode", "stall_limit", "stall_events", "repeated_writes", "diagnostics",
    }
    assert all(required <= state.keys() for state in snapshots)
    assert all(state["total_calls"] == state["decompose_calls"] + state["bid_calls"]
               + state["worker_calls"] for state in snapshots)
    assert snapshots[-1]["calls"] == 6
    assert snapshots[-1]["passed"] is True
    for phase in ("decompose", "bid"):
        assert any(s["phase"] == phase and s["in_flight"] for s in snapshots)
        assert any(s["phase"] == phase and s["event"] == "after_call" for s in snapshots)
    workers = [s for s in snapshots if s["event"] == "worker_progress"]
    assert workers and any(s["in_flight"] for s in workers)
    assert all(s["worker"]["feedback_mode"] == "structured" for s in workers)
    assert all(s["worker"]["stall_limit"] == 2 for s in workers)
    assert all(any(t["event"] == "decompose" for t in s["trace"]) for s in workers)
    assert len([t for t in result.trace if t["event"] == "llm"]) == 5
    snapshots[-1]["trace"].clear()
    assert result.trace


@pytest.mark.parametrize("phase,exception,expected,crashed", [
    ("decompose", LLMError, "llm_error", False),
    ("bid", LLMError, "llm_error", False),
    ("decompose", RuntimeError, "orchestrator_exception", True),
    ("bid", RuntimeError, "orchestrator_exception", True),
    ("worker", RuntimeError, "subtask_failed", True),
])
def test_failure_attempts_accounted_and_crashed_preserved(tmp_path, phase, exception, expected, crashed):
    responses = script([task()])
    fail_at = {"decompose": 1, "bid": 2, "worker": 3}[phase]
    class FailingLLM:
        def complete(self, messages, tools, budget, max_output_tokens):
            reservation = budget.reserve(10, 5)
            budget.finish(reservation, 10, 5)
            if budget.calls == fail_at:
                raise exception("不应泄漏异常正文")
            return responses[budget.calls - 1]
    snapshots = []
    result = run(tmp_path, llm=FailingLLM(), progress=snapshots.append)
    assert result.failure_class == expected
    assert result.crashed is crashed
    assert result.total_calls == fail_at
    assert result.total_calls == result.decompose_calls + result.bid_calls + result.worker_calls
    assert not snapshots[-1]["in_flight"]
    assert snapshots[-1]["crashed"] is crashed
    assert "不应泄漏异常正文" not in repr(result) + repr(snapshots)
    if phase == "worker":
        assert result.subtask_results[0]["crashed"] is True


def test_single_delegates_feedback_and_crashed(tmp_path, monkeypatch):
    worker = Mock(return_value={"passed": False, "failure_class": "agent_exception",
                              "crashed": True, "elapsed_s": 0, "calls": 4})
    monkeypatch.setattr("mas.orchestrator.run_agent", worker)
    result = run_orchestrated("完成", "result.md", [], None, FileTools(tmp_path),
                              Budget(10, 10000, 10), list,
                              feedback_mode="structured", stall_limit=3)
    assert result.crashed
    assert worker.call_args.kwargs["feedback_mode"] == "structured"
    assert worker.call_args.kwargs["stall_limit"] == 3


def test_root_parent_symlink_publication_refused(tmp_path):
    (tmp_path / "outside").mkdir()
    (tmp_path / "linked").symlink_to(tmp_path / "outside", target_is_directory=True)
    tools = FileTools(tmp_path, writable_paths=("linked/result.md",))
    result = run_orchestrated(
        "分别完成", "linked/result.md", [], FakeLLM(script([task("linked/result.md")])),
        tools, Budget(10, 4_000_000, 120), lambda: [{"passed": True}],
        routing=RoutingDecision("fan_out", "测试"), worker_ids=("worker",),
    )
    assert result.failure_class == "safety_error"
    assert not (tmp_path / "outside/result.md").exists()


def test_nested_staging_and_primary_publication(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "in").mkdir()
    (tmp_path / "in/source.md").write_text("输入")
    tasks = [task("out/result.md", ["in/source.md"])]
    tools = FileTools(tmp_path, writable_paths=("out/result.md",))
    result = run_orchestrated(
        "分别完成", "out/result.md", ["in/source.md"], FakeLLM(script(tasks)),
        tools, Budget(10, 4_000_000, 120), lambda: [{"passed": True}],
        routing=RoutingDecision("fan_out", "测试"), worker_ids=("worker",),
    )
    assert result.passed
    assert (tmp_path / "out/result.md").read_text() == "done"


def test_budget_stops_before_decomposition(tmp_path):
    llm = Mock()
    result = run(tmp_path, budget=Budget(0, 4_000_000, 120), llm=llm)
    assert result.failure_class == "budget_exceeded"
    assert result.total_calls == 0
    llm.complete.assert_not_called()


def test_worker_progress_error_keeps_completed_worker_ledger(tmp_path):
    def progress(state):
        if state["event"] == "worker_progress":
            raise RuntimeError("回调异常")
    result = run(tmp_path, progress=progress)
    assert result.crashed
    assert not result.passed
    assert len(result.subtask_results) == 1
    assert result.subtask_results[0]["crashed"]
    assert result.total_calls == 2


def test_progress_exception_fails_safely(tmp_path):
    result = run(tmp_path, progress=Mock(side_effect=RuntimeError("私密错误")))
    assert result.failure_class == "orchestrator_exception"
    assert result.crashed
    assert not result.passed
    assert "私密错误" not in repr(result)


def test_final_payload_available_without_progress(tmp_path):
    budget = Budget(50, 4_000_000, 120)
    reservation = budget.reserve(11, 7)
    budget.finish(reservation, 11, 7)
    result = run(tmp_path, [task(), task("other.md")], budget=budget,
                 verifier=lambda: [{"kind": "file_contains", "path": "result.md",
                                    "passed": False}],
                 feedback_mode="structured", stall_limit=2)
    serialized = asdict(result)
    telemetry = serialized.pop("telemetry")
    payload = {**telemetry, **serialized}
    required = {
        "passed", "failure_class", "crashed", "elapsed_s", "calls", "tokens",
        "prompt_tokens", "completion_tokens", "known_tokens", "usage_complete",
        "in_flight", "turn", "trace", "predicates", "repairs", "transcript",
        "feedback_mode", "stall_limit", "stall_events", "repeated_writes", "diagnostics",
    }
    assert required <= payload.keys()
    assert payload["calls"] == 6
    assert payload["total_calls"] == 5
    assert payload["known_tokens"] == payload["tokens"] == budget.total_tokens == 93
    assert payload["prompt_tokens"] == 61
    assert payload["completion_tokens"] == 32
    assert payload["usage_complete"] is True
    assert payload["in_flight"] is False
    assert payload["predicates"] == [{"kind": "file_contains", "path": "result.md",
                                      "passed": False, "reason": "predicate_miss"}]
    assert not payload["passed"]
    assert payload["transcript"]
    assert payload["feedback_mode"] == "structured"
    assert payload["stall_limit"] == 2


def test_single_preserves_entire_final_worker_payload(tmp_path, monkeypatch):
    final = {
        "passed": False, "failure_class": "llm_error", "crashed": False,
        "elapsed_s": 0.25, "calls": 3, "tokens": None, "known_tokens": 40,
        "prompt_tokens": 30, "completion_tokens": 10, "usage_complete": False,
        "in_flight": False, "turn": 2, "trace": [{"event": "llm"}],
        "predicates": [{"passed": False}], "repairs": 1,
        "transcript": [{"role": "user", "content": "任务"}],
        "feedback_mode": "structured", "stall_limit": 2, "stall_events": 1,
        "repeated_writes": 1, "diagnostics": {"failed_checks": 1},
        "error_type": "LLMError", "future_telemetry": {"value": 1},
    }
    monkeypatch.setattr("mas.orchestrator.run_agent", Mock(return_value=final))
    result = run_orchestrated("完成", "result.md", [], None, FileTools(tmp_path),
                              Budget(10, 10000, 10), list)
    assert result.telemetry == final
    final["future_telemetry"]["value"] = 2
    assert result.telemetry["future_telemetry"]["value"] == 1


@pytest.mark.parametrize("with_progress", [False, True])
@pytest.mark.parametrize("unknown_at", ["final", "progress"])
def test_unknown_worker_remains_unknown_after_success(tmp_path, monkeypatch,
                                                     with_progress, unknown_at):
    worker_count = 0
    def worker(*args, **kwargs):
        nonlocal worker_count
        worker_count += 1
        result = run_agent(*args, **kwargs)
        if worker_count == 1:
            unknown = {**result, "usage_complete": False, "tokens": None}
            if unknown_at == "final":
                return unknown
            kwargs["progress"](unknown)
        return result
    monkeypatch.setattr("mas.orchestrator.run_agent", worker)
    snapshots = []
    budget = Budget(50, 4_000_000, 120)
    result = run(tmp_path, [task(), task("other.md")], budget=budget,
                 progress=snapshots.append if with_progress else None)
    assert result.passed
    assert worker_count == 2
    assert result.telemetry["usage_complete"] is False
    assert result.telemetry["tokens"] is None
    assert result.telemetry["known_tokens"] == budget.total_tokens == 75
    assert result.telemetry["prompt_tokens"] == 50
    assert result.telemetry["completion_tokens"] == 25
    assert result.telemetry["in_flight"] is False
    if with_progress:
        first_unknown = next(i for i, state in enumerate(snapshots)
                             if not state["in_flight"] and not state["usage_complete"])
        assert all(not state["usage_complete"] and state["tokens"] is None
                   for state in snapshots[first_unknown:])
        assert snapshots[-1]["known_tokens"] == 75


@pytest.mark.parametrize("with_progress", [False, True])
def test_two_workers_accumulate_counters_without_double_counting(tmp_path, with_progress):
    tasks = [task(), task("other.md")]
    responses = [reply("decompose", {"subtasks": tasks})]
    for item in tasks:
        responses.append(reply("bid", {"score": 0.8, "rationale": "适合"}))
        for index, content in enumerate(("wrong", "wrong", None, "done")):
            responses.append(
                Reply("完成", (), 10, 5) if content is None else
                Reply(None, (ToolCall(str(index), "fs_write", json.dumps({
                    "path": item["artifact"], "content": content,
                })),), 10, 5)
            )
    snapshots = []
    result = run(tmp_path, tasks, llm=FakeLLM(responses),
                 progress=snapshots.append if with_progress else None)
    assert result.passed
    expected = {"turn": 8, "repairs": 2, "stall_events": 4, "repeated_writes": 2}
    for key, value in expected.items():
        assert result.telemetry[key] == value
        if with_progress:
            values = [state[key] for state in snapshots]
            assert values == sorted(values)
            assert values[-1] == value
    assert result.worker_calls == 8
    assert result.telemetry["usage_complete"] is True
    assert result.telemetry["tokens"] == 165
    assert set(result.telemetry["diagnostics"]["workers"]) == {"0", "1"}
    assert all(info["unchanged_failures"] == 2
               for info in result.telemetry["diagnostics"]["workers"].values())


@pytest.mark.parametrize("phase", ["decompose", "bid", "worker"])
def test_exception_preserves_full_reservation_charge(tmp_path, phase):
    responses = script([task()])
    fail_at = {"decompose": 1, "bid": 2, "worker": 3}[phase]
    class ReservedFailureLLM:
        def complete(self, messages, tools, budget, max_output_tokens):
            reservation = budget.reserve(100, max_output_tokens)
            if budget.calls == fail_at:
                budget.finish(reservation)
                raise LLMError("不可公开的错误")
            budget.finish(reservation, 10, 5)
            return responses[budget.calls - 1]
    budget = Budget(50, 4_000_000, 120)
    result = run(tmp_path, llm=ReservedFailureLLM(), budget=budget)
    charge = 100 + (256 if phase == "bid" else 1024)
    assert budget.total_tokens == (fail_at - 1) * 15 + charge
    assert budget.remaining_tokens == budget.max_tokens - budget.total_tokens
    assert result.telemetry["known_tokens"] == budget.total_tokens
    assert result.total_calls == fail_at
    assert not result.passed


def test_final_predicates_never_fall_back_to_worker_on_exception(tmp_path, monkeypatch):
    def worker(*args, **kwargs):
        kwargs["progress"]({"predicates": [{"passed": True, "path": "other.md"}],
                            "repairs": 1, "in_flight": True, "tokens": None,
                            "usage_complete": False})
        raise RuntimeError("私密错误")
    monkeypatch.setattr("mas.orchestrator.run_agent", worker)
    snapshots = []
    result = run(tmp_path, progress=snapshots.append)
    assert result.crashed
    assert result.telemetry["predicates"] == snapshots[-1]["predicates"] == []
    assert result.telemetry["repairs"] == snapshots[-1]["repairs"] == 1
    assert result.telemetry["usage_complete"] is False
    assert result.telemetry["tokens"] is None


@pytest.mark.parametrize("messages", [
    [{"role": "user", "content": "数据"}] * 1000,
    [{"role": "user", "content": "数据" * 1000}] * 100,
    [{"role": "user", "content": "数据" * 128_000}],
])
def test_fanout_transcript_is_bounded(tmp_path, monkeypatch, messages):
    def worker(*args, **kwargs):
        result = run_agent(*args, **kwargs)
        result["transcript"] = messages
        kwargs["progress"](result)
        return result
    monkeypatch.setattr("mas.orchestrator.run_agent", worker)
    snapshots = []
    result = run(tmp_path, progress=snapshots.append)
    assert result.passed
    for state in [*snapshots, result.telemetry]:
        for transcript in (state["transcript"], state["worker"].get("transcript", [])):
            assert len(transcript) <= 128
            assert len(json.dumps(transcript, ensure_ascii=False).encode("utf-8")) <= 128_000
