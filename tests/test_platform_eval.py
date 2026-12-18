import io
import json
import socket
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest

from bench import platform_eval as pe
from mas.llm import Budget, FakeLLM, LLMError, Reply, ToolCall
from mas.platform import CollaborationSession


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("离线测试禁止网络与外部执行")

    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr("subprocess.Popen", denied)


def task(identifier="eval-1", text="验收依据"):
    return {"id": identifier, "goal": "在 result.md 写出验收依据",
            "checks": [{"path": "result.md", "contains": text}]}


def manifest(tmp_path, *, training=True):
    data = {"scope": "development", "official": False, "tasks": [task()],
            "train_tasks": [task("train-1")] if training else []}
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def call(name, **args):
    return Reply(None, (ToolCall(uuid4().hex, name, json.dumps(args)),), 2, 3)


def write(content="验收依据", path="result.md"):
    return call("fs_write", path=path, content=content)


def finish(path="result.md", **kwargs):
    return call("finish", summary="全部验收已通过", artifact=path, **kwargs)


def run_script(tmp_path, replies, *, mode="single", limits=None, current_task=None):
    llm = FakeLLM(replies)
    result = pe.run_task(current_task or task(), mode, tmp_path.resolve() / "session",
                         limits or pe.Limits(), lambda t, m: llm, synthetic=True)
    return result, llm


def test_cli_all_modes_with_tmp_manifest(tmp_path, capsys):
    output = tmp_path / "out"
    assert pe.main(["--manifest", str(manifest(tmp_path)), "--output", str(output)]) == 0
    report = json.loads((output / "results.json").read_text())
    assert json.loads(capsys.readouterr().out) == report
    assert report["scope"] == "development" and report["official"] is False
    assert report["synthetic"] is True and report["backend"] == "fake"
    assert set(report["modes"]) == set(pe.MODES)
    for mode, data in report["modes"].items():
        assert data["aggregate"]["task_count"] == 1
        assert data["aggregate"]["completion_rate"] == 1
        row = data["tasks"][0]
        assert row["budget"] == report["budget_per_task"]
        assert row["checks"] == [{"path": "result.md", "passed": True}]
        assert row["elapsed_s"] >= 0 and row["tokens"] > 0
        assert row["candidate"]["agent"] == ("coder" if mode == "single" else "coordinator")
        assert row["dispatch_count"] == (0 if mode == "single" else 1)
    memory = report["modes"]["memory"]
    assert memory["training"]["aggregate"]["task_count"] == 1
    assert memory["training"]["aggregate"]["calls"] > 0
    assert memory["tasks"][0]["memory_retrieved_count"] > 0
    assert memory["memory_status"] == "memory-train-attempted"
    text = (output / "report.md").read_text()
    for label in ("development", "non-official", "synthetic", "成本单列", "硬终止"):
        assert label in text


def test_memory_untrained_and_no_eval_contamination(tmp_path):
    path = manifest(tmp_path, training=False)
    data = json.loads(path.read_text())
    data["tasks"].append(task("eval-2"))
    path.write_text(json.dumps(data))
    report = pe.run_evaluation(path, tmp_path / "out", pe.Limits(), modes=("memory",))
    memory = report["modes"]["memory"]
    assert memory["memory_status"] == "memory-untrained"
    assert memory["training"]["aggregate"]["completion_rate"] is None
    assert all(row["memory_retrieved_count"] == 0 for row in memory["tasks"])
    assert list((tmp_path / "out/memory/train-memory").iterdir()) == []
    assert "memory-untrained" in (tmp_path / "out/report.md").read_text()


def test_trained_memory_is_identical_seed_for_each_eval(tmp_path):
    path = manifest(tmp_path)
    data = json.loads(path.read_text())
    data["tasks"].append(task("eval-2"))
    path.write_text(json.dumps(data))
    pe.run_evaluation(path, tmp_path / "out", pe.Limits(), modes=("memory",))
    root = tmp_path / "out/memory"
    train = json.loads((root / "train-memory/coordinator.json").read_text())["records"]
    assert len(train) == 1
    for index in range(2):
        records = json.loads((root / f"eval-memory-{index}/coordinator.json").read_text())["records"]
        assert records[:-1] == train and len(records) == 2


