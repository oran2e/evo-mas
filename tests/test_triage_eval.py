"""Offline harness tests; scripted replies are never model capability evidence."""
import copy
import hashlib
import json
import os
import socket
import stat
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from bench import triage_eval as te
from mas.llm import Budget, FakeLLM, Reply, ToolCall
from mas.memory.store import MemoryStore
from mas.platform import CollaborationSession


@pytest.fixture
def no_cleanup(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("评测不得自动清理 scratch")

    monkeypatch.setattr(tempfile, "TemporaryDirectory", forbidden)
    monkeypatch.setattr(te.shutil, "rmtree", forbidden)
    monkeypatch.setattr(Path, "unlink", forbidden)
    monkeypatch.setattr(Path, "rmdir", forbidden)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("离线测试禁止网络、外部执行和真实 LLM")

    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(te, "LiveLLM", denied)


@pytest.fixture
def document():
    return te.load_tasks(te.DEFAULT_TASKS)


def tiny_task():
    return {"id": "unit-task", "records": [{"id": "u-9", "text": " ＲＥＦＵＮＤ\tNow "}]}


# This hand-written fixture is only protocol plumbing, never a measured backend.
UNIT_JSON = '[{"id":"u-9","category":"billing","normalized":"refund now"}]'


def call(name, **args):
    return Reply(None, (ToolCall(uuid4().hex, name, json.dumps(args)),), 2, 3)


def write(text=UNIT_JSON, path="result.md"):
    return call("fs_write", path=path, content=text)


def finish(path="result.md", files=None):
    return call("finish", summary="声明通过不能替代宿主验收", artifact=path, files=files or [])


def run_script(tmp_path, replies, *, mode="single", limits=None):
    llm = FakeLLM(replies)
    row = te.run_task(tiny_task(), mode, tmp_path.resolve() / "session", limits or te.Limits(),
                      lambda: llm, rep=1)
    return row, llm


def bare_session(tmp_path):
    return CollaborationSession(tmp_path.resolve() / "session", FakeLLM([]),
                                Budget(14, 70000, 100), memory_enabled=False)


def test_oracle_unicode_collision_empty_and_input_order():
    task = {"records": [
        {"id": "z", "text": "\tＲＥＦＵＮＤ\u00a0LoGiN\n"},
        {"id": "b", "text": "登录及退款"},
        {"id": "y", "text": "Straße\u2003oﬃce\tK"},
        {"id": "a", "text": "\t\n\u3000"},
        {"id": "e", "text": "preREFUNDpost"},
        {"id": "f", "text": "ReFuNd\u200b"},
        {"id": "g", "text": "ＬＯＧＩＮ"},
    ]}
    expected = [
        {"id": "z", "category": "human", "normalized": "refund login"},
        {"id": "b", "category": "human", "normalized": "登录及退款"},
        {"id": "y", "category": "general", "normalized": "strasse office k"},
        {"id": "a", "category": "general", "normalized": ""},
        {"id": "e", "category": "billing", "normalized": "prerefundpost"},
        {"id": "f", "category": "billing", "normalized": "refund\u200b"},
        {"id": "g", "category": "account", "normalized": "login"},
    ]
    assert te.expected_result(task) == expected
    assert te.exact_match(json.dumps(expected, ensure_ascii=True), expected)
    assert te.exact_match("\n " + json.dumps(expected, indent=2) + "\n", expected)
    assert te.normalize("\u01f0") == "j\u030c"


@pytest.mark.parametrize("bad", [
    "```json\n" + UNIT_JSON + "\n```", "通过：" + UNIT_JSON, UNIT_JSON + " 已完成",
    UNIT_JSON + UNIT_JSON, '{"results":' + UNIT_JSON + "}", "[]", "null", "true",
    UNIT_JSON.replace('"billing"', '"Billing"'),
    UNIT_JSON.replace('"refund now"', '"Refund now"'),
    UNIT_JSON.replace('"refund now"', '"refund  now"'),
    UNIT_JSON.replace('"u-9"', '"other"'),
    UNIT_JSON.replace('"id":"u-9"', '"id":9'),
    UNIT_JSON.replace('"id":"u-9"', '"id":true'),
    UNIT_JSON.replace('"normalized":"refund now"', '"normalized":null'),
    UNIT_JSON.replace('"normalized":"refund now"', '"normalized":NaN'),
    UNIT_JSON.replace('"normalized":"refund now"', '"normalized":Infinity'),
    UNIT_JSON.replace('"id":"u-9",', ''),
    UNIT_JSON.replace('"id":"u-9"', '"id":"u-9","extra":"ok"'),
    UNIT_JSON.replace('"id":"u-9"', '"id":"bad","id":"u-9"'),
    UNIT_JSON.replace('"category":"billing"', '"category":"billing","category":"billing"'),
    "[" + UNIT_JSON[1:-1] + "," + UNIT_JSON[1:-1] + "]",
    "[" * 2000 + "]" * 2000,
])
def test_strict_json_counterexamples(bad):
    assert not te.exact_match(bad, te.expected_result(tiny_task()))


def test_missing_extra_and_reordered_records(document):
    expected = te.expected_result(document["tasks"][0])
    for bad in (expected[:-1], expected + expected[:1], expected[::-1],
                sorted(expected, key=lambda row: row["id"])):
        assert not te.exact_match(json.dumps(bad), expected)


def test_dataset_is_instance_disjoint_and_goal_is_self_contained(document):
    assert len(document["train_tasks"]) == 1 and len(document["tasks"]) == 2
    train, evaluation = document["train_tasks"][0], document["tasks"]
    train_texts = {te.normalize(r["text"]) for r in train["records"]}
    train_ids = {r["id"] for r in train["records"]}
    for task in evaluation:
        assert 4 <= len(task["records"]) <= 6
        assert not train_texts & {te.normalize(r["text"]) for r in task["records"]}
        assert not train_ids & {r["id"] for r in task["records"]}
        assert {r["category"] for r in te.expected_result(task)} == {
            "billing", "account", "human", "general"}
        assert any(r["normalized"] == "" for r in te.expected_result(task))
    for task in [train, *evaluation]:
        goal = te.task_goal(task)
        assert goal.startswith(te.RULES)
        assert json.dumps(task["records"], ensure_ascii=False) in goal
        assert json.dumps(te.expected_result(task), ensure_ascii=False) not in goal
    assert document["split"] == "task-instance-disjoint"


@pytest.mark.parametrize("mutation", [
    lambda d: d.update(scope="official"),
    lambda d: d.update(official=True),
    lambda d: d.update(split="family-disjoint"),
    lambda d: d.update(tasks=d["tasks"][:1]),
    lambda d: d.update(train_tasks=[]),
    lambda d: d["train_tasks"][0].update(id=d["tasks"][0]["id"]),
    lambda d: d["tasks"][0].update(id="../escape"),
    lambda d: d["tasks"][0].update(expected=[]),
    lambda d: d["tasks"][0]["records"][0].update(category="billing"),
    lambda d: d["tasks"][0]["records"][0].update(id=d["train_tasks"][0]["records"][0]["id"]),
    lambda d: d["train_tasks"][0]["records"][0].update(text=d["tasks"][0]["records"][0]["text"]),
    lambda d: d["train_tasks"][0]["records"][0].update(text="refund please"),
    lambda d: d["tasks"][0]["records"][0].update(text=None),
    lambda d: d["tasks"][0]["records"][0].update(text="\ud800"),
    lambda d: d["tasks"][0].update(records=d["tasks"][0]["records"][:3]),
    lambda d: d["tasks"][0]["records"][2].update(text="没有分类碰撞"),
    lambda d: d["tasks"][0]["records"][3].update(text="不再为空"),
])
def test_bad_tasks_and_train_leakage_rejected(tmp_path, document, mutation):
    mutation(document)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError):
        te.load_tasks(path)


