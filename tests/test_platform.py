import json
from uuid import uuid4

import pytest

from mas.chat import main
from mas.llm import Budget, FakeLLM, Reply, ToolCall
from mas.memory.store import MemoryStore
from mas.platform import CollaborationSession
from mas.platform_tools import WorkspaceTools


def call(name, **args):
    return Reply(None, (ToolCall(uuid4().hex, name, json.dumps(args)),), 2, 3)


def write(path="result.md", content="已完成"):
    return call("fs_write", path=path, content=content)


def finish(path="result.md"):
    return call("finish", summary="候选", artifact=path)


def session(tmp_path, script, **kwargs):
    root = tmp_path.resolve() / ("run_" + uuid4().hex)
    budget = kwargs.pop("budget", Budget(60, 2000000, 120))
    return CollaborationSession(root, FakeLLM(script), budget, **kwargs)


def responses(s, agent="coordinator"):
    return [json.loads(m["content"]) for m in s.transcripts[agent] if m["role"] == "tool"]


def verified():
    return [{"passed": True}]


def test_roles_and_runtime_permissions(tmp_path):
    s = session(tmp_path, [call("python_run", path="x.py"),
        call("delegate", agent="researcher", goal="研究", files=[]),
        call("web_search", query="python"), write(), finish(), write(), finish()],
        tool_factory=lambda agent, root: WorkspaceTools(root, search=lambda q: "资料"))
    result = s.run("协作", verifier=verified)
    assert result["passed"] is True
    assert responses(s)[0]["error"] == "TOOL_NOT_ALLOWED"
    requests = s.llm.requests
    coordinator_tools = {x["function"]["name"] for x in requests[0]["tools"]}
    researcher_tools = {x["function"]["name"] for x in requests[2]["tools"]}
    assert "web_search" not in coordinator_tools and "web_search" in researcher_tools
    assert requests[0]["messages"][0] != requests[2]["messages"][0]
    assert result["tokens"] == 35


def test_recursive_delegation_real_handoff(tmp_path):
    s = session(tmp_path, [write("input.txt", "仅显式交接"),
        call("delegate", agent="researcher", goal="研究", files=["input.txt"]),
        call("delegate", agent="coder", goal="实现", files=[]),
        write("code.md", "实现证据"), finish("code.md"),
        call("ask_human", question="确认交接路径"),
    ], human=lambda q: None)
    result = s.run("递归", verifier=verified)
    assert result["status"] == "waiting_human"
    parent = s.stack[-1]
    assert parent.agent == "researcher"
    inherited = [p for p in parent.written if s._read("researcher", p) == "仅显式交接"]
    returned = [p for p in parent.written if s._read("researcher", p) == "实现证据"]
    assert len(inherited) == len(returned) == 1
    s.llm._scripted.extend([finish(returned[0]), call("ask_human", question="返回顶层")])
    assert s.resume("继续")["status"] == "waiting_human"
    final_path = next(iter(s.stack[-1].written - {"input.txt"}))
    assert s._read("coordinator", final_path) == "实现证据"
    s.llm._scripted.append(finish(final_path))
    result = s.resume("继续")
    assert result["passed"] and len(result["subtasks"]) == 2
    assert len([t for t in result["trace"] if t["event"] == "return"]) == 2
    assert not (s.workspaces["coordinator"] / "code.md").exists()


def test_private_messages_and_explicit_group(tmp_path):
    s = session(tmp_path, [
        call("message", to=["researcher"], text="私聊唯一内容"),
        call("message", to=["researcher", "coder"], text="显式群聊内容"),
        call("delegate", agent="researcher", goal="研究", files=[]), write(), finish(),
        call("delegate", agent="coder", goal="编码", files=[]), write(), finish(),
        write(), finish()], max_turns=10)
    assert s.run("消息")["status"] == "completed"
    researcher = "\n".join(m.get("content") or "" for m in s.transcripts["researcher"])
    coder = "\n".join(m.get("content") or "" for m in s.transcripts["coder"])
    private = json.dumps("私聊唯一内容")[1:-1]
    group = json.dumps("显式群聊内容")[1:-1]
    assert private in researcher and private not in coder
    assert group in researcher and group in coder
    assert s.transcripts["reviewer"] == []
    assert {e.sender for e in s.bus.view("coordinator")} == {"human", "coordinator"}
    audit = [json.loads(line) for line in (s.root / "audit.jsonl").read_text().splitlines()]
    assert any(e.get("recipients") == ["researcher"] for e in audit)
    assert "私聊唯一内容" not in json.dumps(audit, ensure_ascii=False)
    assert responses(s)[0]["queued"] == ["researcher"]
    assert "delivered" not in responses(s)[0]