@pytest.mark.parametrize("mutation", [
    lambda d: d.update(scope="official"),
    lambda d: d.update(official=True),
    lambda d: d.pop("official"),
    lambda d: d.update(tasks=[]),
    lambda d: d["tasks"].append(task()),
    lambda d: d.update(train_tasks=[task()]),
    lambda d: d["tasks"][0].update(goal=""),
    lambda d: d["tasks"][0].update(id="../bad"),
    lambda d: d["tasks"][0].update(checks=[]),
    lambda d: d["tasks"][0]["checks"][0].update(contains=""),
    lambda d: d["tasks"][0]["checks"][0].update(contains=["x"]),
    lambda d: d["tasks"][0]["checks"][0].update(path="../result.md"),
    lambda d: d["tasks"][0]["checks"][0].update(path="/tmp/result.md"),  # robustness-purpose: R8 rejected-input manifest-absolute-path-rejected
    lambda d: d["tasks"][0]["checks"][0].update(path="result.py"),
    lambda d: d["tasks"][0]["checks"][0].update(path="secret.md"),
])
def test_manifest_rejects_invalid_or_overlapping_tasks(tmp_path, mutation, monkeypatch):
    path = manifest(tmp_path)
    data = json.loads(path.read_text())
    mutation(data)
    path.write_text(json.dumps(data))
    original_open = io.open
    reads = []

    def manifest_only(file, mode="r", *args, **kwargs):
        assert file == path and mode == "r", "unexpected manifest target access"
        reads.append(file)
        return original_open(file, mode, *args, **kwargs)

    access = Mock(side_effect=AssertionError("unexpected filesystem access"))
    with monkeypatch.context() as patch:
        patch.setattr(io, "open", manifest_only)
        patch.setattr("builtins.open", access)
        patch.setattr("os.open", access)
        patch.setattr(Path, "stat", access)
        patch.setattr(Path, "lstat", access)
        with pytest.raises(ValueError):
            pe.load_manifest(path)
    assert reads == [path]
    access.assert_not_called()


def test_manifest_rejects_duplicate_json_fields(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"scope":"development","scope":"development"}')
    with pytest.raises(ValueError, match="重复"):
        pe.load_manifest(path)


def test_single_really_denies_communication_and_external_tools(tmp_path):
    attempts = [call("delegate", agent="reviewer", goal="审查", files=[]),
                call("message", to=["reviewer"], text="审查"),
                call("python_run", path="x.py"),
                call("git_publish", paths=["result.md"], message="发布"),
                call("web_search", query="查询")]
    row, llm = run_script(tmp_path, [*attempts, write(), finish()])
    assert row["completed"] and row["dispatch_count"] == 0
    replies = [json.loads(m["content"]) for m in llm.requests[-1]["messages"] if m["role"] == "tool"]
    assert [r["error"] for r in replies[:5]] == ["TOOL_NOT_ALLOWED"] * 5
    for request in llm.requests:
        names = {t["function"]["name"] for t in request["tools"]}
        assert not names & {"delegate", "message", "python_run", "git_publish", "web_search"}
        assert "角色：coder" in request["messages"][0]["content"]


@pytest.mark.parametrize("replies", [
    [write("错误内容"), finish()],
    [write(), write("无关正文", "other.md"), finish("other.md")],
    [Reply("验收依据，全部通过")],
    [call("ask_human", question="帮忙通过")],
    [write(), finish("missing.md")],
])
def test_self_report_missing_or_unsubmitted_text_cannot_pass(tmp_path, replies):
    row, _ = run_script(tmp_path, replies)
    assert not row["completed"]
    assert pe.aggregate([row])["completion_rate"] == 0