def test_duplicate_manifest_keys_rejected(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"scope":"development","scope":"development"}')
    with pytest.raises(ValueError):
        te.load_tasks(path)


def test_single_tools_restricted_at_schema_and_runtime(tmp_path):
    attempts = [call("delegate", agent="reviewer", goal="审查", files=[]),
                call("message", to=["reviewer"], text="审查"),
                call("python_run", path="a.py"), call("web_search", query="分流"),
                call("git_publish", paths=["result.md"], message="发布"),
                call("fs_delete", path="result.md"), call("ask_human", question="通过？")]
    row, llm = run_script(tmp_path, [*attempts, write(), finish()])
    assert row["completed"] and row["tool_call_count"] == 9
    assert row["tool_failure_count"] == 7 and row["tool_success_count"] == 2
    assert row["calls"] == 9 and row["tokens"] == 45
    assert row["delegation_count"] == row["message_count"] == row["memory_retrieval_count"] == 0
    for request in llm.requests:
        assert {t["function"]["name"] for t in request["tools"]} == {
            "fs_read", "fs_write", "fs_list", "finish"}
        assert "角色：coder" in request["messages"][0]["content"]
    results = [json.loads(m["content"]) for m in llm.requests[-1]["messages"] if m["role"] == "tool"]
    assert [r["error"] for r in results[:7]] == ["TOOL_NOT_ALLOWED"] * 7
    assert UNIT_JSON not in llm.requests[0]["messages"][1]["content"]