def test_child_pause_resume_and_replay(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="编码", files=[]),
        call("ask_human", question="要求？"), write(), finish(), write(), finish()])
    first = s.run("暂停", verifier=verified)
    assert first["status"] == "waiting_human" and s.budget.calls == 2
    frame = s.pending["frame"]
    transcript = frame.transcript
    budget = s.budget
    assert not any(m["role"] == "tool" for m in s.transcripts["coordinator"])
    result = s.resume("已确认")
    assert result["passed"] and s.budget is budget and frame.transcript is transcript
    assert responses(s, "coder")[0]["answer"] == "已确认"
    with pytest.raises(ValueError, match="NO_PENDING"):
        s.resume("重放")
    with pytest.raises(ValueError, match="ALREADY_STARTED"):
        s.run("重复")


@pytest.mark.parametrize("answer,exists", [("yes", False), ("no", True)])
def test_delete_requires_human_and_resume(tmp_path, answer, exists):
    s = session(tmp_path, [write("delete.txt"), call("fs_delete", path="delete.txt"),
                          write(), finish()])
    assert s.run("删除")["status"] == "waiting_human"
    assert (s.workspaces["coordinator"] / "delete.txt").exists()
    assert s.budget.calls == 2
    assert s.resume(answer)["status"] == "completed"
    assert (s.workspaces["coordinator"] / "delete.txt").exists() is exists


def test_multiple_calls_rejected_with_all_ids(tmp_path):
    first = call("ask_human", question="不应暂停").tool_calls[0]
    second = write("unwanted.txt").tool_calls[0]
    s = session(tmp_path, [Reply(None, (first, second)), write(), finish()])
    assert s.run("多调用")["status"] == "completed"
    tools = [m for m in s.transcripts["coordinator"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tools[:2]] == [first.id, second.id]
    assert not (s.workspaces["coordinator"] / "unwanted.txt").exists()


def test_shared_budget_stops_recursive_calls(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="编码", files=[]),
                          write(), finish()], budget=Budget(2, 100000, 120))
    result = s.run("预算")
    assert result["status"] == "failed" and result["calls"] == 2
    assert result["error"] == "BUDGET_EXCEEDED" and not result["passed"]


@pytest.mark.parametrize("checks", [[], [{"passed": 1}], [{"passed": "true"}], {}, [True]])
def test_strict_verifier(tmp_path, checks):
    s = session(tmp_path, [write(), finish()])
    result = s.run("严格检查", verifier=lambda: checks)
    assert result["status"] == "failed" and result["passed"] is False
    assert result["error"] == "INVALID_VERIFIER_CHECKS"
    assert not s.memories["coordinator"].retrieve("严格检查")


def test_unverified_and_rejected_are_not_success_memories(tmp_path):
    s = session(tmp_path, [write(), finish()])
    result = s.run("候选")
    assert result["status"] == "completed" and not result["passed"]
    assert result["verification"] == "unverified"
    assert s.memories["coordinator"].retrieve("候选") == []
    s2 = session(tmp_path, [write(), finish()])
    assert s2.run("拒绝", verifier=lambda: [{"passed": False}])["status"] == "failed"
    assert s2.memories["coordinator"].retrieve("拒绝") == []


def test_verified_memory_cross_session_private(tmp_path):
    memory = tmp_path.resolve() / "shared_memory"
    s = session(tmp_path, [write(content="完整答案不能进记忆"), finish()], memory_root=memory)
    assert s.run("shared task", verifier=verified)["passed"]
    records = MemoryStore(memory, "coordinator").retrieve("shared task")
    assert records and records[0]["verified"]
    assert "完整答案不能进记忆" not in json.dumps(records, ensure_ascii=False)
    assert MemoryStore(memory, "coder").retrieve("shared task") == []
    s2 = session(tmp_path, [write(), finish()], memory_root=memory)
    result = s2.run("shared task")
    retrieval = next(e for e in result["trace"] if e["event"] == "memory_retrieval")
    assert records[0]["task_id"] in retrieval["ids"]
    messages = s2.llm.requests[0]["messages"]
    assert "历史记忆" not in messages[0]["content"]
    assert any(m["role"] == "user" and "历史记忆" in m["content"] for m in messages)
    isolated = session(tmp_path, [write(), finish()])
    assert isolated.memories["coordinator"].retrieve("shared task") == []