def test_multi_denies_external_tools_for_every_profile(tmp_path):
    session = CollaborationSession(tmp_path.resolve() / "s", FakeLLM([]), Budget(24, 200000, 120),
                                   memory_enabled=False, auto_dispatch=True)
    pe.configure_session(session, "multi")
    for profile in session.profiles.values():
        assert {"delegate", "message"} <= set(profile.tools)
        assert not set(profile.tools) & {"python_run", "git_publish", "web_search"}
    tools = pe.MarkdownTools(session.workspaces["coder"])
    assert not tools.dispatch("fs_write", {"path": "x.py", "content": "raise SystemExit"})["ok"]
    assert not tools.dispatch("python_run", {"path": "x.py"})["ok"]


def test_final_verifier_uses_full_text_and_rejects_links(tmp_path):
    session = CollaborationSession(tmp_path.resolve() / "s", FakeLLM([]), Budget(24, 200000, 120),
                                   memory_enabled=False)
    session._final = {"agent": "coder", "artifact": "result.md", "files": []}
    workspace = session.workspaces["coder"]
    (workspace / "result.md").write_text("x" * 50000 + "验收依据")
    assert pe.verify_final(session, task())[0]["passed"]
    external = tmp_path / "external.md"
    external.write_text("验收依据")
    link = workspace / "linked.md"
    link.symlink_to(external)
    session._final["artifact"] = link.name
    linked_task = task()
    linked_task["checks"][0]["path"] = link.name
    assert link.is_symlink()
    assert pe.verify_final(session, linked_task) == [{"path": link.name, "passed": False}]
    assert (workspace / "result.md").read_text() == "x" * 50000 + "验收依据"


def test_handoff_original_name_checked_on_final_submission(tmp_path):
    session = CollaborationSession(tmp_path.resolve() / "s", FakeLLM([]), Budget(24, 200000, 120),
                                   memory_enabled=False)
    session._final = {"agent": "coordinator", "artifact": "handoff_abc.md", "files": []}
    session._original_names["coordinator"]["handoff_abc.md"] = "result.md"
    (session.workspaces["coordinator"] / "handoff_abc.md").write_text("验收依据")
    assert pe.verify_final(session, task())[0]["passed"]


@pytest.mark.parametrize("limits", [pe.Limits(max_calls=0), pe.Limits(max_calls=1),
                                    pe.Limits(max_tokens=0), pe.Limits(seconds=0)])
def test_same_exhausted_budget_counts_failures_in_all_modes(tmp_path, limits):
    report = pe.run_evaluation(manifest(tmp_path), tmp_path / "out", limits)
    for mode in report["modes"].values():
        assert mode["aggregate"]["task_count"] == 1
        assert mode["aggregate"]["completion_rate"] == 0
        assert mode["tasks"][0]["budget"] == limits.as_dict()


def test_unknown_tokens_and_harness_failure_stay_in_denominator(tmp_path):
    failed, _ = run_script(tmp_path, [LLMError("故障")])
    assert failed["tokens"] is None
    good = {**failed, "completed": True, "tokens": 10}
    summary = pe.aggregate([failed, good])
    assert summary["completion_rate"] == 0.5
    assert summary["tokens"] is None and summary["known_tokens"] == 10
    assert summary["unknown_token_tasks"] == 1

    def broken_factory(*args):
        raise RuntimeError("不得泄露的凭据")

    broken = pe.run_task(task(), "single", tmp_path / "broken", pe.Limits(), broken_factory,
                         synthetic=True)
    assert not broken["completed"] and broken["error"] == "HARNESS_ERROR"
    assert broken["tokens"] is None and "凭据" not in json.dumps(broken)