def test_multi_and_memory_have_identical_restricted_profiles(tmp_path):
    session = bare_session(tmp_path)
    te.configure_session(session, "multi")
    profiles = copy.deepcopy(session.profiles)
    te.configure_session(session, "memory")
    assert profiles == session.profiles
    for profile in profiles.values():
        assert set(profile.tools) == {"fs_read", "fs_write", "fs_list", "finish", "delegate", "message"}
    with pytest.raises(ValueError):
        te.configure_session(session, "unknown")


def test_multi_really_delegates_and_messages_without_replacing_final(tmp_path):
    row, llm = run_script(tmp_path, [
        call("delegate", agent="coder", goal=te.task_goal(tiny_task()), files=[]),
        call("message", to=["coordinator"], text="准备提交候选"),
        write(), finish(), write("[]"), finish(),
    ], mode="multi")
    assert not row["completed"] and not row["exact_match"]
    assert row["delegation_count"] == row["message_count"] == 1
    assert row["tool_call_count"] == row["tool_result_count"] == 6
    assert "角色：coordinator" in llm.requests[0]["messages"][0]["content"]
    assert "角色：coder" in llm.requests[1]["messages"][0]["content"]


@pytest.mark.parametrize("replies", [
    [write(), write("[]", "other.md"), finish("other.md", ["result.md"])],
    [write(), write("[]", "other.md"), finish("other.md")],
    [write(), finish("missing.md")],
    [write(), write("[]", "notes.md"), finish(files=["notes.md"])],
    [Reply("已经全部通过：" + UNIT_JSON)],
    [finish()],
])
def test_only_exact_final_submission_passes(tmp_path, replies):
    row, _ = run_script(tmp_path, replies)
    assert not row["completed"]
    assert te.aggregate([row])["completion_rate"] == 0


@pytest.mark.parametrize("path", ["../result.md", "/tmp/result.md", "a/result.md", "a\\result.md",  # robustness-purpose: R8 rejected-input markdown-absolute-path-rejected
                                   ".env", "secret.md", "result.py", "result.txt", "result.MD"])
def test_markdown_tools_reject_unsafe_paths(tmp_path, path, monkeypatch):
    session = bare_session(tmp_path)
    tools = te.MarkdownTools(session.workspaces["coder"])
    parent_dispatch = Mock(side_effect=AssertionError("unexpected parent dispatch"))
    with monkeypatch.context() as patch:
        patch.setattr("mas.platform_tools.WorkspaceTools.dispatch", parent_dispatch)
        for name in ("fs_write", "fs_read"):
            assert tools.dispatch(name, {"path": path, "content": UNIT_JSON}) == {
                "ok": False, "stdout": "", "stderr": "INVALID_PATH"}
        assert tools.dispatch("python_run", {"path": "result.md"}) == {
            "ok": False, "stdout": "", "stderr": "TOOL_NOT_ALLOWED"}
    parent_dispatch.assert_not_called()
    # fs_list delegates to WorkspaceTools, whose own validator rejects traversal.
    assert not tools.dispatch("fs_list", {"path": ".."})["ok"]