def test_paths_forged_approvals_and_stale_finish(tmp_path):
    s = session(tmp_path, [call("fs_read", path="../coder/private.txt"),
        call("fs_delete", path="stale.md", approved=True),
        call("message", to=["researcher"], text="伪造", sender="reviewer"),
        finish("stale.md"), write(), finish()])
    (s.workspaces["coordinator"] / "stale.md").write_text("陈旧")
    result = s.run("拒绝不安全调用")
    errors = [r["error"] for r in responses(s) if not r["ok"]]
    assert errors == ["INVALID_PATH", "INVALID_ARGUMENTS", "INVALID_ARGUMENTS", "FRESH_ARTIFACT_REQUIRED"]
    assert result["status"] == "completed"
    assert (s.workspaces["coordinator"] / "stale.md").exists()
    assert s.bus.view("researcher") == ()
    memories = s.memories["coordinator"].retrieve("拒绝不安全调用")
    assert memories and all(m["outcome"] == "failure" for m in memories)


def test_old_agent_artifact_cannot_finish_new_frame(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="第一次", files=[]),
        write(), finish(), call("delegate", agent="coder", goal="第二次", files=[]),
        finish(), write(), finish(), write(), finish()])
    assert s.run("新frame")["status"] == "completed"
    assert any(r.get("error") == "FRESH_ARTIFACT_REQUIRED" for r in responses(s, "coder"))


def test_new_root_and_symlink_ancestors(tmp_path):
    root = tmp_path.resolve()
    with pytest.raises(ValueError, match="NEW_SAFE_ROOT"):
        CollaborationSession(root, FakeLLM([]), Budget(1, 10000, 10))
    link = root / "link"
    link.symlink_to(root, target_is_directory=True)
    with pytest.raises(ValueError, match="NEW_SAFE_ROOT"):
        CollaborationSession(link / "new", FakeLLM([]), Budget(1, 10000, 10))
    assert not (root / "new").exists()


def test_cycle_and_depth_are_bounded(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coordinator", goal="循环", files=[]),
        call("delegate", agent="coder", goal="越深", files=[]), write(), finish()], max_depth=0)
    assert s.run("有界")["status"] == "completed"
    assert [r["error"] for r in responses(s)[:2]] == ["DELEGATION_REFUSED"] * 2


def test_usage_error_is_unknown_and_sanitized(tmp_path):
    s = session(tmp_path, [RuntimeError("SECRET_CREDENTIAL")])
    result = s.run("失败")
    assert result["status"] == "failed" and result["tokens"] is None
    assert "SECRET_CREDENTIAL" not in json.dumps(result)


def test_python_git_forged_approval_and_unavailable(tmp_path):
    s = session(tmp_path, [write("check.py", "print(1)"),
        call("python_run", path="check.py", approved=True),
        call("python_run", path="check.py"),
        call("git_publish", paths=["check.py"], message="发布", approved=True),
        call("git_publish", paths=["check.py"], message="发布"), write(), finish()])
    result = s.run("后端权限", agent="coder")
    assert result["status"] == "completed"
    assert [r["error"] for r in responses(s, "coder") if not r["ok"]] == [
        "INVALID_ARGUMENTS", "PYTHON_UNAVAILABLE", "INVALID_ARGUMENTS", "PUBLISH_UNAVAILABLE"]
    assert len([e for e in result["trace"] if e["event"] == "approval"]) == 2


def test_no_pending_token_budget_empty_and_unsafe_artifact(tmp_path):
    s = session(tmp_path, [write()])
    with pytest.raises(ValueError, match="NO_PENDING"):
        s.resume("yes")
    tiny = session(tmp_path, [write()], budget=Budget(5, 1, 120))
    result = tiny.run("token预算")
    assert result["error"] == "BUDGET_EXCEEDED" and result["calls"] == 0
    assert result["tokens"] == 0
    invalid = session(tmp_path, [write(content="  "), finish(),
        write("code.py", "print(1)"), finish("code.py"), write(), finish()])
    assert invalid.run("产物校验")["status"] == "completed"
    assert [r["error"] for r in responses(invalid) if not r["ok"]] == [
        "EMPTY_ARTIFACT", "FRESH_ARTIFACT_REQUIRED"]


def test_refresh_inbox_when_parent_reactivated(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="协商", files=[]),
        call("message", to=["coordinator"], text="答复协调者"), write(), finish(), write(), finish()])
    assert s.run("协商")["status"] == "completed"
    request = s.llm.requests[4]
    inbox = [m for m in request["messages"] if m["role"] == "user"]
    assert any(json.dumps("答复协调者")[1:-1] in m["content"] for m in inbox)


def test_cli_help_and_offline_safe_summary(tmp_path, capsys, monkeypatch):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert "--allow-live" in capsys.readouterr().out
    monkeypatch.setattr("mas.chat.Config.from_env", lambda **kw: pytest.fail("不能自动读环境"))
    assert main(["--root", str(tmp_path.resolve() / "cli"), "--goal", "保密目标",
                 "--expect-text", "smoke"]) == 0
    output = capsys.readouterr().out
    result = json.loads(output)
    assert result["passed"] and result["git"] == "unavailable"
    assert "开发 smoke" in result["acceptance"]
    assert "保密目标" not in output and "transcript" not in output


