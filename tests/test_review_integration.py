"""Review integration regressions: offline scripts only, real spawn/IPC/hard deadlines, and no environment configuration reads."""
from __future__ import annotations

import copy
import hashlib
import json
import multiprocessing as mp
import os
import threading
import time
from pathlib import Path

import pytest

from bench import runner, splits
from mas.llm import FakeLLM

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "bench/tasks/orchestrator"
FIXTURE = ROOT / "bench/fixtures/orchestrator.json"


def write_task(path, task):
    path.write_text("```json\n" + json.dumps(task, ensure_ascii=False) + "\n```\n",
                    encoding="utf-8")


def task_contract():
    return runner.load_task(TASKS / "01_fanout.md", backend="fake")


def options(records, **overrides):
    return {"backend": "fake", "records": records, "multi_agent": True,
            "seconds": 30, "max_calls": 16, "max_tokens": 32000,
            "max_turns": 8, "max_repairs": 1, "max_output_tokens": 1024,
            "feedback_mode": "structured", "stall_limit": 2, **overrides}


def record(name=None, arguments=None, call_id="call"):
    calls = [] if name is None else [{"id": call_id, "name": name,
                                      "arguments": json.dumps(arguments)}]
    return {"content": None, "tool_calls": calls,
            "prompt_tokens": 100, "completion_tokens": 20}


def manifest_for(path, sources, assigned="development"):
    entries = []
    for source in sources:
        task = runner.read_task_object(source)
        entries.append({"id": task["id"], "family": task["family"],
                        "sha256": hashlib.sha256(source.read_bytes()).hexdigest()})
    body = splits.build_manifest(entries)
    for entry in body["tasks"]:
        entry["split"] = assigned
    save_manifest(path, body)
    return body


def save_manifest(path, body):
    body.update(splits._derived_metadata(body["tasks"], body["names"]))
    body["digest"] = splits.manifest_digest(body)
    path.write_text(json.dumps(body), encoding="utf-8")


def forbid_execution(monkeypatch):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError("无效任务不得读取配置或执行")

    monkeypatch.setattr(runner.Config, "from_env", forbidden)
    monkeypatch.setattr(runner, "LiveLLM", forbidden)
    monkeypatch.setattr(runner, "isolated_task", forbidden)
    return calls


