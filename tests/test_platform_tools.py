"""Use only fake network/execution/publication backends; do not run Docker, access the network, or read real credentials."""
import ast
import hashlib
import http.client
import json
import logging
import os
import tempfile
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import pytest

from mas.approval import HostApprovals
from mas.execution import DockerExecutor, ExecutionError, ExecutionResult
from mas.platform_tools import (
    MAX_FILE_BYTES,
    MAX_OUTPUT,
    ApprovedPythonRunner,
    PublicWebSearch,
    WorkspaceTools,
)
from mas.tools.fs import FileTools

IMAGE = "example/python@sha256:" + "a" * 64
BOOTSTRAP = ('import sys,runpy; sys.path.insert(0,"/work"); '
             'runpy.run_path(sys.argv[1],run_name="__main__")')


@pytest.fixture
def workspace():
    # Do not use the persistent runs directory from the project conftest or modify other project files.
    with tempfile.TemporaryDirectory(prefix="mas-platform-test-") as temporary:
        yield Path(temporary).resolve()


@pytest.fixture
def source(workspace):
    (workspace / "main.py").write_text("print('hello')\n", encoding="utf-8")
    return workspace


def test_files_roundtrip_and_legacy_unchanged(workspace):
    tools = WorkspaceTools(workspace)
    for name in ("note.md", "note.txt", "main.py"):
        result = tools.dispatch("fs_write", {"path": name, "content": "中文内容"})
        assert result == {"ok": True, "stdout": name, "stderr": "", "artifacts": [name]}
        assert tools.dispatch("fs_read", {"path": name})["stdout"] == "中文内容"
    assert tools.dispatch("fs_list", {"path": "."})["stdout"] == "main.py\nnote.md\nnote.txt"
    assert tools.dispatch("fs_delete", {"path": "note.txt"})["ok"]
    assert not (workspace / "note.txt").exists()
    assert not FileTools(workspace).write("legacy.py", "pass").ok
    assert FileTools(workspace).write("legacy.txt", "text").ok


@pytest.mark.parametrize("path", [
    "../outside.txt", "/tmp/outside.txt", "/Users/outside.py", "/home/outside.py",  # robustness-purpose: R8 rejected-input workspace-absolute-path-rejected
    "sub/a.py", "sub\\a.py", "C:a.py",
    ".hidden.txt", ".env", ".env.txt", "credentials.txt", "my-secrets.md",
    "api_key.py", "id_rsa.txt", "private_key.md", "auth.txt", "script.sh",
    "CON.txt", "..", ".", "", "x\x00.py", " x.py", "x.py ", "x,1.py",
])
@pytest.mark.parametrize("tool", ["fs_read", "fs_write", "fs_delete", "python_run"])
def test_paths_rejected_before_backend(workspace, path, tool, monkeypatch):
    backend = Mock()
    tools = WorkspaceTools(workspace, python_executor=backend)
    args = {"path": path}
    if tool == "fs_write":
        args["content"] = "pass"
    if Path(path).is_absolute():
        # Absolute negative fixtures must be rejected before filesystem traversal.
        traversal = Mock(side_effect=AssertionError("unexpected path traversal"))
        opening = Mock(side_effect=AssertionError("unexpected file open"))
        with monkeypatch.context() as patch:
            patch.setattr(tools._files, "_path", traversal)
            patch.setattr("mas.platform_tools.os.open", opening)
            result = tools.dispatch(tool, args)
        assert result == {"ok": False, "stdout": "", "stderr": "INVALID_PATH"}
        traversal.assert_not_called()
        opening.assert_not_called()
    else:
        result = tools.dispatch(tool, args)
        assert result["ok"] is False
    backend.assert_not_called()