def test_code_and_report_roundtrip_preserves_bytes_and_import_names(tmp_path):
    code = 'def answer():\r\n    return "中文"\r\n' + "# padding\r\n" * 900
    report = "报告\r\n" + "核验内容" * 5000
    s = session(tmp_path, [call("delegate", agent="coder", goal="实现并报告", files=[]),
        write("solution.py", code), write("report.md", report),
        call("finish", summary="候选", artifact="report.md", files=["solution.py"]),
        call("ask_human", question="检查父角色交接")])
    assert s.run("多文件", verifier=verified)["status"] == "waiting_human"
    returned = responses(s)[0]
    mapping = {item["original_name"]: item["path"] for item in returned["mapping"]}
    assert returned["files"] == [mapping["solution.py"]]
    assert returned["artifact"] == mapping["report.md"]
    assert all(name != path for name, path in mapping.items())
    for name, text in (("solution.py", code), ("report.md", report)):
        assert (s.workspaces["coordinator"] / mapping[name]).read_bytes() == text.encode()
    s.llm._scripted.extend([
        call("delegate", agent="reviewer", goal="独立审查", files=list(mapping.values())),
        call("ask_human", question="检查恢复后的模块名"),
        write("review.md", "审查候选"), finish("review.md"), write(), finish()])
    assert s.resume("继续")["status"] == "waiting_human"
    for name, text in (("solution.py", code), ("report.md", report)):
        assert (s.workspaces["reviewer"] / name).read_bytes() == text.encode()
    assert {"solution.py", "report.md"} <= s.stack[-1].written
    # Verify imports under their original names using a private module search path; do not run model code or external execution backends.
    from importlib.machinery import PathFinder
    assert PathFinder.find_spec("solution", [str(s.workspaces["reviewer"])]) is not None
    result = s.resume("继续")
    assert result["passed"] and result["subtask_candidate_count"] == 2
    assert result["subtask_completion_rate"] is None
    assert not s.memories["coder"].retrieve("实现并报告")
    assert not s.memories["reviewer"].retrieve("独立审查")


@pytest.mark.parametrize("same", [True, False])
def test_delegate_same_name_never_overwrites_different_bytes(tmp_path, same):
    script = [write("input.py", "x = 1\r\n"),
        call("delegate", agent="reviewer", goal="检查", files=["input.py"])]
    script += [write(), finish(), write(), finish()] if same else [write(), finish()]
    s = session(tmp_path, script)
    target = s.workspaces["reviewer"] / "input.py"
    original = b"x = 1\r\n" if same else b"x = 2\n"
    target.write_bytes(original)
    assert s.run("同名交接")["status"] == "completed"
    assert target.read_bytes() == original
    if not same:
        assert responses(s)[1]["error"] == "HANDOFF_CONFLICT"
        assert s.transcripts["reviewer"] == []


def test_delegate_preflights_all_files_before_writing(tmp_path):
    s = session(tmp_path, [write("a.py", "a = 1"), write("b.py", "b = 1"),
        call("delegate", agent="reviewer", goal="检查", files=["a.py", "b.py"]), write(), finish()])
    (s.workspaces["reviewer"] / "b.py").write_bytes(b"b = 2")
    assert s.run("冲突预检")["status"] == "completed"
    assert responses(s)[2]["error"] == "HANDOFF_CONFLICT"
    assert not (s.workspaces["reviewer"] / "a.py").exists()


@pytest.mark.parametrize("files", [["stale.py"], ["result.md"] * 2,
                                   [f"file{i}.py" for i in range(17)], [1]])
def test_finish_extra_files_are_fresh_bounded_and_typed(tmp_path, files):
    s = session(tmp_path, [write(), call("finish", summary="候选", artifact="result.md", files=files), finish()])
    (s.workspaces["coordinator"] / "stale.py").write_bytes(b"print(1)")
    assert s.run("附加文件边界")["status"] == "completed"
    assert responses(s)[1]["error"] in ("FRESH_ARTIFACT_REQUIRED", "INVALID_ARGUMENTS")
    assert s._final["files"] == []


def test_handoff_rejects_oversized_and_linked_inputs(tmp_path):
    s = session(tmp_path, [call("delegate", agent="reviewer", goal="过大", files=["big.py"]),
        call("delegate", agent="reviewer", goal="链接", files=["link.py"]), write(), finish()])
    (s.workspaces["coordinator"] / "big.py").write_bytes(b"x" * 65537)
    (s.workspaces["coordinator"] / "link.py").symlink_to(s.workspaces["coordinator"] / "big.py")
    assert s.run("交接安全边界")["status"] == "completed"
    assert [r["error"] for r in responses(s)[:2]] == ["HANDOFF_FAILED"] * 2
    assert list(s.workspaces["reviewer"].iterdir()) == []