@pytest.mark.parametrize("tamper", ["content", "family"])
def test_resigned_manifest_binds_actual_file_and_family(tmp_path, monkeypatch, tamper):
    sources = tmp_path / "tasks"
    sources.mkdir()
    source = sources / "01.md"
    task = task_contract()
    write_task(source, task)
    manifest_path = tmp_path / "manifest.json"
    body = manifest_for(manifest_path, [source])
    if tamper == "content":
        task["goal"] += " 补充说明。"
    else:
        task["family"] = "different_family"
    write_task(source, task)
    if tamper == "family":
        # Rebind the correct SHA so the failure demonstrably comes from the family check rather than digest validation.
        body["tasks"][0]["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    save_manifest(manifest_path, body)
    splits.validate_manifest(body)
    calls = forbid_execution(monkeypatch)
    report = runner.run(sources, tmp_path / "report.json", backend="live", allow_live=True,
                        split_manifest=manifest_path, split="development")
    assert report["status"] == "aborted"
    assert report["tasks"] == [] and calls == []
    assert report["errors"] == [{"error_type": "TaskError"}]


@pytest.mark.parametrize("duplicate", ["files", "unselected_files", "manifest"])
def test_duplicate_ids_abort_before_any_execution(tmp_path, monkeypatch, duplicate):
    sources = tmp_path / "tasks"
    sources.mkdir()
    source = sources / "01.md"
    task = task_contract()
    write_task(source, task)
    manifest_path = tmp_path / "manifest.json"
    body = manifest_for(manifest_path, [source])
    if duplicate == "manifest":
        body["tasks"].append(copy.deepcopy(body["tasks"][0]))
        save_manifest(manifest_path, body)
    elif duplicate == "unselected_files":
        task["id"] = "unselected"
        write_task(sources / "02.md", task)
        write_task(sources / "03.md", task)
    else:
        write_task(sources / "02.md", task)
    calls = forbid_execution(monkeypatch)
    report = runner.run(sources, tmp_path / "report.json", backend="live", allow_live=True,
                        split_manifest=manifest_path, split="development", repeats=2)
    assert report["status"] == "aborted"
    assert report["tasks"] == [] and calls == []


@pytest.mark.parametrize("pool", ["development", "selection"])
def test_public_pool_cannot_be_promoted_to_live_final(tmp_path, monkeypatch, pool):
    sources = tmp_path / "tasks"
    sources.mkdir()
    source = sources / "01.md"
    task = task_contract()
    task["split"] = pool
    write_task(source, task)
    manifest_path = tmp_path / "manifest.json"
    body = manifest_for(manifest_path, [source], assigned="heldout")
    calls = forbid_execution(monkeypatch)
    report = runner.run(sources, tmp_path / "report.json", backend="live", allow_live=True,
                        split_manifest=manifest_path, split="heldout")
    assert report["status"] == "aborted"
    assert report["tasks"] == [] and calls == []
    protocol = report["evaluation_protocol"]
    for key in ("schema_version", "strategy", "task_disjoint", "template_disjoint",
                "family_disjoint", "family_overlap", "all_splits_nonempty",
                "empty_splits", "family_coverage", "counts", "warnings"):
        assert protocol[key] == body[key]
    assert protocol["heldout_locked"] is True
    assert "Policy label only" in protocol["heldout_lock_notice"]
    assert "not a technical" in protocol["heldout_lock_notice"]


@pytest.mark.parametrize("top_level_passes", [True, False])
def test_fanout_through_runner_spawn_and_top_level_verifier(tmp_path, top_level_passes):
    sources = tmp_path / "tasks"
    sources.mkdir()
    task = task_contract()
    if not top_level_passes:
        task["done_when"][0]["text"] = "hidden_top_level_expectation"
    source = sources / "01.md"
    write_task(source, task)
    manifest_path = tmp_path / "manifest.json"
    manifest_for(manifest_path, [source])
    report = runner.run(sources, tmp_path / "report.json", backend="fake", fixture=FIXTURE,
                        max_calls=16, multi_agent=True, feedback_mode="structured", stall_limit=2,
                        split_manifest=manifest_path, split="development")
    row = report["tasks"][0]
    assert report["status"] == ("completed" if top_level_passes else "failed")
    assert row["passed"] is top_level_passes
    assert row["topology"] == "fan_out" and row["subtask_count"] == 2
    assert all(sub["passed"] for sub in row["subtask_results"])
    assert row["calls"] == 9
    assert (row["decompose_calls"], row["bid_calls"], row["worker_calls"]) == (1, 4, 4)
    assert row["tokens"] == row["known_tokens"] == 1080
    assert row["usage_complete"] is True and row["crashed"] is False
    assert row["predicates"] and row["trace"] and row["transcript"]
    assert row["feedback_mode"] == "structured" and row["stall_limit"] == 2
    assert report["aggregate"]["Turns"] == 9
    assert report["aggregate"]["Tokens"] == 1080
    workspace = tmp_path / row["workspace"]
    assert {p.name for p in workspace.iterdir() if p.is_file()} == {"source.txt", "report.md"}
    assert (workspace / "report.md").read_text() == "items: 2"
    assert not (workspace / "notes.md").exists()
    staged = row["subtask_results"][0]["workspace"]
    assert (workspace / staged / "notes.md").read_text() == "alpha, beta"
    assert "hidden_top_level_expectation" not in json.dumps(row["transcript"])
    persisted = json.loads((tmp_path / "report.json").read_text())
    assert persisted["tasks"][0] == row


def test_fixture_never_injects_grader_answers_into_requests(tmp_path, monkeypatch):
    task = task_contract()
    task["done_when"][0]["text"] = "private_grader_canary"
    llm = FakeLLM(runner.scripted_replies(runner.load_fixture(FIXTURE)[task["id"]]))
    monkeypatch.setattr(runner, "FakeLLM", lambda replies: llm)
    (tmp_path / "source.txt").write_text(task["inputs"]["source.txt"])
    result = runner.execute_agent(task, tmp_path, options([]))
    assert not result["passed"] and len(llm.requests) == 9
    for request in llm.requests:
        for message in request["messages"]:
            if message["role"] in {"system", "user"}:
                assert "private_grader_canary" not in message["content"]
                assert "items: 2" not in message["content"]
                assert "done_when" not in message["content"]


def test_single_route_preserves_feedback_stall_and_telemetry(tmp_path):
    task = task_contract()
    task["goal"] = "统计行数并写入 report.md。"
    bad_write = {"path": "report.md", "content": "wrong"}
    records = [record("fs_write", bad_write, "w1"), record(),
               record("fs_write", bad_write, "w2")]
    row = runner.isolated_task(task, tmp_path, 5, options(records))
    assert row["topology"] == "single" and not row["passed"]
    assert row["failure_class"] == "stalled" and row["crashed"] is False
    assert row["calls"] == row["worker_calls"] == row["turn"] == 3
    assert row["repairs"] == 1 and row["stall_events"] == 2
    assert row["repeated_writes"] == 1 and row["diagnostics"]["repeated_write"]
    assert row["feedback_mode"] == "structured" and row["stall_limit"] == 2
    assert row["predicates"] and row["tokens"] == 360 and row["usage_complete"]
    feedback = [json.loads(m["content"]) for m in row["transcript"] if m["role"] == "user"]
    assert any("guidance" in message for message in feedback)


def controlled_worker(task, workspace, connection, settings):
    """Spawn-compatible test entry point; keep the real runner worker and orchestration chain, replacing only the offline client."""
    from bench import runner as child_runner
    from mas import orchestrator

    mode = settings["test_mode"]

    class ControlledLLM(FakeLLM):
        def complete(self, messages, tools, budget, max_output_tokens=256):
            if mode == "deadline" and budget.calls == settings["block_after"]:
                Path(workspace, "blocked.json").write_text(json.dumps({
                    "pid": os.getpid(), "completed_calls": budget.calls,
                    "tokens": budget.total_tokens,
                }))
                threading.Event().wait(60)
                raise AssertionError("硬 deadline 应先终止子进程")
            if mode == "crash" and budget.calls == 1:
                raise RuntimeError("受控客户端异常")
            return super().complete(messages, tools, budget, max_output_tokens)

    child_runner.FakeLLM = ControlledLLM
    if mode == "unknown":
        original = orchestrator.run_agent

        def unknown_usage(*args, **kwargs):
            result = original(*args, **kwargs)
            result.update(tokens=None, usage_complete=False)
            kwargs["progress"](result)
            return result

        orchestrator.run_agent = unknown_usage
    child_runner.worker(task, workspace, connection, settings)


@pytest.mark.parametrize("mode", ["crash", "unknown"])
def test_single_crash_and_unknown_usage_survive_spawn(tmp_path, monkeypatch, mode):
    task = task_contract()
    task["goal"] = "写入统计结果。"
    records = [record("fs_read", {"path": "source.txt"}),
               record("fs_write", {"path": "report.md", "content": "items: 2"}, "w")]
    (tmp_path / "source.txt").write_text("alpha\nbeta\n")
    monkeypatch.setattr(runner, "worker", controlled_worker)
    row = runner.isolated_task(task, tmp_path, 5, options(records, test_mode=mode))
    assert row["topology"] == "single" and row["trace"] and row["transcript"]
    if mode == "crash":
        assert row["crashed"] is True and row["failure_class"] == "agent_exception"
        assert row["error_type"] == "RuntimeError" and row["calls"] == 1
    else:
        assert row["passed"] is True and row["crashed"] is False
        assert row["calls"] == 2 and row["known_tokens"] == 240
        assert row["tokens"] is None and row["usage_complete"] is False


@pytest.mark.parametrize("block_after,phase", [(3, "worker"), (5, "bid")])
def test_hard_deadline_interrupts_fanout_after_real_calls(tmp_path, monkeypatch, block_after, phase):
    task = task_contract()
    (tmp_path / "source.txt").write_text(task["inputs"]["source.txt"])
    records = runner.load_fixture(FIXTURE)[task["id"]]
    monkeypatch.setattr(runner, "worker", controlled_worker)
    started = time.monotonic()
    row = runner.isolated_task(task, tmp_path, 4,
                               options(records, test_mode="deadline", block_after=block_after))
    elapsed = time.monotonic() - started
    marker = json.loads((tmp_path / "blocked.json").read_text())
    assert marker["completed_calls"] == block_after
    assert marker["tokens"] == block_after * 120
    assert row["topology"] == "fan_out" and row["phase"] == phase
    assert row["failure_class"] == "task_deadline" and not row["passed"] and not row["crashed"]
    assert row["calls"] == block_after + 1 and row["call_count_estimated"] is True
    assert row["known_tokens"] == block_after * 120
    assert row["tokens"] is None and row["usage_complete"] is False
    assert row["decompose_calls"] == 1 and row["bid_calls"] == 2
    assert row["worker_calls"] == block_after - 3
    assert sum(event.get("call_delta", 0) for event in row["trace"]) == block_after
    assert row["transcript"] and row["feedback_mode"] == "structured"
    if block_after == 5:
        assert len(row["subtask_results"]) == 1 and row["subtask_results"][0]["passed"]
        staging = tmp_path / row["subtask_results"][0]["workspace"]
        assert (staging / "notes.md").is_file()
    assert not (tmp_path / "report.md").exists()
    assert elapsed < 8
    assert marker["pid"] not in {process.pid for process in mp.active_children()}
    metrics = runner.aggregate([row])
    assert metrics["Turns"] == block_after + 1
    assert metrics["KnownTokens"] == block_after * 120
    assert metrics["Tokens"] is None and not metrics["UsageComplete"]