@pytest.mark.parametrize("extra", [
    ["--backend", "live"],
    ["--backend", "live", "--allow-live"],
    ["--backend", "live", "--env-file", "/missing"],
    ["--env-file", "/missing"],
    ["--allow-live"],
])
def test_live_requires_both_explicit_flags(tmp_path, monkeypatch, extra):
    def forbidden(*args, **kwargs):
        pytest.fail("参数校验前不得读凭据或初始化 live")

    monkeypatch.setattr(pe.Config, "from_env", forbidden)
    monkeypatch.setattr(pe, "LiveLLM", forbidden)
    with pytest.raises(SystemExit) as exc:
        pe.main(["--manifest", str(manifest(tmp_path)), "--output", str(tmp_path / "out"), *extra])
    assert exc.value.code == 2
    assert not (tmp_path / "out").exists()


def test_live_uses_only_explicit_env_file(tmp_path, monkeypatch, capsys):
    env = tmp_path / "explicit.env"
    env.write_text("仅占位，配置由受信测试替身提供")
    sentinel = type("ConfigStub", (), {"model": "测试替身"})()
    received = []

    def from_env(path, environ):
        assert path == env and environ == {}
        return sentinel

    def live(config):
        received.append(config)
        return pe.synthetic_llm(task(), "single")

    monkeypatch.setattr(pe.Config, "from_env", from_env)
    monkeypatch.setattr(pe, "LiveLLM", live)
    assert pe.main(["--manifest", str(manifest(tmp_path)), "--output", str(tmp_path / "out"),
                    "--backend", "live", "--allow-live", "--env-file", str(env),
                    "--modes", "single"]) == 0
    assert received == [sentinel]
    assert json.loads(capsys.readouterr().out)["backend"] == "live"


def test_multiple_checks_require_all_submitted_documents(tmp_path):
    current = task()
    current["checks"].extend([{"path": "result.md", "contains": "第二条"},
                              {"path": "appendix.md", "contains": "附录"}])
    row, _ = run_script(tmp_path, [write("验收依据，第二条"), write("附录", "appendix.md"),
                                  finish(files=["appendix.md"])], current_task=current)
    assert row["completed"] and len(row["checks"]) == 3
    bad_root = tmp_path / "bad"
    bad_root.mkdir()
    row, _ = run_script(bad_root, [write("验收依据，第二条"), write("错误", "appendix.md"),
                                  finish(files=["appendix.md"])], current_task=current)
    assert not row["completed"]
    assert [c["passed"] for c in row["checks"]] == [True, True, False]


def test_delegated_candidate_does_not_replace_final_text(tmp_path):
    row, _ = run_script(tmp_path, [
        call("delegate", agent="coder", goal="写出验收依据", files=[]), write(), finish(),
        write("无关最终文本"), finish(),
    ], mode="multi")
    assert not row["completed"]
    assert row["candidate"]["agent"] == "coordinator"
    assert row["checks"] == [{"path": "result.md", "passed": False}]


def test_task_failure_does_not_skip_remaining_tasks(tmp_path, monkeypatch):
    path = manifest(tmp_path, training=False)
    data = json.loads(path.read_text())
    data["tasks"].append(task("eval-2"))
    path.write_text(json.dumps(data))
    original = pe.synthetic_llm

    def scripted(current, mode):
        return FakeLLM([]) if current["id"] == "eval-1" else original(current, mode)

    monkeypatch.setattr(pe, "synthetic_llm", scripted)
    report = pe.run_evaluation(path, tmp_path / "out", pe.Limits())
    for data in report["modes"].values():
        assert data["aggregate"]["task_count"] == 2
        assert data["aggregate"]["completion_rate"] == 0.5
        assert data["aggregate"]["tokens"] is None
        assert [r["completed"] for r in data["tasks"]] == [False, True]


def test_output_not_overwritten_and_invalid_limits(tmp_path):
    path = manifest(tmp_path)
    with pytest.raises(FileExistsError):
        pe.run_evaluation(path, tmp_path, pe.Limits())
    for kwargs in ({"seconds": float("nan")}, {"max_calls": True}, {"max_tokens": -1}):
        with pytest.raises(ValueError):
            pe.Limits(**kwargs)
