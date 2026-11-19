"""P2 integration tests; fixed fake traces are not model-accuracy measurements."""
import json
from pathlib import Path

import pytest

from bench.metrics import aggregate
from bench.runner import TaskError, isolated_task, load_task, run
from mas.tools.fs import FileTools

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "bench/tasks/development"
FIXTURE = ROOT / "bench/fixtures/development.json"


def test_five_fake_tasks_through_real_tool_loop(tmp_path):
    report = run(TASKS, tmp_path / "report.json", backend="fake", fixture=FIXTURE)
    assert report["status"] == "completed"
    assert report["aggregate"]["passed_tasks"] == report["aggregate"]["total_tasks"] == 15
    assert report["aggregate"]["Turns"] == 36
    assert report["aggregate"]["Tokens"] == 4320
    assert report["token_source"] == "synthetic_fixture"
    assert report["split"] == "development"
    assert [row["calls"] for row in report["tasks"]] == [2, 2, 2, 2, 4, 2, 2, 2, 2, 2, 2, 2, 2, 4, 4]
    assert report["tasks"][-1]["repairs"] == 1
    assert report["fixture_sha256"]
    for row in report["tasks"]:
        assert row["task_sha256"] and row["family"]
        assert row["usage_complete"]
        assert any(event["event"] == "tool" for event in row["trace"])
        assert "done_when" not in json.dumps(row["transcript"][1], ensure_ascii=False)
        assert (tmp_path / row["workspace"]).is_dir()


def test_repetitions_have_independent_workspaces(tmp_path):
    report = run(TASKS, tmp_path / "report.json", backend="fake", fixture=FIXTURE, repeats=2)
    assert report["aggregate"]["passed_tasks"] == 30
    assert report["aggregate"]["Turns"] == 72
    assert len({row["workspace"] for row in report["tasks"]}) == 30
    assert {row["repetition"] for row in report["tasks"]} == {0, 1}


@pytest.mark.parametrize("options", [{"backend": "live"},
                                    {"backend": "live", "allow_live": True},
                                    {"backend": "fake"}, {"backend": "unknown"},
                                    {"max_repairs": 2}, {"max_calls": True}, {"repeats": 0}])
def test_invalid_or_unconfigured_backend_has_report_without_network(tmp_path, monkeypatch, options):
    for name in ("HKGAI_API_KEY", "HKGAI_BASE_URL", "HKGAI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    report = run(TASKS, tmp_path / "report.json", **options)
    assert report["status"] == "aborted"
    assert report["errors"]
    assert (tmp_path / "report.json").is_file()


def test_actions_forbidden_for_model_task(tmp_path):
    original = load_task(TASKS / "01_brief.md", backend="fake")
    original["actions"] = []
    path = tmp_path / "task.md"
    path.write_text("```json\n" + json.dumps(original) + "\n```", encoding="utf-8")
    with pytest.raises(TaskError, match="invalid_task_fields"):
        load_task(path, backend="fake")


def test_fake_cannot_be_used_for_heldout_split(tmp_path):
    task = load_task(TASKS / "01_brief.md", backend="fake")
    task["split"] = "heldout"
    path = tmp_path / "task.md"
    path.write_text("```json\n" + json.dumps(task) + "\n```", encoding="utf-8")
    with pytest.raises(TaskError, match="fake_only"):
        load_task(path, backend="fake")
    assert load_task(path, backend="live")["split"] == "heldout"


@pytest.mark.parametrize("name", ["brief.md", "BRIEF.MD"])
def test_input_cannot_precreate_artifact(tmp_path, name):
    task = load_task(TASKS / "01_brief.md", backend="fake")
    task["inputs"][name] = "precomputed answer"
    path = tmp_path / "task.md"
    path.write_text("```json\n" + json.dumps(task) + "\n```", encoding="utf-8")
    with pytest.raises(TaskError, match="collision"):
        load_task(path, backend="fake")


def test_input_files_are_not_writable_by_agent(tmp_path):
    (tmp_path / "input.txt").write_text("original", encoding="utf-8")
    tools = FileTools(tmp_path, writable_paths=("result.md",))
    assert not tools.write("input.txt", "changed").ok
    assert not tools.write("undeclared.md", "unexpected").ok
    assert tools.write("result.md", "ok").ok
    assert tools.read("input.txt").stdout == "original"
    assert not (tmp_path / "undeclared.md").exists()


def test_partial_unknown_usage_is_not_false_zero():
    report = aggregate([{"passed": False, "failure_class": "task_deadline", "elapsed_s": 1,
                         "calls": 2, "tokens": None, "known_tokens": 123,
                         "usage_complete": False, "crashed": False}])
    assert report["Tokens"] is None
    assert report["KnownTokens"] == 123
    assert report["Turns"] == 2
    assert not report["UsageComplete"]


def test_fixture_missing_task_does_not_crash_runner(tmp_path):
    fixture = tmp_path / "fixture.json"
    fixture.write_text("{}", encoding="utf-8")
    report = run(TASKS, tmp_path / "report.json", backend="fake", fixture=fixture)
    assert report["status"] == "failed"
    assert report["aggregate"]["total_tasks"] == 15
    assert report["aggregate"]["passed_tasks"] == 0
    assert not report["aggregate"]["CrashRate"]


def test_duplicate_ids_remain_invalid_on_every_repeat(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    task = load_task(TASKS / "01_brief.md", backend="fake")
    for name in ("01.md", "02.md"):
        (tasks / name).write_text("```json\n" + json.dumps(task) + "\n```", encoding="utf-8")
    report = run(tasks, tmp_path / "report.json", backend="fake", fixture=FIXTURE, repeats=2)
    assert report["aggregate"]["passed_tasks"] == 2
    assert [row["failure_class"] for row in report["tasks"][2:]] == ["invalid_task", "invalid_task"]


def test_parent_timeout_preserves_progress_and_unknown_usage(tmp_path, monkeypatch):
    from types import SimpleNamespace

    state = {"calls": 2, "known_tokens": 240, "tokens": 240, "in_flight": True,
             "trace": [{"event": "tool", "ok": True}], "predicates": []}

    class Connection:
        def __init__(self):
            self.messages = [{"event": "progress", "state": state}]
        def recv(self):
            if self.messages:
                return self.messages.pop(0)
            import threading
            threading.Event().wait(0.03)
            raise EOFError()
        def close(self):
            return None

    class Process:
        pid = None
        def start(self):
            self.pid = 1
        def is_alive(self):
            return False
        def join(self, timeout):
            return None

    context = SimpleNamespace(Pipe=lambda **kwargs: (Connection(), Connection()),
                              Process=lambda **kwargs: Process())
    monkeypatch.setattr("bench.runner.mp.get_context", lambda kind: context)
    result = isolated_task({"id": "test"}, tmp_path, 0.01, {"backend": "fake"})
    assert result["failure_class"] == "task_deadline"
    assert result["calls"] == 3
    assert result["known_tokens"] == 240
    assert result["tokens"] is None
    assert result["trace"] == state["trace"]
    assert not result["usage_complete"]


def test_fake_hard_deadline_marks_usage_unknown(tmp_path):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    task = load_task(TASKS / "01_brief.md", backend="fake")
    task["seconds"] = 0.000001
    (tasks / "01.md").write_text("```json\n" + json.dumps(task) + "\n```", encoding="utf-8")
    report = run(tasks, tmp_path / "report.json", backend="fake", fixture=FIXTURE)
    assert report["tasks"][0]["failure_class"] == "task_deadline"
    assert not report["tasks"][0]["passed"]
    assert report["aggregate"]["Tokens"] is None