def test_python_failure_keeps_only_bounded_execution_diagnostics(tmp_path):
    output = "Traceback: ValueError\n" + "x" * 9000
    def factory(agent, root):
        return WorkspaceTools(root, python_executor=lambda *_: {
            "ok": False, "stderr": "EXECUTION_FAILED", "stdout": output,
            "returncode": 1, "stop_reason": "exited", "secret": "HOST_SECRET"})
    s = session(tmp_path, [write("check.py", "raise ValueError()"),
        call("python_run", path="check.py"), write(), finish()], tool_factory=factory)
    assert s.run("Python失败", agent="coder")["status"] == "completed"
    result = responses(s, "coder")[1]
    assert result == {"ok": False, "error": "PYTHON_FAILED", "stdout": output[:8000],
                      "returncode": 1, "stop_reason": "exited"}
    records = s.memories["coder"].retrieve("Python失败")
    assert "traceback" in json.dumps(records, ensure_ascii=False)
    assert "HOST_SECRET" not in json.dumps(s.transcripts)


@pytest.mark.parametrize("mode", ["exception", "unknown", "malformed", "other_tool"])
def test_host_errors_and_non_python_diagnostics_never_leak(tmp_path, mode):
    class Backend:
        def dispatch(self, name, args):
            if name == "fs_write":
                return s.files["coder"].dispatch(name, args)
            if mode == "exception":
                raise RuntimeError("HOST_SECRET")
            return {"ok": False, "stderr": "HOST_SECRET raw" if mode == "unknown" else "EXECUTION_FAILED",
                    "stdout": "HOST_SECRET", "returncode": True if mode == "malformed" else 1,
                    "stop_reason": "exited"}
    tool = call("fs_read", path="check.py") if mode == "other_tool" else call("python_run", path="check.py")
    s = session(tmp_path, [tool, write(), finish()], tool_factory=lambda *_: Backend())
    result = s.run("错误脱敏", agent="coder")
    assert result["status"] == "completed"
    assert "HOST_SECRET" not in json.dumps(s.transcripts)
    assert "stdout" not in responses(s, "coder")[0]


@pytest.mark.parametrize("stage", ["model", "tool", "human", "resume", "finish", "verifier", "verifier_error"])
def test_deadline_rejects_late_success_at_every_boundary(tmp_path, stage):
    now = [0.0]
    budget = Budget(60, 2000000, 10, clock=lambda: now[0])
    s = session(tmp_path, [], budget=budget)
    def expire():
        now[0] = 10.0
    def verifier():
        if stage.startswith("verifier"):
            expire()
        if stage == "verifier_error":
            raise RuntimeError("HOST_SECRET")
        return verified()
    s.llm._scripted.extend([write(), finish()])
    if stage == "model":
        complete = s.llm.complete
        def late_model(*args, **kwargs):
            reply = complete(*args, **kwargs)
            expire()
            return reply
        s.llm.complete = late_model
    elif stage == "tool":
        dispatch = s.tools["coordinator"].dispatch
        def late_tool(*args):
            result = dispatch(*args)
            expire()
            return result
        s.tools["coordinator"].dispatch = late_tool
    elif stage in ("human", "resume"):
        s.llm._scripted.clear()
        s.llm._scripted.extend([write("delete.txt"), call("fs_delete", path="delete.txt"), finish("delete.txt")])
        if stage == "human":
            def approve(_):
                expire()
                return "yes"
            s.human = approve
    elif stage == "finish":
        read = s._read
        def late_read(*args):
            content = read(*args)
            expire()
            return content
        s._read = late_read
    result = s.run("超时边界", verifier=verifier)
    if stage == "resume":
        assert result["status"] == "waiting_human"
        expire()
        result = s.resume("yes")
    assert result["status"] == "failed" and not result["passed"]
    assert result["error"] == "BUDGET_EXCEEDED"
    assert result["verification"] != "verified" and result["pending"] is None
    assert not any(r["outcome"] == "success" for r in s.memories["coordinator"].retrieve("超时边界"))
    if stage == "model":
        assert not (s.workspaces["coordinator"] / "result.md").exists()
    if stage in ("human", "resume"):
        assert (s.workspaces["coordinator"] / "delete.txt").exists()