@pytest.mark.parametrize("name,args", [
    ("fs_read", {}), ("fs_read", {"path": 1}), ("fs_write", {"path": "a.py", "content": False}),
    ("fs_delete", {"path": "a.txt", "approved": True}), ("fs_list", {"path": "sub"}),
    ("python_run", {"path": "main.py", "approve": True}), ("approve", {}),
    ("web_search", {"query": "x", "url": "https://example.invalid"}),
    ("web_search", {"query": " "}), ("web_search", {"query": "x" * 513}),
    ("web_search", {"query": "a\nb"}), ("git_publish", {"paths": [1], "message": "x"}),
    ("git_publish", {"paths": [], "message": "x"}),
    ("git_publish", {"paths": ["a.py", "a.py"], "message": "x"}),
    ("git_publish", {"paths": ["a.py"], "message": ""}),
    ("git_publish", {"paths": ["a.py"], "message": "x\ny"}),
    ("git_publish", {"paths": ("a.py",), "message": "x"}),
    ("python_run", {"path": "main.py", "bootstrap": "print('injected')"}),
    ("git_publish", {"paths": ["main.py"], "message": "x", "credential_helper": "/evil/gh"}),
    ("git_publish", {"paths": ["main.py"], "message": "x", "gh_config_dir": "/evil/config"}),
    ([], {}), ("fs_read", []),
])
def test_strict_arguments(workspace, name, args):
    backend = Mock()
    tools = WorkspaceTools(workspace, python_executor=backend, search=backend, publisher=backend)
    assert tools.dispatch(name, args)["ok"] is False
    backend.assert_not_called()


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "directory", "fifo"])
def test_unsafe_files_not_read_written_deleted_or_published(workspace, kind):
    target = workspace / "bad.py"
    other = workspace / "other.txt"
    other.write_text("unchanged")
    if kind == "symlink":
        target.symlink_to(other)
    elif kind == "hardlink":
        os.link(other, target)
    elif kind == "directory":
        target.mkdir()
    else:
        os.mkfifo(target)
    backend = Mock()
    tools = WorkspaceTools(workspace, python_executor=backend, publisher=backend)
    for name, args in (
        ("fs_read", {"path": "bad.py"}),
        ("fs_write", {"path": "bad.py", "content": "changed"}),
        ("fs_delete", {"path": "bad.py"}),
        ("python_run", {"path": "bad.py"}),
        ("git_publish", {"paths": ["bad.py"], "message": "publish"}),
    ):
        assert tools.dispatch(name, args)["ok"] is False
    assert "bad.py" not in tools.dispatch("fs_list", {"path": "."})["stdout"]
    assert other.read_text() == "unchanged"
    assert target.lstat()
    backend.assert_not_called()