def test_verifier_reads_full_bytes_and_supports_original_name(tmp_path):
    session = bare_session(tmp_path)
    workspace = session.workspaces["coordinator"]
    session._final = {"agent": "coordinator", "artifact": "handoff_abc.md", "files": []}
    session._original_names["coordinator"]["handoff_abc.md"] = "result.md"
    target = workspace / "handoff_abc.md"
    target.write_text(" " * 50000 + UNIT_JSON)
    assert te.verify_final(session, te.expected_result(tiny_task()))
    target.write_text(UNIT_JSON + " " * 50000 + "extra")
    assert not te.verify_final(session, te.expected_result(tiny_task()))
    session._original_names["coordinator"]["handoff_abc.md"] = "other.md"
    target.write_text(UNIT_JSON)
    assert not te.verify_final(session, te.expected_result(tiny_task()))


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "directory", "invalid_utf8", "oversized"])
def test_verifier_rejects_unsafe_submission_files(tmp_path, kind):
    session = bare_session(tmp_path)
    session._final = {"agent": "coder", "artifact": "result.md", "files": []}
    target = session.workspaces["coder"] / "result.md"
    outside = tmp_path / "outside.md"
    outside.write_text(UNIT_JSON)
    if kind == "symlink":
        target.symlink_to(outside)
    elif kind == "hardlink":
        os.link(outside, target)
    elif kind == "directory":
        target.mkdir()
    elif kind == "invalid_utf8":
        target.write_bytes(b"\xff")
    else:
        target.write_text(" " * 65536 + UNIT_JSON)
    assert not te.verify_final(session, te.expected_result(tiny_task()))
    assert outside.read_text() == UNIT_JSON


@pytest.mark.parametrize("limits", [te.Limits(max_calls=0), te.Limits(max_calls=1),
                                    te.Limits(max_tokens=0), te.Limits(seconds=0)])
def test_budget_failures_stay_in_denominator(tmp_path, limits):
    row, _ = run_script(tmp_path, [write(), finish()], limits=limits)
    assert not row["completed"] and row["outcome"] == "budget_exhausted"
    assert row["calls"] <= limits.max_calls
    assert te.aggregate([row])["failed"] == 1


@pytest.mark.parametrize("kwargs", [{"max_calls": 15}, {"max_tokens": 70001}, {"seconds": 101},
                                    {"seconds": float("nan")}, {"max_calls": True},
                                    {"seconds": -1}, {"seconds": True}])
def test_cannot_raise_limits(kwargs):
    with pytest.raises(ValueError):
        te.Limits(**kwargs)


def test_failure_redaction_unknown_usage_and_aggregation(tmp_path):
    failed, _ = run_script(tmp_path, [])
    assert failed["tokens"] is None
    assert failed["budget_charged_tokens"] > 0
    good = {**failed, "completed": True, "tokens": 10, "known_tokens": 10}
    summary = te.aggregate([failed, good])
    assert summary["task_count"] == 2 and summary["completion_rate"] == 0.5
    assert summary["completed"] == summary["failed"] == summary["unknown_token_tasks"] == 1
    assert summary["tokens"] is None and summary["known_tokens"] == 10
    assert te.aggregate([])["completion_rate"] is None

    def broken():
        raise RuntimeError("secret-value raw-error")

    row = te.run_task(tiny_task(), "single", tmp_path / "broken", te.Limits(), broken, rep=1)
    assert row["outcome"] == "harness_failure" and not row["completed"]
    assert "secret-value" not in json.dumps(row) and "raw-error" not in json.dumps(row)
    assert "candidate" not in row and "trace" not in row and "error" not in row