def test_schema_and_generation_budget_explain_actual_semantics(tmp_path):
    s = session(tmp_path, [write(), finish()])
    assert s.run("schema", agent="coder")["status"] == "completed"
    request = s.llm.requests[0]
    assert request["max_output_tokens"] == 2048
    schemas = {x["function"]["name"]: x["function"] for x in request["tools"]}
    assert schemas["delegate"]["parameters"]["properties"]["agent"]["enum"] == [
        "coordinator", "researcher", "coder", "reviewer"]
    params = schemas["finish"]["parameters"]
    assert params["required"] == ["summary", "artifact"]
    assert params["properties"]["files"]["default"] == []
    assert params["properties"]["files"]["maxItems"] == 16
    for tool in ("python_run", "git_publish"):
        assert "审批" in schemas[tool]["description"]
    assert "queued" in schemas["message"]["description"]
    assert "候选" in schemas["finish"]["description"]


def test_human_private_group_and_agent_message_are_queued_only(tmp_path):
    s = session(tmp_path, [call("message", to=["human"], text="人类可见但不等待"),
        call("delegate", agent="coder", goal="任务", files=[]), write(), finish(), write(), finish()])
    assert s.human_message("只给coder", ["coder"])["queued"] == ["coder"]
    s.human_message("显式群聊", ["coder", "researcher"])
    result = s.run("用户私聊目标")
    assert result["status"] == "completed"
    goals = [m for m in s.bus.view("coordinator") if m.sender == "human"]
    assert len(goals) == 1 and goals[0].recipients == ("coordinator",)
    assert goals[0].payload["text"] == "用户私聊目标"
    assert any(m.sender == "coordinator" for m in s.bus.view("human"))
    assert not any(e["event"] == "waiting_human" for e in result["trace"])
    content = "\n".join(m.get("content") or "" for m in s.transcripts["coder"])
    assert json.dumps("只给coder")[1:-1] in content
    assert s.transcripts["researcher"] == []
    audit = (s.root / "audit.jsonl").read_text()
    for text in ("只给coder", "显式群聊", "人类可见但不等待", "用户私聊目标"):
        assert text not in json.dumps(result["trace"], ensure_ascii=False)
        assert json.dumps(text)[1:-1] not in audit


@pytest.mark.parametrize("scope,success", [("task", True), ("smoke", False)])
def test_verification_scope_gates_success_memory(tmp_path, scope, success):
    s = session(tmp_path, [write(content="未经证明的模型结论"), finish()], verification_scope=scope)
    result = s.run("验收范围", verifier=verified)
    assert result["passed"] and result["verification_scope"] == scope
    records = s.memories["coordinator"].retrieve("验收范围")
    assert bool(records) is success
    assert "未经证明的模型结论" not in json.dumps(records, ensure_ascii=False)


def test_actionable_failure_lessons(tmp_path):
    s = session(tmp_path, [call("fs_read", path=1), call("python_run", path="check.py"), write(), finish()])
    s.run("失败教训")
    records = json.dumps(s.memories["coordinator"].retrieve("失败教训"), ensure_ascii=False)
    assert "schema" in records and "委派" in records


@pytest.mark.parametrize("options", [{"max_depth": 4}, {"max_turns": 129}, {"max_turns": True},
    {"budget": Budget(1025, 100, 10)}, {"budget": Budget(1, 10000001, 10)},
    {"budget": Budget(1, 100, 3601)}, {"verification_scope": "other"}])
def test_session_upper_bounds(tmp_path, options):
    with pytest.raises(ValueError, match="INVALID_"):
        session(tmp_path, [], **options)


@pytest.mark.parametrize("reply", [call("message", to=["human"] * 6, text="重复"),
    call("message", to=["unknown"], text="未知"), call("message", to=[], text="空"),
    call("message", to=["human"], text="x" * 4097),
    call("delegate", agent="coder", goal="x" * 16385, files=[]),
    call("fs_write", path="a.txt", content="中" * 21846),
    call("fs_read", path="x" * 201)])
def test_tool_argument_bounds_reject_without_side_effects(tmp_path, reply):
    s = session(tmp_path, [reply, write(), finish()])
    assert s.run("边界")["status"] == "completed"
    assert responses(s)[0]["error"] == "INVALID_ARGUMENTS"
    assert s.bus.view("human")[0].payload["text"] == "边界"
    assert len(s.bus.view("human")) == 1
    assert not (s.workspaces["coordinator"] / "a.txt").exists()


