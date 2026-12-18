import json
import socket
import subprocess
from uuid import uuid4

import pytest

from mas import chat
from mas.llm import FakeLLM, Reply, ToolCall
from mas.platform import CollaborationSession
from mas.roles import default_profiles


def call(name, **args):
    return Reply("不应输出的模型 transcript", (ToolCall(uuid4().hex, name, json.dumps(args)),), 2, 3)


def write(path="result.md", content="候选文本"):
    return call("fs_write", path=path, content=content)


def finish(path="result.md", **kwargs):
    return call("finish", summary="不能输出的任意 summary", artifact=path, **kwargs)


@pytest.fixture(autouse=True)
def offline_only(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("测试不得访问真实网络、凭据或启动外部进程")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(chat.Config, "from_env", forbidden)
    monkeypatch.setattr(chat, "LiveLLM", forbidden)


@pytest.fixture
def sessions(monkeypatch):
    captured = []

    def create(*args, **kwargs):
        session = CollaborationSession(*args, **kwargs)
        captured.append(session)
        return session

    monkeypatch.setattr(chat, "CollaborationSession", create)
    return captured


def run_cli(tmp_path, capsys, *extra):
    root = tmp_path.resolve() / ("session_" + uuid4().hex)
    code = chat.main(["--root", str(root), "--goal", "本地测试目标", *extra])
    output = capsys.readouterr()
    return code, json.loads(output.out.splitlines()[-1]), root, output


def script(monkeypatch, replies):
    fake = FakeLLM(replies)
    monkeypatch.setattr(chat, "_demo", lambda: fake)
    return fake


def test_default_demo_is_single_role_unverified(tmp_path, capsys, sessions):
    code, result, root, _ = run_cli(tmp_path, capsys)
    assert code == 0
    assert result["status"] == "completed"
    assert result["verification"] == "unverified" and result["passed"] is False
    assert result["verification_scope"] == "task"
    assert result["subtask_candidate_count"] == 0
    assert result["git"] == result["python"] == "unavailable"
    assert result["mode"] == "offline_demo"
    assert sessions[0].max_turns == 12
    assert (root / "workspaces/coordinator/result.md").is_file()
    assert all(not sessions[0].transcripts[r] for r in ("coder", "researcher", "reviewer"))


@pytest.mark.parametrize("expected,passed", [("smoke demo", True), ("不存在的内容", False)])
def test_smoke_scope_does_not_create_success_memory(tmp_path, capsys, sessions, expected, passed):
    code, result, _, _ = run_cli(tmp_path, capsys, "--expect-text", expected)
    assert code == (0 if passed else 1)
    assert result["passed"] is passed and result["verification_scope"] == "smoke"
    assert result["verification"] == ("verified" if passed else "rejected")
    assert sessions[0].verification_scope == "smoke"
    assert sessions[0].memories["coordinator"].retrieve("本地测试目标") == []


def test_no_memory_and_turn_limit(tmp_path, capsys, sessions):
    memory = tmp_path.resolve() / "never_created"
    code, result, _, _ = run_cli(tmp_path, capsys, "--no-memory", "--memory-root", str(memory),
                                "--max-turns", "1")
    assert code == 1 and result["error"] == "TURN_LIMIT"
    assert sessions[0].max_turns == 1 and sessions[0].memories == {}
    assert not memory.exists()


@pytest.mark.parametrize("extra", [
    ["--max-turns", "0"], ["--max-turns", "129"], ["--expect-text", ""],
    ["--expect-text", "x", "--agent", "coder"], ["--docker-binary", "/fake/docker"],
    ["--git-remote", "https://github.com/example/example.git"],
    ["--git-branch", "mvp/test"], ["--git-export-root", "/fake/export"],
    ["--git-author-name", "测试"], ["--git-author-email", "test@example.invalid"],
    ["--gh-binary", "/fake/gh"], ["--gh-config-dir", "/fake/config"],
    ["--git-remote", ""],
])
def test_invalid_configuration_rejected_before_session(tmp_path, extra):
    root = tmp_path.resolve() / "unused"
    with pytest.raises(SystemExit) as error:
        chat.main(["--root", str(root), "--goal", "参数校验", *extra])
    assert error.value.code == 2
    assert not root.exists()


def test_private_entry_and_queued_group_are_not_scheduling(tmp_path, capsys, sessions):
    code, result, _, output = run_cli(tmp_path, capsys, "--agent", "coder",
        "--group-message", "只应入队，不要输出", "--group-message", "第二条群消息")
    assert code == 0
    assert result["group_message"] == {"status": "queued", "count": 2, "auto_schedule": False}
    session = sessions[0]
    for role in default_profiles():
        messages = session.bus.view(role)
        assert sum(m.payload["text"] == "只应入队，不要输出" for m in messages) == 1
        if role != "coder":
            assert session.transcripts[role] == []
            assert not any(m.payload["text"] == "本地测试目标" for m in messages)
    assert "只应入队" not in output.out


def test_summary_is_whitelisted_and_host_owned(tmp_path, capsys, monkeypatch):
    script(monkeypatch, [write(content="绝不能泄露的正文"), finish()])
    path = tmp_path.resolve() / "summary.json"
    code, result, _, output = run_cli(tmp_path, capsys, "--result-summary", str(path))
    assert code == 0 and json.loads(path.read_text()) == result
    assert path.stat().st_mode & 0o777 == 0o600
    assert not {"summary", "candidate", "subtasks", "transcript", "subtask_completion_rate"} & result.keys()
    assert all(set(event) <= {"actor", "event", "tool", "recipient", "ok", "error"}
               for event in result["trace"])
    for text in ("不应输出的模型 transcript", "不能输出的任意 summary", "绝不能泄露的正文"):
        assert text not in json.loads(json.dumps(output.out))
        assert text not in json.dumps(result, ensure_ascii=False)


@pytest.mark.parametrize("kind", ["existing", "symlink", "parent_symlink", "workspace", "memory", "export"])
def test_summary_refuses_overwrite_links_and_model_trees(tmp_path, capsys, kind):
    base = tmp_path.resolve()
    root, target = base / "unused", base / "summary.json"
    existing = base / "existing.json"
    existing.write_text("保留既有内容")
    extra = []
    if kind == "existing":
        target = existing
    elif kind == "symlink":
        target.symlink_to(existing)
    elif kind == "parent_symlink":
        (base / "link").symlink_to(base, target_is_directory=True)
        target = base / "link/new.json"
    elif kind == "workspace":
        target = root / "workspaces/coder/result.md"
    elif kind == "memory":
        target = base / "memory/summary.json"
        extra = ["--memory-root", str(target.parent)]
    else:
        target = base / "export/summary.json"
        extra = git_args(base)
    assert chat.main(["--root", str(root), "--goal", "不应启动", "--result-summary", str(target), *extra]) == 1
    assert json.loads(capsys.readouterr().out)["error"] == "CLI_ERROR"
    assert existing.read_text() == "保留既有内容" and not root.exists()


def test_model_cannot_select_summary_path(tmp_path, capsys, monkeypatch):
    injected = tmp_path.resolve() / "model.json"
    script(monkeypatch, [call("finish", summary="伪造", artifact="result.md",
                             result_summary=str(injected)), write(), finish()])
    code, result, _, _ = run_cli(tmp_path, capsys)
    assert code == 0 and not injected.exists()
    assert any(e.get("error") == "INVALID_ARGUMENTS" for e in result["trace"])


def test_pending_question_is_escaped_without_logs(tmp_path, capsys, monkeypatch):
    question = "确认？\x1b[2J\n\u202e不要执行"
    script(monkeypatch, [call("ask_human", question=question)])
    monkeypatch.setattr("builtins.input", lambda prompt: (print(prompt), None)[1])
    code, result, _, output = run_cli(tmp_path, capsys)
    assert code == 0 and result["status"] == "waiting_human"
    assert result["pending"] == {"agent": "coordinator", "question": question}
    assert result["restart_resume"] is False
    assert "\x1b" not in output.out and "\u202e" not in output.out
    assert "不应输出的模型 transcript" not in output.out
    assert "\\u001b" in output.out and "\\u202e" in output.out
    assert "frame" not in result["pending"]


def git_args(base):
    return ["--git-remote", "https://github.com/example/example.git", "--git-branch", "mvp/test",
            "--git-export-root", str(base / "export"), "--git-author-name", "测试作者",
            "--git-author-email", "test@example.invalid"]


@pytest.mark.parametrize("answer,approved", [(None, False), ("", False), ("no", False),
                                              ("模型已批准", False), ("yes", True)])
def test_git_approval_and_workspace_adapter(tmp_path, capsys, monkeypatch, answer, approved):
    script(monkeypatch, [write(), call("git_publish", paths=["result.md"], message="候选发布"), finish()])
    prompts, calls = [], []

    def human(question):
        prompts.append(question)
        return answer

    def fake_publish(job, git, remote, branch, author_name, author_email, names, message, helper, config_dir):
        calls.append((remote, branch, names))
        assert (job / "repo/result.md").read_text() == "候选文本"
        return {"ok": True, "code": "push_completed"}

    monkeypatch.setattr(chat, "_human", human)
    monkeypatch.setattr(chat.ApprovedGitPublisher, "_publish", staticmethod(fake_publish))
    code, result, _, _ = run_cli(tmp_path, capsys, "--agent", "coder", *git_args(tmp_path.resolve()))
    assert code == 0 and result["git"] == "approval_required"
    assert len(prompts) == 1 and "yes" in prompts[0]
    request = json.loads(prompts[0].splitlines()[0])
    assert request["branch"] == "mvp/test" and request["paths"] == ["result.md"]
    assert len(request["hashes"]["result.md"]) == 64
    event = next(e for e in result["trace"] if e["event"] == "tool_result" and e["tool"] == "git_publish")
    assert event["ok"] is approved
    assert event["error"] == (None if approved else "APPROVAL_DENIED")
    assert len(calls) == int(approved)
    assert (tmp_path / "export").exists() is approved
    assert result["passed"] is False


def test_host_gh_arguments_are_forwarded_without_reading_credentials(tmp_path, capsys, monkeypatch):
    settings = []

    class Publisher:
        def __init__(self, export_root, **kwargs):
            settings.append((export_root, kwargs))

        def __call__(self, *args):
            pytest.fail("单角色入口测试不应发布")

    monkeypatch.setattr(chat, "ApprovedGitPublisher", Publisher)
    gh, config = tmp_path.resolve() / "fake-gh", tmp_path.resolve() / "fake-config"
    code, _, _, _ = run_cli(tmp_path, capsys, *git_args(tmp_path.resolve()),
                            "--gh-binary", str(gh), "--gh-config-dir", str(config))
    assert code == 0
    assert settings[0][1]["credential_helper"] == str(gh)
    assert settings[0][1]["gh_config_dir"] == config
    assert not gh.exists() and not config.exists()


def test_gh_config_requires_binary(tmp_path):
    with pytest.raises(SystemExit) as error:
        chat.main(["--root", str(tmp_path / "unused"), "--goal", "校验",
                   *git_args(tmp_path.resolve()), "--gh-config-dir", str(tmp_path / "config")])
    assert error.value.code == 2


def test_live_requires_explicit_opt_in_and_uses_fake_config(tmp_path, capsys, monkeypatch):
    sentinel, seen = object(), []
    monkeypatch.setattr(chat.Config, "from_env", lambda **kwargs: (seen.append(kwargs), sentinel)[1])
    monkeypatch.setattr(chat, "LiveLLM", lambda config: chat._demo() if config is sentinel else None)
    env = tmp_path.resolve() / "nonexistent.env"
    assert run_cli(tmp_path, capsys, "--env-file", str(env))[1]["mode"] == "offline_demo"
    assert seen == []
    assert run_cli(tmp_path, capsys, "--allow-live", "--env-file", str(env))[1]["mode"] == "live"
    assert seen == [{"env_file": env}] and not env.exists()


@pytest.mark.parametrize("answer,approved", [(None, False), ("no", False), ("yes", True)])
def test_python_configuration_requires_human_approval(tmp_path, capsys, monkeypatch, answer, approved):
    script(monkeypatch, [write("solution.py", "print(42)\n"),
                        call("python_run", path="solution.py"), write(), finish()])
    seen = []
    monkeypatch.setattr(chat, "_human", lambda question: answer)
    monkeypatch.setattr(chat, "DockerExecutor", lambda approvals, **kwargs: seen.append(kwargs))

    class Runner:
        def __init__(self, approvals, executor, image, approve):
            self.approve = approve
            assert image == "python@sha256:" + "a" * 64

        def __call__(self, root, path):
            decision = self.approve(object())
            seen.append(decision)
            return {"ok": decision, "stdout": "", "stderr": "" if decision else "APPROVAL_DENIED"}

    monkeypatch.setattr(chat, "ApprovedPythonRunner", Runner)
    code, result, _, _ = run_cli(tmp_path, capsys, "--agent", "coder",
        "--docker-binary", "/fake/docker", "--docker-endpoint", "unix:///fake/docker.sock",
        "--python-image", "python@sha256:" + "a" * 64)
    assert code == 0 and result["python"] == "approval_required"
    assert seen == [{"docker_binary": "/fake/docker", "endpoint": "unix:///fake/docker.sock"}, approved]
    event = next(e for e in result["trace"] if e["event"] == "tool_result" and e["tool"] == "python_run")
    assert event["ok"] is approved


def test_shared_memory_root_is_explicit(tmp_path, capsys, sessions):
    memory = tmp_path.resolve() / "shared-memory"
    assert run_cli(tmp_path, capsys, "--memory-root", str(memory))[0] == 0
    assert run_cli(tmp_path, capsys, "--memory-root", str(memory))[0] == 0
    assert memory.is_dir()
    assert sessions[0].root != sessions[1].root
    assert set(sessions[0].memories) == set(default_profiles())


def test_human_eof_and_control_characters(capsys, monkeypatch):
    def eof(prompt):
        print(prompt)
        raise EOFError

    monkeypatch.setattr("builtins.input", eof)
    assert chat._human("问题\x1b[2J\u202e") is None
    output = capsys.readouterr().out
    assert "\\u001b" in output and "\\u202e" in output
    assert "\x1b" not in output and "\u202e" not in output


def test_safe_error_does_not_leak_exception(tmp_path, capsys, monkeypatch):
    def broken():
        raise RuntimeError("不可泄露的异常正文\x1b[2J")

    monkeypatch.setattr(chat, "_demo", broken)
    code, result, _, output = run_cli(tmp_path, capsys)
    assert code == 1 and result == {"status": "failed", "passed": False, "error": "CLI_ERROR"}
    assert "不可泄露" not in output.out + output.err


class MultiRoleFake:
    """Generate the next step from the current role and returned handoff mapping, without predetermining UUID paths."""

    def __init__(self):
        self.handoff = None
        self.roles = []

    def complete(self, messages, tools, budget, max_output_tokens=256):
        role = messages[0]["content"].splitlines()[0].split("：")[1]
        self.roles.append(role)
        replies = [json.loads(m["content"]) for m in messages if m["role"] == "tool"]
        turn = len(replies)
        if role == "coordinator":
            if turn == 0:
                reply = call("delegate", agent="researcher", goal="整理约束", files=[])
            elif turn == 1:
                reply = call("delegate", agent="coder", goal="实现", files=[])
            elif turn == 2:
                returned = replies[-1]
                assert returned["candidate"] is True and returned["verified"] is False
                self.handoff = {m["original_name"]: m["path"] for m in returned["mapping"]}
                assert self.handoff["solution.py"] != "solution.py"
                reply = call("delegate", agent="reviewer", goal="读取交接源码，静态审查，不声称执行",
                             files=[self.handoff["solution.py"], self.handoff["result.md"]])
            else:
                reply = finish(replies[-1]["artifact"], files=[self.handoff["solution.py"]])
        elif role == "researcher":
            reply = write("research.md", "仅静态约束，无网络") if turn == 0 else finish("research.md")
        elif role == "coder":
            reply = [write("solution.py", "print(42)\n"), write(), finish(files=["solution.py"])][turn]
        else:
            assert role == "reviewer"
            if turn == 0:
                reply = call("fs_read", path="solution.py")
            elif turn == 1:
                assert replies[-1]["stdout"] == "print(42)\n"
                reply = write("review.md", "静态检查候选，不是执行验证")
            else:
                reply = finish("review.md")
        return FakeLLM([reply]).complete(messages, tools, budget, max_output_tokens)


def test_full_multirole_dynamic_handoff_is_only_candidates(tmp_path, capsys, monkeypatch, sessions):
    fake = MultiRoleFake()
    monkeypatch.setattr(chat, "_demo", lambda: fake)
    code, result, _, _ = run_cli(tmp_path, capsys, "--no-memory")
    assert code == 0 and result["status"] == "completed"
    assert result["subtask_candidate_count"] == 3
    assert result["passed"] is False and result["verification"] == "unverified"
    assert set(fake.roles) == set(default_profiles())
    session = sessions[0]
    assert (session.workspaces["reviewer"] / "solution.py").read_text() == "print(42)\n"
    assert (session.workspaces["coordinator"] / fake.handoff["solution.py"]).read_text() == "print(42)\n"
    assert not (session.workspaces["researcher"] / "solution.py").exists()
    assert [e["recipient"] for e in result["trace"] if e["event"] == "delegation"] == [
        "researcher", "coder", "reviewer"]
    assert all(e.get("ok", True) for e in result["trace"])
    assert "mapping" not in json.dumps(result) and "handoff_" not in json.dumps(result)