def test_partial_known_tokens_survive_later_failure(tmp_path):
    row, _ = run_script(tmp_path, [write()])
    assert row["tokens"] is None and row["known_tokens"] == 5
    assert te.aggregate([row])["known_tokens"] == 5
    assert row["tool_call_count"] == 1 and row["calls"] == 2


def test_real_training_memory_copies_and_repetition_isolation(tmp_path, document, monkeypatch):
    # Fixed bad outputs exercise real failure memories, not synthetic success evidence.
    made = []
    sessions = []
    original = te.CollaborationSession

    def session_factory(*args, **kwargs):
        session = original(*args, **kwargs)
        sessions.append(session)
        return session

    def factory():
        client = FakeLLM([call("fs_read", path="missing.md"), write("[]"), finish()])
        made.append(client)
        return client

    monkeypatch.setattr(te, "CollaborationSession", session_factory)
    reps = te._run_repetitions(document, tmp_path.resolve(), te.Limits(), factory)
    assert len(made) == len(sessions) == 21
    previous_train_ids = set()
    for index, rep in enumerate(reps):
        assert rep["mode_order"] == list(te.MODES[index:] + te.MODES[:index])
        train = rep["training"][0]
        assert train["split"] == "train" and not train["completed"]
        assert train["memory_retrieved_count"] == 0
        train_ids = set(train["memory_saved_ids"])
        assert train_ids and not train_ids & previous_train_ids
        previous_train_ids.update(train_ids)
        root = tmp_path / f"rep-{index + 1}"
        seed = json.loads((root / "train-memory/coordinator.json").read_text())["records"]
        assert len(seed) == 1 and seed[0]["outcome"] == "failure"
        assert seed[0]["task_id"] in train_ids
        assert all(record["id"] not in seed[0]["goal"] for task in document["tasks"] for record in task["records"])
        memory_rows = [row for row in rep["tasks"] if row["mode"] == "memory"]
        for task_index, row in enumerate(memory_rows):
            assert set(row["memory_retrieved_ids"]) == train_ids
            assert row["memory_retrieved_count"] == row["memory_retrieval_count"] == 1
            copied = json.loads((root / f"eval-memory-{task_index}/coordinator.json").read_text())["records"]
            assert copied[:-1] == seed and len(copied) == 2
            assert copied[-1]["task_id"] in row["memory_saved_ids"]
            for other in memory_rows:
                assert not set(other["memory_saved_ids"]) & set(row["memory_retrieved_ids"])
        assert all(row["memory_retrieved_count"] == 0 for row in rep["tasks"] if row["mode"] != "memory")
        for row in rep["tasks"] + rep["training"]:
            assert row["budget"] == te.Limits().as_dict()
    for session in sessions:
        first_goal = session.frames[0].goal
        assert first_goal.startswith(te.RULES)
        if session.memories:
            assert all(store.root.is_relative_to(tmp_path) for store in session.memories.values())
    for client in made:
        assert client.requests
        assert not any('"category":' in msg.get("content", "")
                       for msg in client.requests[0]["messages"])


def test_success_memory_is_written_by_session_not_harness(tmp_path):
    root = tmp_path.resolve()
    row = te.run_task(tiny_task(), "memory", root / "train", te.Limits(),
                      lambda: FakeLLM([write(), finish()]), rep=1, split="train", memory_root=root / "seed")
    assert row["completed"] and len(row["memory_saved_ids"]) == 1
    records = MemoryStore(root / "seed", "coordinator").retrieve(te.task_goal(tiny_task()))
    assert records[0]["outcome"] == "success" and records[0]["verified"] is True
    assert records[0]["task_id"] == row["memory_saved_ids"][0]
    assert UNIT_JSON not in records[0]["lesson"]


def test_memory_eval_requires_explicit_seed_and_nonmemory_cannot_read_memory(tmp_path):
    with pytest.raises(ValueError, match="ISOLATION"):
        te.run_task(tiny_task(), "memory", tmp_path / "session", te.Limits(),
                    lambda: FakeLLM([]), rep=1, memory_root=tmp_path / "memory")
    with pytest.raises(ValueError, match="ISOLATION"):
        te.run_task(tiny_task(), "single", tmp_path / "session", te.Limits(),
                    lambda: FakeLLM([]), rep=1, memory_root=tmp_path / "memory")