def test_public_input_bounds(tmp_path):
    s = session(tmp_path, [call("ask_human", question="暂停")])
    with pytest.raises(ValueError, match="INVALID_GOAL"):
        s.run("x" * 16385)
    for recipients in ([], ["coder", "coder"], ["unknown"], "coder"):
        with pytest.raises(ValueError, match="INVALID_ARGUMENTS"):
            s.human_message("内容", recipients)
    with pytest.raises(ValueError, match="INVALID_ARGUMENTS"):
        s.human_message("x" * 16385, ["coder"])
    assert s.run("暂停")["status"] == "waiting_human"
    with pytest.raises(ValueError, match="INVALID_ANSWER"):
        s.resume("x" * 4097)
    assert s.pending is not None


@pytest.mark.parametrize("batch", [False, True])
def test_duplicate_tool_ids_prevent_side_effect_replay(tmp_path, batch):
    first = write("once.txt", "第一次")
    duplicate = Reply(None, (ToolCall(first.tool_calls[0].id, "fs_write",
                                     json.dumps({"path": "once.txt", "content": "重放"})),), 2, 3)
    script = [Reply(None, (*first.tool_calls, *duplicate.tool_calls))] if batch else [first, duplicate]
    s = session(tmp_path, script)
    result = s.run("重复调用")
    assert result["error"] == "DUPLICATE_TOOL_CALL_ID" and not result["passed"]
    target = s.workspaces["coordinator"] / "once.txt"
    assert not target.exists() if batch else target.read_text() == "第一次"


def test_finish_accepts_sixteen_files_without_truncation(tmp_path):
    names = [f"part{i}.py" for i in range(16)]
    content = "#" + "x" * 65533 + "\r\n"
    s = session(tmp_path, [call("delegate", agent="coder", goal="完整交付", files=[]),
        *[write(name, content) for name in names], write("report.md", "报告"),
        call("finish", summary="候选", artifact="report.md", files=names),
        write(), finish()], max_turns=20)
    assert s.run("上界交接")["status"] == "completed"
    returned = responses(s)[0]
    assert len(returned["files"]) == 16 and len(returned["mapping"]) == 17
    assert all((s.workspaces["coordinator"] / path).read_bytes() == content.encode()
               for path in returned["files"])


def test_duplicate_tool_id_is_global_across_roles(tmp_path):
    first = write("once.txt", "父角色")
    child_call = Reply(None, (ToolCall(first.tool_calls[0].id, "fs_write",
                                      json.dumps({"path": "once.txt", "content": "子角色"})),))
    s = session(tmp_path, [first, call("delegate", agent="coder", goal="子任务", files=[]), child_call])
    assert s.run("跨角色重放")["error"] == "DUPLICATE_TOOL_CALL_ID"
    assert not (s.workspaces["coder"] / "once.txt").exists()
    assert responses(s)[-1]["error"] == "DUPLICATE_TOOL_CALL_ID"


def test_deadline_before_verifier_does_not_invoke_it(tmp_path):
    now = [0.0]
    s = session(tmp_path, [write(), finish()], budget=Budget(60, 2000000, 10, clock=lambda: now[0]))
    respond = s._respond
    def late_finish_response(frame, tool, result):
        respond(frame, tool, result)
        if tool.name == "finish":
            now[0] = 10.0
    s._respond = late_finish_response
    result = s.run("验收前超时", verifier=lambda: pytest.fail("超时后不应调用 verifier"))
    assert result["error"] == "BUDGET_EXCEEDED" and not result["passed"]


def test_expired_session_never_calls_model(tmp_path):
    s = session(tmp_path, [write()], budget=Budget(60, 2000000, 0))
    assert s.run("已过期")["error"] == "BUDGET_EXCEEDED"
    assert s.llm.requests == []


def test_independent_verifier_receives_each_frame_and_isolated_candidate(tmp_path):
    observed = []
    def hook(agent, goal, workspace, candidate):
        observed.append((agent, goal, workspace, dict(candidate)))
        assert (workspace / candidate["artifact"]).read_text() == "已完成"
        candidate["summary"] = "不能污染候选"
        candidate["files"].append("不能污染列表.py")
        return [{"passed": True, "secret": "HOST_SECRET"}]
    s = session(tmp_path, [call("delegate", agent="coder", goal="独立子任务", files=[]),
        write(), finish(), write(), finish()], subtask_verifier=hook)
    result = s.run("父任务", verifier=verified)
    assert result["passed"]
    assert [(a, g) for a, g, _, _ in observed] == [("coder", "独立子任务"), ("coordinator", "父任务")]
    assert observed[0][2] == s.workspaces["coder"]
    assert result["subtask_verified_count"] == result["subtask_count"] == 1
    assert result["subtask_failed_count"] == result["subtask_unverified_count"] == 0
    assert result["subtask_completion_rate"] == 1
    assert responses(s)[0]["verified"] is True
    assert result["candidate"]["files"] == []
    assert "HOST_SECRET" not in json.dumps(result)
    records = s.memories["coder"].retrieve("独立子任务")
    assert records and records[0]["outcome"] == "success"


