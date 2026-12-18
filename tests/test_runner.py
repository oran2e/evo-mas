"""Offline integration and regression tests for the benchmark contract."""
import json

import pytest

from bench.metrics import aggregate, percentile
from bench.runner import TaskError, execute_stub, load_task, run
from mas.tools.fs import FileTools


def task_data(task_id="t1", content="Status: complete"):
    return {"id": task_id, "goal": "Write a verified artifact", "split": "smoke",
            "artifact": "result.md", "seconds": 3,
            "actions": [{"tool": "fs_write", "arguments": {"path": "result.md", "content": content}}],
            "done_when": [{"kind": "file_contains", "path": "result.md", "text": "Status: complete"}]}


def save_task(path, task):
    path.write_text("# Task\n\n```json\n" + json.dumps(task) + "\n```\n", encoding="utf-8")


def test_smoke_report_is_real_artifact(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    save_task(tasks / "01.md", task_data())
    out = tmp_path / "report.json"
    report = run(tasks, out)
    assert json.loads(out.read_text(encoding="utf-8")) == report
    assert report["status"] == "completed"
    assert report["aggregate"]["TCR"] == 1
    assert report["aggregate"]["TCR_sub"] is None
    assert report["aggregate"]["Turns"] == report["aggregate"]["Tokens"] == 0
    assert report["backend"] == "stub"
    assert len(list((tmp_path / "workspaces").glob("*/task_*/result.md"))) == 1


@pytest.mark.parametrize("content", ["", "garbage", "<<<<<<<\nStatus: complete"])
def test_bad_output_never_passes(tmp_path, content):
    task = task_data(content=content)
    task["done_when"].append({"kind": "no_conflict_marker", "path": "result.md"})
    result = execute_stub(task, tmp_path)
    assert not result["passed"]
    assert result["failure_class"] == "predicate_miss"


def test_conflict_beyond_agent_output_cap_is_detected(tmp_path):
    task = task_data(content="Status: complete\n" + "x" * 9000 + "<<<<<<<")
    task["done_when"].append({"kind": "no_conflict_marker", "path": "result.md"})
    assert not execute_stub(task, tmp_path)["passed"]


def test_missing_output(tmp_path):
    task = task_data()
    task["actions"] = []
    assert not execute_stub(task, tmp_path)["passed"]


@pytest.mark.parametrize("predicates", [[], [{"kind": "file_exists", "path": "result.md"}],
                                       [{"kind": "no_conflict_marker", "path": "result.md"}],
                                       [{"kind": "file_contains", "path": "other.md", "text": "ok"}],
                                       [{"kind": "file_contains", "path": "result.md", "regex": "(a+)+"}],
                                       [{"kind": "script_exits_zero", "path": "run.py"}]])
def test_contract_rejects_weak_or_unsafe_predicates(tmp_path, predicates):
    task = task_data()
    task["done_when"] = predicates
    path = tmp_path / "task.md"
    save_task(path, task)
    with pytest.raises(TaskError):
        load_task(path)


@pytest.mark.parametrize("value", [True, -1, 0, float("nan"), float("inf"), "5"])
def test_invalid_deadline_rejected(tmp_path, value):
    task = task_data()
    task["seconds"] = value
    path = tmp_path / "task.md"
    save_task(path, task)
    with pytest.raises(TaskError):
        load_task(path)


def test_invalid_task_does_not_stop_batch(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    (tasks / "01_bad.md").write_text("no contract", encoding="utf-8")
    save_task(tasks / "02_good.md", task_data())
    report = run(tasks, tmp_path / "report.json")
    assert report["aggregate"]["passed_tasks"] == 1
    assert report["aggregate"]["total_tasks"] == 2
    assert report["aggregate"]["TCR"] == 0.5
    assert report["tasks"][0]["failure_class"] == "invalid_task"


def test_tool_failure_does_not_stop_batch(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    bad = task_data("bad")
    bad["actions"][0]["arguments"]["path"] = "../escape.md"
    save_task(tasks / "01.md", bad)
    save_task(tasks / "02.md", task_data("good"))
    report = run(tasks, tmp_path / "report.json")
    assert report["tasks"][0]["failure_class"] == "tool_error"
    assert report["tasks"][1]["passed"]
    assert not (tmp_path / "escape.md").exists()


def test_duplicate_ids_fail(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    save_task(tasks / "01.md", task_data())
    save_task(tasks / "02.md", task_data())
    report = run(tasks, tmp_path / "report.json")
    assert report["tasks"][1]["failure_class"] == "invalid_task"


def test_task_deadline_is_hard_and_report_survives(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    task = task_data()
    task["seconds"] = 0.000001
    save_task(tasks / "01.md", task)
    report = run(tasks, tmp_path / "report.json")
    assert report["tasks"][0]["failure_class"] == "task_deadline"
    assert not report["tasks"][0]["passed"]


def test_global_deadline_marks_every_task(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    for i in range(3):
        save_task(tasks / f"{i}.md", task_data(str(i)))
    report = run(tasks, tmp_path / "report.json", run_seconds=0.000001)
    assert report["aggregate"]["total_tasks"] == 3
    assert report["aggregate"]["passed_tasks"] == 0
    assert set(report["aggregate"]["failure_counts"]) == {"run_deadline"}


def test_repeated_runs_cannot_reuse_artifact(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    save_task(tasks / "01.md", task_data())
    first = run(tasks, tmp_path / "report.json")
    assert first["tasks"][0]["passed"]
    task = task_data()
    task["actions"] = []
    save_task(tasks / "01.md", task)
    second = run(tasks, tmp_path / "report.json")
    assert second["run_id"] != first["run_id"]
    assert not second["tasks"][0]["passed"]


def test_missing_or_empty_task_directory_reports_failure(tmp_path):
    for path in [tmp_path / "missing", tmp_path]:
        report = run(path, tmp_path / "out" / "report.json")
        assert report["status"] == "aborted"
        assert report["aggregate"]["TCR"] is None


def test_verifier_uses_bounded_safe_text_only(tmp_path):
    from bench.runner import verify
    tools = FileTools(tmp_path)
    tools.write("result.md", "Status: complete\n")
    assert all(check["passed"] for check in verify(task_data(), tools))


def test_duplicate_json_key_rejected(tmp_path):
    path = tmp_path / "task.md"
    path.write_text('```json\n{"id":"a", "id":"b"}\n```', encoding="utf-8")
    with pytest.raises(TaskError, match="duplicate_json_key"):
        load_task(path)


def test_unclosed_json_fence_rejected(tmp_path):
    path = tmp_path / "task.md"
    path.write_text("```json\n" + json.dumps(task_data()), encoding="utf-8")
    with pytest.raises(TaskError, match="not_closed"):
        load_task(path)


def test_unknown_task_fields_rejected(tmp_path):
    task = task_data()
    task["unsandboxed_command"] = "unsupported"
    path = tmp_path / "task.md"
    save_task(path, task)
    with pytest.raises(TaskError, match="invalid_task_fields"):
        load_task(path)


def test_json_string_can_contain_fence_characters(tmp_path):
    task = task_data(content="Status: complete\n```json\nexample\n```\n")
    path = tmp_path / "task.md"
    save_task(path, task)
    assert load_task(path) == task


@pytest.mark.parametrize("seconds", [0, -1, True])
def test_invalid_run_deadline_still_writes_report(tmp_path, seconds):
    report = run(tmp_path, tmp_path / "report.json", seconds)
    assert report["status"] == "aborted"
    assert json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["errors"]


def test_metrics_empty_and_percentiles():
    assert aggregate([])["TCR"] is None
    assert percentile([], 0.5) is None
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
    assert percentile([1, 2, 3, 4], 0.95) == pytest.approx(3.85)