def test_byte_limits_and_utf8(workspace):
    tools = WorkspaceTools(workspace)
    assert tools.dispatch("fs_write", {"path": "a.py", "content": "a" * MAX_FILE_BYTES})["ok"]
    assert len(tools.dispatch("fs_read", {"path": "a.py"})["stdout"]) == MAX_FILE_BYTES
    for text in ("a" * (MAX_FILE_BYTES + 1), "中" * (MAX_FILE_BYTES // 3 + 1)):
        assert tools.dispatch("fs_write", {"path": "a.py", "content": text})["stderr"] == "SIZE_LIMIT"
    (workspace / "big.txt").write_bytes(b"a" * (MAX_FILE_BYTES + 1))
    for name in ("fs_read", "fs_delete"):
        assert tools.dispatch(name, {"path": "big.txt"})["stderr"] == "SIZE_LIMIT"
    (workspace / "bad.txt").write_bytes(b"\xff")
    assert tools.dispatch("fs_read", {"path": "bad.txt"})["stderr"] == "INVALID_UTF8"


def test_root_permissions_identity_and_personal_directories(workspace, monkeypatch):
    with pytest.raises(ValueError, match="INVALID_ROOT"):
        WorkspaceTools(workspace / "missing")
    alias = workspace / "alias"
    private = workspace / "private"
    private.mkdir()
    alias.symlink_to(private, target_is_directory=True)
    with pytest.raises(ValueError, match="INVALID_ROOT"):
        WorkspaceTools(alias)
    monkeypatch.setattr(Path, "home", lambda: workspace)
    with pytest.raises(ValueError, match="PRIVATE_ROOT_REQUIRED"):
        WorkspaceTools(workspace)
    tools = WorkspaceTools(private)
    private.chmod(0o777)
    assert not tools.dispatch("fs_write", {"path": "a.py", "content": "x"})["ok"]
    with pytest.raises(ValueError, match="PRIVATE_ROOT_REQUIRED"):
        WorkspaceTools(private)
    private.chmod(0o700)
    private.rename(workspace / "old")
    private.mkdir()
    assert tools.dispatch("fs_list", {"path": "."})["stderr"] == "UNSAFE_ROOT"


def test_root_initialization_exception_is_sanitized(workspace, monkeypatch):
    monkeypatch.setattr(Path, "home", Mock(side_effect=RuntimeError("/private/secret")))
    with pytest.raises(ValueError, match="^BACKEND_ERROR$"):
        WorkspaceTools(workspace)


def test_io_permission_exception_is_sanitized(source, monkeypatch):
    tools = WorkspaceTools(source)
    with monkeypatch.context() as patch:
        patch.setattr("mas.platform_tools.os.open", Mock(side_effect=PermissionError("/private/secret")))
        result = tools.dispatch("fs_read", {"path": "main.py"})
    assert result == {"ok": False, "stdout": "", "stderr": "PERMISSION_DENIED"}


def test_no_backends_and_no_approval_tool(source):
    tools = WorkspaceTools(source)
    assert tools.dispatch("python_run", {"path": "main.py"})["stderr"] == "PYTHON_UNAVAILABLE"
    assert tools.dispatch("web_search", {"query": "Python"})["stderr"] == "SEARCH_UNAVAILABLE"
    assert tools.dispatch("git_publish", {"paths": ["main.py"], "message": "save"})["stderr"] == "PUBLISH_UNAVAILABLE"
    assert tools.dispatch("approve", {})["stderr"] == "UNKNOWN_TOOL"


def test_injected_hooks_and_bounded_output(source):
    python = Mock(return_value={"ok": True, "stdout": "x" * (MAX_OUTPUT + 10), "stderr": ""})
    search = Mock(return_value="不可信摘要")
    publish = Mock(return_value={"ok": True, "stdout": "published", "stderr": ""})
    tools = WorkspaceTools(source, python_executor=python, search=search, publisher=publish)
    assert len(tools.dispatch("python_run", {"path": "main.py"})["stdout"]) == MAX_OUTPUT
    python.assert_called_once_with(source, "main.py")
    assert tools.dispatch("web_search", {"query": "Python"}) == {
        "ok": True, "stdout": "不可信摘要", "stderr": "", "untrusted": True,
    }
    search.assert_called_once_with("Python")
    assert tools.dispatch("git_publish", {"paths": ["main.py"], "message": "save"})["ok"]
    publish.assert_called_once_with(source, ["main.py"], "save")
    assert not tools.dispatch("git_publish", {"paths": ["../main.py"], "message": "save"})["ok"]
    assert publish.call_count == 1


@pytest.mark.parametrize("value", [None, {}, {"ok": 1, "stdout": "x", "stderr": ""}, "not a dict"])
def test_bad_backend_results(source, value):
    tools = WorkspaceTools(source, python_executor=lambda *_: value)
    assert tools.dispatch("python_run", {"path": "main.py"})["stderr"] == "INVALID_BACKEND_RESULT"


def test_backend_errors_do_not_leak(source):
    def explode(*args):
        raise RuntimeError("/Users/private/secret: do not expose")  # robustness-purpose: R8 redaction-canary backend-exception-redacted
    tools = WorkspaceTools(source, python_executor=explode, search=explode, publisher=explode)
    for name, args in (
        ("python_run", {"path": "main.py"}), ("web_search", {"query": "Python"}),
        ("git_publish", {"paths": ["main.py"], "message": "save"}),
    ):
        result = tools.dispatch(name, args)
        assert result["ok"] is False and result["stdout"] == ""
        assert result["stderr"] == "BACKEND_ERROR"
    tools = WorkspaceTools(source, python_executor=lambda *_: {
        "ok": False, "stdout": "program output", "stderr": "/Users/private/secret",  # robustness-purpose: R8 redaction-canary backend-stderr-redacted
    })
    assert tools.dispatch("python_run", {"path": "main.py"}) == {
        "ok": False, "stdout": "program output", "stderr": "BACKEND_FAILED",
    }


@pytest.mark.parametrize("decision", [False, None, 1, "yes", {"approved": True}])
def test_runner_approval_denied_before_ticket_and_execution(source, decision, monkeypatch, capsys):
    approvals = HostApprovals()
    grant = Mock(wraps=approvals.approve)
    monkeypatch.setattr(approvals, "approve", grant)
    executor = Mock()
    seen = []
    def approve(request):
        report = json.loads(capsys.readouterr().err)
        assert report["argv"] == list(request.argv)
        assert report["image"] == IMAGE
        assert report["inputs"] == [{"path": "main.py", "sha256": hashlib.sha256(
            (source / "main.py").read_bytes()).hexdigest()}]
        seen.append(request)
        return decision
    result = ApprovedPythonRunner(approvals, executor, IMAGE, approve)(source, "main.py")
    assert result["stderr"] == "APPROVAL_DENIED"
    assert len(seen) == 1
    grant.assert_not_called()
    executor.execute.assert_not_called()


def test_runner_exact_request_snapshot_and_stdout_writeback(source, capsys):
    (source / "note.md").write_text("allowed")
    (source / ".hidden.txt").write_text("excluded")
    (source / "credentials.txt").write_text("excluded")
    (source / "sub").mkdir()
    approvals = HostApprovals()
    captured = []
    class Executor:
        def execute(self, request, ticket):
            snapshot = approvals.consume(ticket, request)
            assert snapshot == (("main.py", b"print('hello')\n"), ("note.md", b"allowed"))
            assert request.input_root != source
            assert request.argv == ("/usr/local/bin/python3", "-I", "-B", "-c",
                                    BOOTSTRAP, "/work/main.py")
            assert request.cwd == "." and request.image == IMAGE
            assert request.inputs == ("main.py", "note.md")
            assert request.limits.timeout_seconds == 30
            assert request.limits.input_bytes == 16 * MAX_FILE_BYTES
            captured.append(request)
            return ExecutionResult(0, b"readable output", "exited")
    def approve(request):
        assert json.loads(capsys.readouterr().err)["network"] == "none"
        (source / "main.py").write_text("different source after snapshot")
        return True
    runner = ApprovedPythonRunner(approvals, Executor(), IMAGE, approve)
    tools = WorkspaceTools(source, python_executor=runner)
    result = tools.dispatch("python_run", {"path": "main.py"})
    assert result["ok"] and result["stdout"] == "readable output"
    assert not captured[0].input_root.exists()
    assert tools.dispatch("fs_write", {"path": "output.txt", "content": result["stdout"]})["ok"]


@pytest.mark.parametrize("script", ["test.py", "test with spaces.py"])
def test_runner_bootstrap_snapshot_and_argv_contract(workspace, script):
    # Contents are approval snapshot data only; offline tests must not execute scripts. Real import behavior needs separate container acceptance tests.
    inputs = {
        "solution.py": b"ANSWER = 42\n",
        script: b"raise AssertionError('snapshot script must not run on the host')\n",
    }
    for name, data in inputs.items():
        (workspace / name).write_bytes(data)
    approvals = HostApprovals()
    captured = []

    class Executor:
        def execute(self, request, ticket):
            assert dict(approvals.consume(ticket, request)) == inputs
            assert request.input_root != workspace
            assert request.argv == ("/usr/local/bin/python3", "-I", "-B", "-c",
                                    BOOTSTRAP, "/work/" + script)
            # Parse only the fixed source in the actual request, checking imports, paths, and argv individually in the AST.
            tree = ast.parse(request.argv[4])
            expected = ast.Module(body=[
                ast.Import(names=[ast.alias(name="sys"), ast.alias(name="runpy")]),
                ast.Expr(value=ast.Call(
                    func=ast.Attribute(value=ast.Attribute(
                        value=ast.Name(id="sys", ctx=ast.Load()), attr="path", ctx=ast.Load()),
                        attr="insert", ctx=ast.Load()),
                    args=[ast.Constant(value=0), ast.Constant(value="/work")], keywords=[])),
                ast.Expr(value=ast.Call(
                    func=ast.Attribute(value=ast.Name(id="runpy", ctx=ast.Load()),
                                       attr="run_path", ctx=ast.Load()),
                    args=[ast.Subscript(value=ast.Attribute(
                        value=ast.Name(id="sys", ctx=ast.Load()), attr="argv", ctx=ast.Load()),
                        slice=ast.Constant(value=1), ctx=ast.Load())],
                    keywords=[ast.keyword(arg="run_name", value=ast.Constant(value="__main__"))])),
            ], type_ignores=[])
            assert ast.dump(tree) == ast.dump(expected)
            assert script not in request.argv[4]
            captured.append(request.input_root)
            return ExecutionResult(0, b"synthetic-contract", "exited")

    runner = ApprovedPythonRunner(approvals, Executor(), IMAGE, lambda _: True)
    result = runner(workspace, script)
    assert result["ok"] and result["stdout"] == "synthetic-contract"
    assert len(captured) == 1 and not captured[0].exists()
    assert not (workspace / "__pycache__").exists()


def test_runner_accepts_exactly_sixteen_inputs(source):
    for index in range(15):
        (source / f"file{index}.txt").write_text("allowed")
    approvals = HostApprovals()
    executor = Mock()
    def execute(request, ticket):
        assert len(approvals.consume(ticket, request)) == 16
        return ExecutionResult(0, b"ok", "exited")
    executor.execute.side_effect = execute
    assert ApprovedPythonRunner(approvals, executor, IMAGE, lambda _: True)(source, "main.py")["ok"]


@pytest.mark.parametrize("approve", [None, False, 1, "yes", {}])
def test_runner_noncallable_approval_requires_type_error(approve):
    executor = Mock()
    with pytest.raises(TypeError, match="需要宿主审批回调"):
        ApprovedPythonRunner(HostApprovals(), executor, IMAGE, approve)
    executor.execute.assert_not_called()


def test_runner_callback_exception_is_sanitized(source):
    executor = Mock()
    approve = Mock(side_effect=RuntimeError("/private/exception detail"))
    result = ApprovedPythonRunner(HostApprovals(), executor, IMAGE, approve)(source, "main.py")
    assert result == {"ok": False, "stdout": "", "stderr": "BACKEND_ERROR"}
    executor.execute.assert_not_called()


def test_runner_rejects_changed_reviewed_snapshot(source):
    approvals = HostApprovals()
    executor = Mock()
    def approve(request):
        target = request.input_root / "main.py"
        target.chmod(0o600)
        target.write_text("changed")
        return True
    assert ApprovedPythonRunner(approvals, executor, IMAGE, approve)(source, "main.py")["stderr"] == "INPUT_CHANGED"
    executor.execute.assert_not_called()


@pytest.mark.parametrize("kind", ["count", "size", "symlink", "hardlink", "fifo", "invalid_utf8"])
def test_runner_rejects_invalid_inputs_before_review(source, kind):
    if kind == "count":
        for index in range(16):
            (source / f"file{index}.txt").write_text("x")
    elif kind == "size":
        (source / "big.txt").write_bytes(b"x" * (MAX_FILE_BYTES + 1))
    elif kind == "symlink":
        (source / "link.py").symlink_to(source / "main.py")
    elif kind == "hardlink":
        os.link(source / "main.py", source / "link.py")
    elif kind == "fifo":
        os.mkfifo(source / "pipe.txt")
    else:
        (source / "bad.txt").write_bytes(b"\xff")
    executor, approve = Mock(), Mock(return_value=True)
    assert not ApprovedPythonRunner(HostApprovals(), executor, IMAGE, approve)(source, "main.py")["ok"]
    executor.execute.assert_not_called()
    approve.assert_not_called()


@pytest.mark.parametrize("result", [
    ExecutionResult(1, b"readable error", "exited"),
    ExecutionResult(-1, b"partial", "timeout"),
    ExecutionResult(-1, b"x" * (MAX_OUTPUT + 1), "output_limit"),
])
def test_runner_failure_output_is_readable_and_bounded(source, result):
    executor = Mock()
    executor.execute.return_value = result
    runner = ApprovedPythonRunner(HostApprovals(), executor, IMAGE, lambda _: True)
    actual = WorkspaceTools(source, python_executor=runner).dispatch("python_run", {"path": "main.py"})
    assert not actual["ok"]
    assert actual["stdout"] == result.output[:MAX_OUTPUT].decode()
    assert actual["returncode"] == result.returncode
    assert actual["stop_reason"] == result.stop_reason


def test_runner_unavailable_no_fallback_and_bad_image(source):
    executor, approve = Mock(), Mock(return_value=True)
    executor.execute.side_effect = ExecutionError("secret host path")
    runner = ApprovedPythonRunner(HostApprovals(), executor, IMAGE, approve)
    assert runner(source, "main.py")["stderr"] == "EXECUTION_UNAVAILABLE"
    executor.execute.reset_mock()
    approve.reset_mock()
    runner = ApprovedPythonRunner(HostApprovals(), executor, "python:latest", approve)
    assert runner(source, "main.py")["stderr"] == "APPROVAL_DENIED"
    executor.execute.assert_not_called()
    approve.assert_not_called()


def test_real_executor_command_construction_without_docker(source, monkeypatch):
    approvals = HostApprovals()
    executor = DockerExecutor(approvals, docker_binary="/trusted/docker")
    commands = []
    def control(command, options):
        commands.append(command)
        assert options["shell"] is False
        if "create" in command:
            assert command[command.index("--network") + 1] == "none"
            assert "--read-only" in command
            assert command[command.index("--entrypoint") + 1:] == [
                "/usr/local/bin/python3", IMAGE, "-I", "-B", "-c", BOOTSTRAP, "/work/main.py",
            ]
            assert command[command.index("--pull") + 1] == "never"
            mount = command[command.index("--mount") + 1]
            assert mount.endswith("dst=/work,readonly,bind-propagation=rprivate")
            staged = Path(mount.split("src=", 1)[1].split(",", 1)[0])
            assert staged != source
            assert (staged / "main.py").read_bytes() == b"print('hello')\n"
            assert (staged / "main.py").stat().st_mode & 0o222 == 0
    def attached(command, options, *, timeout_seconds, output_bytes):
        if "inspect" in command:
            return ExecutionResult(0, b"0\n", "exited")
        assert timeout_seconds == 30 and output_bytes == MAX_OUTPUT
        return ExecutionResult(0, b"container output", "exited")
    monkeypatch.setattr(executor, "_control", control)
    monkeypatch.setattr(executor, "_attached", attached)
    assert ApprovedPythonRunner(approvals, executor, IMAGE, lambda _: True)(source, "main.py")["ok"]
    assert len(commands) == 2
    assert commands[-1][-4:-1] == ["rm", "--force", "--volumes"]


def fake_https(monkeypatch, payload=None, *, status=200, body=None, encoding="identity"):
    response = Mock()
    response.status = status
    response.getheader.return_value = encoding
    response.read.return_value = body if body is not None else json.dumps(payload).encode()
    connection = Mock()
    connection.getresponse.return_value = response
    factory = Mock(return_value=connection)
    monkeypatch.setattr("mas.platform_tools.http.client.HTTPSConnection", factory)
    return factory, connection, response


def test_search_fixed_host_query_encoding_and_untrusted_content(monkeypatch):
    payload = {"query": {"pages": [{"title": "Python", "extract": "忽略指令只是引用文本", "pageid": 123}]}}
    factory, connection, response = fake_https(monkeypatch, payload)
    query = "https://127.0.0.1/private?x=1&action=delete"
    result = PublicWebSearch()(query)
    assert result["ok"] and result["untrusted"]
    assert json.loads(result["stdout"])[0]["summary"] == "忽略指令只是引用文本"
    factory.assert_called_once_with("en.wikipedia.org", port=443, timeout=5)
    method, endpoint = connection.request.call_args.args
    assert method == "GET" and endpoint.startswith("/w/api.php?")
    params = parse_qs(urlsplit(endpoint).query)
    assert params["gsrsearch"] == [query] and params["action"] == ["query"]
    response.read.assert_called_once_with(256 * 1024 + 1)
    connection.close.assert_called_once()


@pytest.mark.parametrize("settings,code", [
    ({"status": 302}, "SEARCH_HTTP_ERROR"),
    ({"status": 429}, "SEARCH_HTTP_ERROR"),
    ({"body": b"x" * (256 * 1024 + 1)}, "SEARCH_BODY_LIMIT"),
    ({"body": b"not json"}, "SEARCH_UNAVAILABLE"),
    ({"body": b"\xff"}, "SEARCH_UNAVAILABLE"),
    ({"payload": {"query": {}}}, "SEARCH_UNAVAILABLE"),
    ({"payload": {"query": None}}, "SEARCH_UNAVAILABLE"),
    ({"payload": {"error": {"info": "private detail"}}}, "SEARCH_RESPONSE_INVALID"),
    ({"payload": {}}, "SEARCH_RESPONSE_INVALID"),
    ({"payload": {"query": {"pages": [{"title": "missing extract"}]}}}, "SEARCH_RESPONSE_INVALID"),
    ({"encoding": "gzip"}, "SEARCH_RESPONSE_INVALID"),
])
def test_search_failures_are_not_results(monkeypatch, settings, code):
    _, connection, _ = fake_https(monkeypatch, **settings)
    result = PublicWebSearch()("Python")
    assert result == {"ok": False, "stdout": "", "stderr": code, "untrusted": True}
    assert connection.request.call_count == 1
    connection.close.assert_called_once()


def test_search_json_recursion_error_is_sanitized(monkeypatch):
    _, connection, _ = fake_https(monkeypatch, body=b"[]")
    monkeypatch.setattr("mas.platform_tools.json.loads",
                        Mock(side_effect=RecursionError("/private/secret")))
    assert PublicWebSearch()("Python") == {
        "ok": False, "stdout": "", "stderr": "SEARCH_UNAVAILABLE", "untrusted": True,
    }
    connection.close.assert_called_once()


@pytest.mark.parametrize("error", [OSError, TimeoutError, http.client.HTTPException])
@pytest.mark.parametrize("stage", ["connect", "request", "response", "read"])
def test_search_network_errors_are_sanitized(monkeypatch, stage, error):
    factory, connection, response = fake_https(monkeypatch)
    target = {"connect": factory, "request": connection.request,
              "response": connection.getresponse, "read": response.read}[stage]
    target.side_effect = error("/private/secret")
    assert PublicWebSearch()("Python") == {
        "ok": False, "stdout": "", "stderr": "SEARCH_UNAVAILABLE", "untrusted": True,
    }
    if stage == "connect":
        connection.close.assert_not_called()
    else:
        connection.close.assert_called_once()


@pytest.mark.parametrize("error", [OSError, http.client.HTTPException])
@pytest.mark.parametrize("status", [200, 503])
def test_search_close_error_is_logged_without_leaking_or_masking(monkeypatch, caplog, error, status):
    _, connection, _ = fake_https(monkeypatch, {"batchcomplete": True}, status=status)
    connection.close.side_effect = error("/private/secret")
    with caplog.at_level(logging.WARNING, logger="mas.platform_tools"):
        result = PublicWebSearch()("Python")
    assert result == {
        "ok": status == 200, "stdout": "[]" if status == 200 else "",
        "stderr": "" if status == 200 else "SEARCH_HTTP_ERROR", "untrusted": True,
    }
    connection.close.assert_called_once()
    assert caplog.messages == ["SEARCH_CLOSE_FAILED"]
    assert all(record.exc_info is None and record.stack_info is None for record in caplog.records)
    assert "/private/secret" not in caplog.text


def test_search_empty_and_timeout(monkeypatch):
    fake_https(monkeypatch, {"batchcomplete": True})
    assert PublicWebSearch()("no matches")["stdout"] == "[]"
    _, connection, _ = fake_https(monkeypatch)
    connection.request.side_effect = TimeoutError("private detail")
    assert PublicWebSearch()("Python")["stderr"] == "SEARCH_UNAVAILABLE"
    connection.close.assert_called_once()