def test_subtask_rejection_cannot_be_overridden_by_final_verifier(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="不合格", files=[]),
        write(), finish(), write(), finish()],
        subtask_verifier=lambda agent, *_: [{"passed": agent != "coder"}])
    result = s.run("整体", verifier=verified)
    assert result["status"] == "failed" and not result["passed"]
    assert result["error"] == "SUBTASK_REJECTED"
    assert result["subtask_failed_count"] == 1 and result["subtask_completion_rate"] == 0
    assert responses(s)[0]["ok"] is False and responses(s)[0]["verified"] is False
    assert not any(r["outcome"] == "success" for m in s.memories.values() for r in m.retrieve("整体 不合格"))


@pytest.mark.parametrize("checks", [[], {}, [True], [{"passed": 1}], [{"passed": "true"}],
                                   [{"passed": None}], [{"passed": True}] * 65])
def test_strict_subtask_checks_fail_closed(tmp_path, checks):
    s = session(tmp_path, [call("delegate", agent="coder", goal="严格子任务", files=[]), write(), finish()],
                subtask_verifier=lambda *_: checks)
    result = s.run("严格", verifier=verified)
    assert result["error"] == "INVALID_SUBTASK_VERIFIER_CHECKS" and not result["passed"]
    assert result["subtask_failed_count"] == 1
    assert not any(r["outcome"] == "success" for m in s.memories.values() for r in m.retrieve("严格"))


def test_subtask_verifier_exception_is_sanitized(tmp_path):
    def hook(*args):
        raise RuntimeError("HOST_SECRET")
    s = session(tmp_path, [write(), finish()], subtask_verifier=hook)
    result = s.run("异常")
    assert result["error"] == "SUBTASK_VERIFIER_ERROR"
    assert "HOST_SECRET" not in json.dumps(result)
    assert "HOST_SECRET" not in json.dumps(s.memories["coordinator"].retrieve("异常"))


@pytest.mark.parametrize("with_hook", [True, False])
def test_unfinished_delegations_stay_in_denominator(tmp_path, with_hook):
    s = session(tmp_path, [call("delegate", agent="coder", goal="外层", files=[]),
        call("delegate", agent="reviewer", goal="内层", files=[]), write(), finish()],
        budget=Budget(4, 2000000, 120), subtask_verifier=(lambda *_: verified()) if with_hook else None)
    result = s.run("不完整")
    assert result["error"] == "BUDGET_EXCEEDED"
    assert result["subtask_count"] == 2 and result["subtask_candidate_count"] == 1
    assert result["subtask_verified_count"] == int(with_hook)
    assert result["subtask_unverified_count"] == (1 if with_hook else 2)
    assert result["subtask_completion_rate"] == (0.5 if with_hook else None)
    assert result["subtasks"][0]["status"] == "incomplete"


def test_waiting_delegation_is_unverified_not_invisible(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="等待", files=[]),
        call("ask_human", question="确认")], subtask_verifier=lambda *_: verified())
    result = s.run("暂停")
    assert result["status"] == "waiting_human"
    assert result["subtask_count"] == result["subtask_unverified_count"] == 1
    assert result["subtask_candidate_count"] == 0 and result["subtask_completion_rate"] == 0


def test_subtask_hook_deadline_and_smoke_memory(tmp_path):
    now = [0.0]
    invoked = []
    def hook(*args):
        invoked.append(True)
        now[0] = 10.0
        return verified()
    s = session(tmp_path, [write(), finish()], budget=Budget(60, 2000000, 10, clock=lambda: now[0]),
                subtask_verifier=hook)
    result = s.run("超时", verifier=lambda: pytest.fail("不能在超时后验收"))
    assert invoked == [True] and result["error"] == "BUDGET_EXCEEDED"
    assert s.frames[0].verification == "unverified"
    assert not any(r["outcome"] == "success" for r in s.memories["coordinator"].retrieve("超时"))
    smoke = session(tmp_path, [call("delegate", agent="coder", goal="检查", files=[]),
        write(), finish(), write(), finish()], verification_scope="smoke", subtask_verifier=lambda *_: verified())
    result = smoke.run("smoke", verifier=verified)
    assert result["passed"] and result["subtask_verified_count"] == 1
    assert not any(m.retrieve("smoke 检查") for m in smoke.memories.values())


def test_no_subtasks_has_no_rate_even_with_hook(tmp_path):
    s = session(tmp_path, [write(), finish()], subtask_verifier=lambda *_: verified())
    result = s.run("只有顶层")
    assert not result["passed"] and result["verification"] == "unverified"
    assert result["subtask_count"] == 0 and result["subtask_completion_rate"] is None