def test_default_validate_only_never_reads_env_or_runs_session(tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("离线验证不能创建会话、读取凭据或写入记忆")

    monkeypatch.setattr(te, "CollaborationSession", forbidden)
    monkeypatch.setattr(te.Config, "from_env", forbidden)
    monkeypatch.setattr(MemoryStore, "record", forbidden)
    output = tmp_path.resolve() / "out"
    assert te.main(["--output", str(output)]) == 0
    report = json.loads((output / "results.json").read_text())
    assert report["backend"] == "validate-only" and report["capability_evidence"] is False
    assert report["repetitions"] == [] and report["aggregates"] == {}
    assert report["training_aggregate"]["task_count"] == 0
    assert sorted(p.name for p in output.iterdir()) == ["report.md", "results.json"]
    assert report["family_disjoint"] is False
    assert len(report["tasks_sha256"]) == len(report["rules_sha256"]) == 64
    assert json.loads(capsys.readouterr().out)["repetitions"] == 0
    assert "没有模型运行" in (output / "report.md").read_text()


@pytest.mark.parametrize("extra", [
    ["--backend", "live"], ["--backend", "live", "--allow-live"],
    ["--backend", "live", "--env-file", "/missing"], ["--allow-live"],
    ["--env-file", "/missing"], ["--backend", "fake"],
    ["--backend", "live", "--allow-live", "--env-file", "relative.env"],
])
def test_live_gates_fail_before_credentials_or_network(tmp_path, monkeypatch, extra):
    def forbidden(*args, **kwargs):
        pytest.fail("参数校验前不能读取凭据")

    monkeypatch.setattr(te.Config, "from_env", forbidden)
    with pytest.raises(SystemExit) as error:
        te.main(["--output", str(tmp_path / "out"), *extra])
    assert error.value.code == 2 and not (tmp_path / "out").exists()


def test_live_cli_passes_only_explicit_environment(tmp_path, monkeypatch, capsys):
    env = tmp_path / "explicit.env"
    env.write_text("占位文件，无凭据")
    sentinel = object()
    seen = []

    def config(path, environ):
        assert path == env and environ == {}
        return sentinel

    def evaluation(tasks, output, limits, *, live_config, model_allowlist=()):
        seen.append(live_config)
        assert limits == te.Limits()
        assert model_allowlist == ("offline-model",)
        return {"backend": "live", "repetitions": []}

    monkeypatch.setattr(te.Config, "from_env", config)
    monkeypatch.setattr(te, "run_evaluation", evaluation)
    assert te.main(["--output", str(tmp_path / "out"), "--backend", "live", "--allow-live",
                    "--env-file", str(env), "--model-allowlist", "offline-model"]) == 0
    assert seen == [sentinel]
    capsys.readouterr()


def test_live_orchestration_redaction_retention_and_separate_costs(tmp_path, monkeypatch, no_cleanup):
    original = te._run_repetitions
    output = tmp_path.resolve() / "out"
    persisted = []
    fsync = os.fsync

    def synced(fd):
        fsync(fd)
        if os.fstat(fd).st_ino != (output / "checkpoint.jsonl").stat().st_ino:
            return
        rows = [json.loads(line) for line in (output / "checkpoint.jsonl").read_text().splitlines()]
        assert len(rows) == len(persisted) + 1
        assert not (output / "results.json").exists()
        assert not (output / "report.md").exists()
        persisted.append(rows[-1])

    def retained_repetitions(document, scratch, limits, factory, callback=None):
        assert scratch == output / "sessions" and scratch.is_dir()
        assert stat.S_IMODE(scratch.stat().st_mode) == 0o700
        return original(document, scratch, limits,
                        lambda: FakeLLM([call("fs_read", path="missing.md"), write("[]"), finish()]),
                        callback=callback)

    monkeypatch.setattr(te.os, "fsync", synced)
    monkeypatch.setattr(te, "_run_repetitions", retained_repetitions)
    report = te.run_evaluation(te.DEFAULT_TASKS, output, live_config=object())
    assert len(report["repetitions"]) == 3
    assert report["training_aggregate"]["task_count"] == 3
    assert report["training_aggregate"]["calls"] == 9
    for mode in te.MODES:
        summary = report["aggregates"][mode]
        assert summary["task_count"] == summary["failed"] == 6
        assert summary["completed"] == 0 and summary["calls"] == 18
    assert report["aggregates"]["memory"]["memory_retrieved_count"] == 6
    assert sorted(p.name for p in output.iterdir()) == [
        "checkpoint.jsonl", "report.md", "results.json", "sessions"]
    assert len(persisted) == 21
    assert [row["split"] for row in persisted] == ["train", *(["eval"] * 6)] * 3
    expected = [row for rep in report["repetitions"] for row in rep["training"] + rep["tasks"]]
    for saved, row in zip(persisted, expected, strict=True):
        assert saved == {**row, **{key: report[key] for key in (
            "protocol_sha256", "source_sha256", "sources_sha256")}}
    for rep in range(1, 4):
        root = output / "sessions" / f"rep-{rep}"
        assert (root / "train-memory/coordinator.json").is_file()
        assert (root / "train").is_dir()
    text = (output / "report.md").read_text()
    assert "memory / train" in text and "不是阻塞 I/O 的硬终止" in text
    stored = json.loads((output / "results.json").read_text())
    assert stored == report
    for rep in report["repetitions"]:
        for row in rep["tasks"] + rep["training"]:
            assert not {"trace", "transcript", "candidate", "error", "api_key", "model"} & row.keys()


def test_second_task_exception_keeps_first_checkpoint_and_scratch(tmp_path, monkeypatch, no_cleanup):
    output = tmp_path.resolve() / "out"
    original = te.run_task
    calls = []
    first = []

    def interrupted(task, mode, root, limits, factory, **kwargs):
        calls.append((task["id"], kwargs.get("split", "eval")))
        if len(calls) == 2:
            lines = (output / "checkpoint.jsonl").read_text().splitlines()
            assert len(lines) == 1
            first.append(json.loads(lines[0]))
            raise RuntimeError("secret-value raw-error")
        row = original(task, mode, root, limits,
                       lambda: FakeLLM([call("fs_read", path="missing.md"),
                                        write("raw-private-candidate"), finish()]), **kwargs)
        return row

    monkeypatch.setattr(te, "run_task", interrupted)
    with pytest.raises(RuntimeError, match="raw-error"):
        te.run_evaluation(te.DEFAULT_TASKS, output, live_config=object())
    assert len(calls) == 2 and first[0]["split"] == "train"
    assert [json.loads(line) for line in (output / "checkpoint.jsonl").read_text().splitlines()] == first
    assert not (output / "results.json").exists() and not (output / "report.md").exists()
    scratch = output / "sessions"
    assert stat.S_IMODE(scratch.stat().st_mode) == 0o700
    assert (scratch / "rep-1/train-memory/coordinator.json").is_file()
    assert any(path.read_text() == "raw-private-candidate" for path in scratch.rglob("result.md"))
    public = (output / "checkpoint.jsonl").read_text()
    assert all(value not in public for value in ("secret-value", "raw-error", "raw-private-candidate"))


def test_protocol_hashes_only_explicit_sources_and_changes(tmp_path, document, monkeypatch):
    original = Path.read_bytes
    reads = []
    changed = False
    root = Path(te.__file__).resolve().parents[1]

    def source_bytes(path):
        name = path.relative_to(root).as_posix()
        assert name in te.SOURCE_FILES and path.suffix == ".py"
        reads.append(name)
        return original(path) + (b"\n# changed" if changed and name == "mas/roles.py" else b"")

    monkeypatch.setattr(Path, "read_bytes", source_bytes)
    report = te.run_evaluation(te.DEFAULT_TASKS, tmp_path.resolve() / "out")
    assert reads == list(te.SOURCE_FILES)
    assert set(report["source_sha256"]) == set(te.SOURCE_FILES)
    for name, digest in report["source_sha256"].items():
        assert digest == hashlib.sha256(original(root / name)).hexdigest()
    assert report["sources_sha256"] == te._json_sha256(report["source_sha256"])
    assert report["protocol_sha256"] == te._json_sha256(report["protocol"])
    _, same = te._provenance(document, te.Limits(), None, ())
    assert same["protocol_sha256"] == report["protocol_sha256"]
    _, lower = te._provenance(document, te.Limits(max_calls=1), None, ())
    assert lower["protocol_sha256"] != report["protocol_sha256"]
    reordered = copy.deepcopy(document)
    reordered["tasks"].reverse()
    _, reordered_hash = te._provenance(reordered, te.Limits(), None, ())
    assert reordered_hash["protocol_sha256"] != report["protocol_sha256"]
    changed = True
    _, updated = te._provenance(document, te.Limits(), None, ())
    assert updated["sources_sha256"] != report["sources_sha256"]
    assert updated["protocol_sha256"] != report["protocol_sha256"]


@pytest.mark.parametrize("model,allowlist,exposed", [
    ("offline-model", (), False), ("offline-model", ("other-model",), False),
    ("offline-model", ("offline-model",), True),
    ("secret\nvalue", ("secret\nvalue",), False),
])
def test_model_metadata_is_explicitly_allowlisted(tmp_path, monkeypatch, model, allowlist, exposed):
    row = te.run_task(tiny_task(), "single", tmp_path / "fixture", te.Limits(),
                      lambda: FakeLLM([]), rep=1)

    def repetitions(document, scratch, limits, factory, callback=None):
        callback(row)
        return [{"rep": 1, "training": [], "tasks": [row]}]

    monkeypatch.setattr(te, "_run_repetitions", repetitions)
    config = SimpleNamespace(model=model, api_key="secret-api-key", base_url="secret-endpoint")
    output = tmp_path.resolve() / "out"
    report = te.run_evaluation(te.DEFAULT_TASKS, output, live_config=config, model_allowlist=allowlist)
    checkpoint = json.loads((output / "checkpoint.jsonl").read_text())
    for data in (report, checkpoint):
        assert ("model" in data) is exposed
        if exposed:
            assert data["model"] == model
        assert "secret-api-key" not in json.dumps(data)
        assert "secret-endpoint" not in json.dumps(data)
    assert "本地保留 raw 候选、消息" in (output / "report.md").read_text()
    assert "仅 report.md、results.json、checkpoint.jsonl 可公开" in (output / "report.md").read_text()


@pytest.mark.parametrize("kind", ["existing", "symlink", "symlink_parent", "traversal"])
def test_output_exclusive_and_safe(tmp_path, kind):
    root = tmp_path.resolve()
    existing = root / "existing"
    existing.mkdir()
    sentinel = existing / "keep.txt"
    sentinel.write_text("保留")
    output = existing
    if kind == "symlink":
        output = root / "link"
        output.symlink_to(existing, target_is_directory=True)
    elif kind == "symlink_parent":
        link = root / "link"
        link.symlink_to(existing, target_is_directory=True)
        output = link / "new"
    elif kind == "traversal":
        output = existing / ".." / "new"
    with pytest.raises((OSError, ValueError)):
        te.run_evaluation(te.DEFAULT_TASKS, output)
    assert sentinel.read_text() == "保留"
    assert not (existing / "new").exists()


def test_cli_errors_do_not_print_raw_exception(tmp_path, monkeypatch, capsys):
    def broken(*args, **kwargs):
        raise RuntimeError("secret-value raw-error")

    monkeypatch.setattr(te, "run_evaluation", broken)
    with pytest.raises(SystemExit) as error:
        te.main(["--output", str(tmp_path / "out")])
    captured = capsys.readouterr()
    assert error.value.code == 2
    assert "secret-value" not in captured.err and "raw-error" not in captured.err
    assert captured.out == ""
