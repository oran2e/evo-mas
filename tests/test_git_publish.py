"""Offline tests: replace every subprocess.run call; perform no Git or network operations."""
import hashlib
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from mas.git_publish import ApprovedGitPublisher

REMOTE = "https://github.com/example/testing.git"
BRANCH = "mvp/test-1"


@pytest.fixture
def workspace():
    # Do not use the persistent tmp_path from the project conftest, to avoid creating other project files.
    with tempfile.TemporaryDirectory(prefix="git-publish-test-") as folder:
        base = Path(folder).resolve()
        root = base / "agent"
        root.mkdir(mode=0o700)
        (root / "hello.py").write_bytes(b"print('snapshot')\n")
        yield base, root, base / "exports"


@pytest.fixture(autouse=True)
def git_stub(monkeypatch):
    run = Mock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr("mas.git_publish.subprocess.run", run)
    return run


def publisher(export_root, approve=lambda request: True, **overrides):
    options = {"remote": REMOTE, "branch": BRANCH, "author_name": "Test Author",
               "author_email": "test@example.invalid", "approve": approve}
    options.update(overrides)
    return ApprovedGitPublisher(export_root, **options)


def arguments(call):
    argv = call.args[0]
    index = 1
    while argv[index] == "-c":
        index += 2
    return argv[index:]


@pytest.mark.parametrize("answer", [False, None, 0, 1, "True", [], {"approved": True}])
def test_only_literal_true_approves(workspace, git_stub, answer):
    _, root, exports = workspace
    approve = Mock(return_value=answer)
    result = publisher(exports, approve)(root, ["hello.py"], "export snapshot")
    assert result == {"ok": False, "code": "denied"}
    assert not exports.exists()
    git_stub.assert_not_called()
    approve.assert_called_once()


def test_approval_error_is_private(workspace, git_stub):
    _, root, exports = workspace
    approve = Mock(side_effect=RuntimeError("private path and secret"))
    assert publisher(exports, approve)(root, ["hello.py"], "message") == {
        "ok": False, "code": "approval_error"}
    assert not exports.exists()
    git_stub.assert_not_called()


@pytest.mark.parametrize("remote", [
    "http://github.com/a/b.git", "https://github.com/a/b", "https://github.com/a/b.git?x=1",
    "https://github.com/a/b.git#x", "https://user:secret@github.com/a/b.git",
    "https://github.com:443/a/b.git", "https://github.com.evil/a/b.git",
    "https://github.com/a/../b.git", "https://github.com/a/%62.git",
    "https://github.com/a/b.git\n", "ssh://git@github.com/a/b.git",
    "git@github.com:a/b.git", "ext::helper", "/tmp/local.git", "file:///tmp/local.git",  # robustness-purpose: R8 rejected-input git-remote-local-rejected
])
def test_remote_allowlist(workspace, git_stub, remote, monkeypatch):
    approve = Mock()
    opening = Mock(side_effect=AssertionError("unexpected file open"))
    with monkeypatch.context() as patch:
        patch.setattr("mas.git_publish.os.open", opening)
        with pytest.raises(ValueError, match="^只允许严格的 GitHub HTTPS 仓库地址$"):
            publisher(workspace[2], approve=approve, remote=remote)
    opening.assert_not_called()
    approve.assert_not_called()
    git_stub.assert_not_called()
    assert not workspace[2].exists()


@pytest.mark.parametrize("branch", [
    "main", "master", "mvp/", "mvp/a/b", "mvp/a..b", "mvp/a.lock", "mvp/x\n",
    "mvp/a:b", "mvp/a b", "refs/heads/mvp/a", "--force", "+mvp/a", "MVP/a",
])
def test_branch_allowlist(workspace, branch):
    with pytest.raises(ValueError):
        publisher(workspace[2], branch=branch)


@pytest.mark.parametrize("overrides", [
    {"author_name": "\nInjected"}, {"author_name": "Name <other>"},
    {"author_email": "not-an-email"}, {"author_email": "a@b\n"},
    {"git_binary": "git"}, {"git_binary": "/usr/../bin/git"},
])
def test_invalid_host_configuration(workspace, overrides):
    with pytest.raises(ValueError):
        publisher(workspace[2], **overrides)


@pytest.mark.parametrize("approve", [None, False, 1, "yes", {}])
def test_noncallable_approval_requires_type_error(workspace, git_stub, approve):
    with pytest.raises(TypeError, match="需要宿主审批回调"):
        publisher(workspace[2], approve=approve)
    assert not workspace[2].exists()
    git_stub.assert_not_called()


@pytest.mark.parametrize("paths", [
    [], ["hello.py"] * 2, ["x.py"] * 17, [".env"], [".env.txt"], [".hidden.md"],
    ["nested/file.py"], ["../hello.py"], ["/hello.py"], ["file\\name.py"],
    ["-option.txt"], ["file.json"], ["file.PY"], ["*.py"], [":(top)hello.py"],
    ["hello.py\x00"], ["hello\n.py"], [123], ("hello.py",),
])
def test_input_allowlist(workspace, git_stub, paths):
    _, root, exports = workspace
    approve = Mock(return_value=True)
    result = publisher(exports, approve)(root, paths, "message")
    assert result == {"ok": False, "code": "invalid_request"}
    approve.assert_not_called()
    git_stub.assert_not_called()
    assert not exports.exists()


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "directory", "fifo", "oversize"])
def test_unsafe_source_files(workspace, git_stub, kind):
    _, root, exports = workspace
    target = root / "unsafe.txt"
    if kind == "symlink":
        target.symlink_to(root / "hello.py")
    elif kind == "hardlink":
        os.link(root / "hello.py", target)
    elif kind == "directory":
        target.mkdir()
    elif kind == "fifo":
        os.mkfifo(target)
    else:
        target.write_bytes(b"x" * (64 * 1024 + 1))
    approve = Mock(return_value=True)
    result = publisher(exports, approve)(root, [target.name], "message")
    assert result["ok"] is False
    approve.assert_not_called()
    git_stub.assert_not_called()
    assert not exports.exists()


@pytest.mark.parametrize("location", ["root", "root_parent", "exports", "export_parent"])
def test_directory_symlinks_are_rejected(workspace, git_stub, location):
    base, root, exports = workspace
    alias = base / "alias"
    if location == "root":
        alias.symlink_to(root, target_is_directory=True)
        root = alias
    elif location == "root_parent":
        alias.symlink_to(base, target_is_directory=True)
        root = alias / "agent"
    elif location == "exports":
        exports.symlink_to(root, target_is_directory=True)
    else:
        alias.symlink_to(base, target_is_directory=True)
        exports = alias / "exports"
    approve = Mock(return_value=True)
    assert publisher(exports, approve)(root, ["hello.py"], "message")["ok"] is False
    approve.assert_not_called()
    git_stub.assert_not_called()


@pytest.mark.parametrize("location", ["root", "exports", "export_parent"])
def test_writable_by_others_rejected(workspace, git_stub, location):
    base, root, exports = workspace
    exports.mkdir(mode=0o700)
    target = {"root": root, "exports": exports, "export_parent": base}[location]
    target.chmod(0o777)
    approve = Mock(return_value=True)
    assert publisher(exports, approve)(root, ["hello.py"], "message")["ok"] is False
    approve.assert_not_called()
    git_stub.assert_not_called()


@pytest.mark.parametrize("mode", ["same", "inside_source", "contains_source"])
def test_export_never_touches_source_tree(workspace, git_stub, mode):
    base, root, _ = workspace
    exports = {"same": root, "inside_source": root / "out", "contains_source": base}[mode]
    assert publisher(exports)(root, ["hello.py"], "message")["ok"] is False
    git_stub.assert_not_called()


def test_approval_request_and_snapshot_binding(workspace, git_stub):
    _, root, exports = workspace
    original = (root / "hello.py").read_bytes()
    (root / "private.txt").write_text("not selected")
    (root / ".env").write_text("not read")
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("source sentinel")
    seen = []

    def approve(request):
        assert not exports.exists()
        git_stub.assert_not_called()
        seen.append({**request, "paths": list(request["paths"]), "hashes": dict(request["hashes"])})
        (root / "hello.py").write_bytes(b"changed after approval")
        request["paths"].append("private.txt")
        request["hashes"]["hello.py"] = "forged"
        request.update(remote="ext::bad", branch="main", message="altered")
        return True

    result = publisher(exports, approve)(root, ["hello.py"], "approved message")
    assert result == {"ok": True, "code": "push_completed"}
    assert seen == [{"remote": REMOTE, "branch": BRANCH, "paths": ["hello.py"],
                     "hashes": {"hello.py": hashlib.sha256(original).hexdigest()},
                     "message": "approved message", "author_name": "Test Author",
                     "author_email": "test@example.invalid"}]
    job, = exports.iterdir()
    assert (job / "repo" / "hello.py").read_bytes() == original
    assert {p.name for p in (job / "repo").iterdir()} == {"hello.py"}
    assert (root / ".git" / "config").read_text() == "source sentinel"
    calls = [arguments(call) for call in git_stub.call_args_list]
    assert ["add", "--", "hello.py"] in calls
    assert ["commit", "-m", "approved message"] in calls
    assert calls[-1] == ["push", "--porcelain", "--", REMOTE,
                         f"refs/heads/{BRANCH}:refs/heads/{BRANCH}"]
    assert str(exports) not in repr(result)


def test_git_arguments_and_environment_isolation(workspace, git_stub, monkeypatch):
    _, root, exports = workspace
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_CONFIG_COUNT",
                "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0", "GIT_CONFIG_PARAMETERS",
                "GIT_TEMPLATE_DIR", "GIT_ASKPASS", "SSH_ASKPASS", "GIT_SSH_COMMAND",
                "GIT_AUTHOR_NAME", "GIT_COMMITTER_EMAIL", "GIT_SSL_NO_VERIFY",
                "LD_PRELOAD", "DYLD_INSERT_LIBRARIES", "HTTPS_PROXY", "GH_TOKEN",
                "GITHUB_TOKEN", "GH_HOST", "GH_CONFIG_DIR", "GH_ENTERPRISE_TOKEN",
                "GITHUB_ENTERPRISE_TOKEN", "HOME", "PATH", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, "untrusted-sentinel")
    result = publisher(exports)(root, ["hello.py"], "-message\nbody")
    assert result["ok"] is True
    job, = exports.iterdir()
    assert {p.name for p in job.iterdir()} == {"repo", "home", "hooks", "template"}
    for name in ("home", "hooks", "template"):
        assert list((job / name).iterdir()) == []
    for call in git_stub.call_args_list:
        argv = call.args[0]
        assert argv[0] == "/usr/bin/git"
        assert "credential.helper=" in argv
        assert f"core.hooksPath={job / 'hooks'}" in argv
        assert "protocol.allow=never" in argv
        assert "protocol.https.allow=always" in argv
        assert "http.followRedirects=false" in argv
        assert "http.sslVerify=true" in argv
        assert call.kwargs == {
            "cwd": job / "repo", "env": {
                "PATH": "/usr/bin:/bin", "HOME": str(job / "home"),
                "XDG_CONFIG_HOME": str(job / "home"), "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_TERMINAL_PROMPT": "0",
                "GIT_ATTR_NOSYSTEM": "1", "GIT_LITERAL_PATHSPECS": "1",
                "GIT_ALLOW_PROTOCOL": "https", "LC_ALL": "C",
                "GH_HOST": "github.com", "GH_PROMPT_DISABLED": "1",
            }, "shell": False, "timeout": 30, "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "check": False,
        }
    commands = [arguments(call) for call in git_stub.call_args_list]
    assert commands[0] == ["init", f"--template={job / 'template'}", f"--initial-branch={BRANCH}", "."]
    assert ["config", "--local", "--replace-all", "--", "user.name", "Test Author"] in commands
    assert ["config", "--local", "--replace-all", "--", "user.email", "test@example.invalid"] in commands
    assert ["config", "--local", "--replace-all", "--", "credential.helper", ""] in commands
    assert not any("--force" in arg or "gh auth" in arg for cmd in commands for arg in cmd)
    assert not any("gpgsign" in arg.lower() or "--no-gpg-sign" in arg
                   for call in git_stub.call_args_list for arg in call.args[0])
    assert all([arg for arg in call.args[0] if arg.startswith("credential.helper=")]
               == ["credential.helper="] for call in git_stub.call_args_list)


@pytest.fixture
def gh_paths(workspace):
    base, _, _ = workspace
    # Test content is non-executable; subprocess is always mocked, and real gh is never invoked.
    helper = base / "trusted gh ' ; $(unused)"
    helper.write_text("测试占位，不得执行\n")
    helper.chmod(0o700)
    config_dir = base / "gh config"
    config_dir.mkdir(mode=0o700)
    return helper, config_dir


@pytest.mark.parametrize("explicit_config", [False, True])
def test_host_gh_helper_and_config_are_explicit_and_private(
    workspace, gh_paths, git_stub, monkeypatch, explicit_config,
):
    _, root, exports = workspace
    helper, config_dir = gh_paths
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
                "GH_CONFIG_DIR", "GH_HOST", "HOME", "HTTPS_PROXY", "GIT_CONFIG_PARAMETERS"):
        monkeypatch.setenv(key, "untrusted-sentinel")

    def approve(request):
        git_stub.assert_not_called()
        request.update(credential_helper="/evil/gh", gh_config_dir="/evil/config",
                       remote="https://evil.invalid/repo.git", branch="main")
        return True

    # Allow no file reads beyond the selected snapshots, especially gh configuration or helper contents.
    original_fdopen = os.fdopen
    source_identity = (root / "hello.py").stat()

    def guarded_fdopen(fd, mode, *args, **kwargs):
        if "r" in mode:
            info = os.fstat(fd)
            assert (info.st_dev, info.st_ino) == (source_identity.st_dev, source_identity.st_ino)
        return original_fdopen(fd, mode, *args, **kwargs)

    monkeypatch.setattr("mas.git_publish.os.fdopen", guarded_fdopen)
    monkeypatch.setattr(Path, "read_text", Mock(side_effect=AssertionError("禁止读取配置")))
    monkeypatch.setattr(Path, "read_bytes", Mock(side_effect=AssertionError("禁止读取配置")))
    result = publisher(exports, approve, credential_helper=str(helper),
                       gh_config_dir=config_dir if explicit_config else None)(root, ["hello.py"], "save")
    assert result == {"ok": True, "code": "push_completed"}
    job, = exports.iterdir()
    expected_helper = f"credential.helper=!{shlex.quote(str(helper))} auth git-credential"
    for call in git_stub.call_args_list:
        argv, env = call.args[0], call.kwargs["env"]
        assert argv[0] == "/usr/bin/git" and call.kwargs["shell"] is False
        assert [arg for arg in argv if arg.startswith("credential.helper=")] == [
            "credential.helper=", expected_helper]
        assert shlex.split(expected_helper.split("=!", 1)[1]) == [
            str(helper), "auth", "git-credential"]
        assert "http.followRedirects=false" in argv
        assert env["GH_HOST"] == "github.com" and env["GH_PROMPT_DISABLED"] == "1"
        assert env["HOME"] == env["XDG_CONFIG_HOME"] == str(job / "home")
        assert env.get("GH_CONFIG_DIR") == (str(config_dir) if explicit_config else None)
        assert "untrusted-sentinel" not in env.values()
        assert not any("TOKEN" in key or "PROXY" in key for key in env)
        assert not any("gpgsign" in arg.lower() for arg in argv)
    assert arguments(git_stub.call_args_list[-1]) == [
        "push", "--porcelain", "--", REMOTE, f"refs/heads/{BRANCH}:refs/heads/{BRANCH}"]
    assert str(helper) not in repr(result) and str(config_dir) not in repr(result)


@pytest.mark.parametrize("helper", ["gh", "", "/usr/../bin/gh", "/", "/x\x00gh",
                                       "/x\ngh", "/x\x7fgh", 1, Path("/usr/bin/gh")])
def test_gh_requires_strict_absolute_string(workspace, git_stub, helper):
    with pytest.raises(ValueError):
        publisher(workspace[2], credential_helper=helper)
    git_stub.assert_not_called()


@pytest.mark.parametrize("kind", ["missing", "nonexec", "directory", "fifo", "symlink",
                                  "parent_symlink", "writable", "foreign_owner"])
def test_gh_requires_trusted_executable_regular_file(workspace, gh_paths, git_stub, monkeypatch, kind):
    base, _, exports = workspace
    helper, _ = gh_paths
    if kind == "missing":
        helper = base / "missing"
    elif kind == "nonexec":
        helper.chmod(0o600)
    elif kind == "directory":
        helper = base
    elif kind == "fifo":
        helper = base / "pipe"
        os.mkfifo(helper, 0o700)
    elif kind in ("symlink", "parent_symlink"):
        alias = base / "alias"
        alias.symlink_to(helper if kind == "symlink" else base)
        helper = alias if kind == "symlink" else alias / helper.name
    elif kind == "writable":
        helper.chmod(0o777)
    else:
        original_stat = os.stat

        def foreign_stat(path, *args, **kwargs):
            info = original_stat(path, *args, **kwargs)
            if path == helper.name:
                fields = list(info)
                fields[4] = os.geteuid() + 1
                return os.stat_result(fields)
            return info

        monkeypatch.setattr("mas.git_publish.os.stat", foreign_stat)
    with pytest.raises(ValueError):
        publisher(exports, credential_helper=str(helper))
    git_stub.assert_not_called()


@pytest.mark.parametrize("kind", ["relative", "string", "traversal", "root", "control", "missing",
                                  "file", "symlink", "parent_symlink", "writable", "foreign_owner"])
def test_gh_config_requires_safe_directory(workspace, gh_paths, git_stub, monkeypatch, kind):
    base, _, exports = workspace
    helper, config_dir = gh_paths
    if kind in ("relative", "string", "traversal", "root", "control", "missing", "file"):
        config_dir = {"relative": Path("config"), "string": str(config_dir),
                      "traversal": base / ".." / "config", "root": Path("/"),
                      "control": base / "bad\nconfig", "missing": base / "missing",
                      "file": helper}[kind]
    elif kind in ("symlink", "parent_symlink"):
        alias = base / "alias"
        alias.symlink_to(config_dir if kind == "symlink" else base)
        config_dir = alias if kind == "symlink" else alias / config_dir.name
    elif kind == "writable":
        config_dir.chmod(0o777)
    else:
        original_fstat = os.fstat
        inode = config_dir.stat().st_ino

        def foreign_fstat(fd):
            info = original_fstat(fd)
            if info.st_ino == inode:
                fields = list(info)
                fields[4] = os.geteuid() + 1
                return os.stat_result(fields)
            return info

        monkeypatch.setattr("mas.git_publish.os.fstat", foreign_fstat)
    with pytest.raises(ValueError):
        publisher(exports, credential_helper=str(helper), gh_config_dir=config_dir)
    git_stub.assert_not_called()


def test_gh_config_without_helper_is_rejected(workspace, gh_paths, git_stub):
    with pytest.raises(ValueError):
        publisher(workspace[2], gh_config_dir=gh_paths[1])
    git_stub.assert_not_called()


@pytest.mark.parametrize("setting", ["helper", "config"])
@pytest.mark.parametrize("tree", ["source", "exports"])
def test_gh_configuration_cannot_live_in_model_or_export_tree(workspace, gh_paths, git_stub, setting, tree):
    _, root, exports = workspace
    helper, config_dir = gh_paths
    exports.mkdir(mode=0o700)
    target = root if tree == "source" else exports
    if setting == "helper":
        helper.rename(target / "gh")
        helper = target / "gh"
    else:
        config_dir = target
    approve = Mock(return_value=True)
    result = publisher(exports, approve, credential_helper=str(helper), gh_config_dir=config_dir)(
        root, ["hello.py"], "save")
    assert result == {"ok": False, "code": "invalid_request"}
    approve.assert_not_called()
    git_stub.assert_not_called()


@pytest.mark.parametrize("setting", ["helper", "config"])
@pytest.mark.parametrize("after_approval", [False, True])
def test_gh_configuration_is_revalidated(workspace, gh_paths, git_stub, setting, after_approval):
    _, root, exports = workspace
    helper, config_dir = gh_paths
    target = helper if setting == "helper" else config_dir

    def approve(request):
        if after_approval:
            target.chmod(0o777)
        return True

    publish = publisher(exports, approve, credential_helper=str(helper), gh_config_dir=config_dir)
    if not after_approval:
        target.chmod(0o777)
    assert publish(root, ["hello.py"], "save")["ok"] is False
    assert not exports.exists()
    git_stub.assert_not_called()


def test_gh_still_requires_approval(workspace, gh_paths, git_stub):
    _, root, exports = workspace
    helper, config_dir = gh_paths
    result = publisher(exports, lambda _: False, credential_helper=str(helper), gh_config_dir=config_dir)(
        root, ["hello.py"], "save")
    assert result == {"ok": False, "code": "denied"}
    assert not exports.exists()
    git_stub.assert_not_called()


def test_default_unauthenticated_push_failure_is_not_hidden(workspace, git_stub):
    def run(argv, **kwargs):
        stage = arguments(SimpleNamespace(args=(argv,)))[0]
        return SimpleNamespace(returncode=128 if stage == "push" else 0)

    git_stub.side_effect = run
    assert publisher(workspace[2])(workspace[1], ["hello.py"], "save") == {
        "ok": False, "code": "git_failed", "stage": "push", "returncode": 128}


def test_exact_limits_and_random_new_directories(workspace, git_stub):
    _, root, exports = workspace
    names = [f"file{i}.txt" for i in range(16)]
    for name in names:
        (root / name).write_bytes(b"x" * (64 * 1024))
    publish = publisher(exports)
    assert publish(root, names, "first")["ok"] is True
    assert publish(root, names, "second")["ok"] is True
    jobs = list(exports.iterdir())
    assert len(jobs) == 2
    for job in jobs:
        assert {p.name for p in (job / "repo").iterdir()} == set(names)
        assert sum(p.stat().st_size for p in (job / "repo").iterdir()) == 16 * 64 * 1024
    adds = [arguments(call) for call in git_stub.call_args_list if arguments(call)[0] == "add"]
    assert adds == [["add", "--", *names]] * 2


@pytest.mark.parametrize("stage", ["init", "config", "add", "commit", "push"])
def test_git_failure_stops_and_does_not_echo(workspace, git_stub, stage):
    _, root, exports = workspace

    def fail(argv, **kwargs):
        command = arguments(SimpleNamespace(args=(argv,)))
        return SimpleNamespace(returncode=128 if command[0] == stage else 0,
                               stderr=b"secret credential and private path")

    git_stub.side_effect = fail
    result = publisher(exports)(root, ["hello.py"], "message")
    assert result == {"ok": False, "code": "git_failed", "stage": stage, "returncode": 128}
    assert arguments(git_stub.call_args_list[-1])[0] == stage
    assert "secret" not in repr(result) and str(exports) not in repr(result)
    job, = exports.iterdir()
    assert (job / "repo" / "hello.py").is_file()


@pytest.mark.parametrize("error,code", [
    (subprocess.TimeoutExpired("private-command", 30, output=b"secret", stderr=b"secret"), "git_timeout"),
    (FileNotFoundError("private path"), "git_unavailable"),
])
def test_subprocess_errors_are_sanitized(workspace, git_stub, error, code):
    _, root, exports = workspace
    git_stub.side_effect = error
    assert publisher(exports)(root, ["hello.py"], "message") == {
        "ok": False, "code": code, "stage": "init"}
    assert git_stub.call_count == 1


def test_export_created_by_callback_is_not_reused(workspace, git_stub):
    _, root, exports = workspace

    def approve(request):
        exports.mkdir(mode=0o700)
        (exports / "sentinel.txt").write_text("leave untouched")
        return True

    assert publisher(exports, approve)(root, ["hello.py"], "message")["ok"] is False
    assert [p.name for p in exports.iterdir()] == ["sentinel.txt"]
    git_stub.assert_not_called()


def test_existing_export_replacement_is_rejected(workspace, git_stub):
    base, root, exports = workspace
    exports.mkdir(mode=0o700)

    def approve(request):
        exports.rename(base / "old-exports")
        exports.mkdir(mode=0o700)
        return True

    assert publisher(exports, approve)(root, ["hello.py"], "message")["ok"] is False
    assert list(exports.iterdir()) == []
    git_stub.assert_not_called()


def test_source_change_during_read_rejected(workspace, git_stub, monkeypatch):
    _, root, exports = workspace
    original_fstat = os.fstat
    target_inode = (root / "hello.py").stat().st_ino
    reads = 0

    def changing_fstat(fd):
        nonlocal reads
        info = original_fstat(fd)
        if info.st_ino == target_inode:
            reads += 1
            if reads == 2:
                return SimpleNamespace(st_size=info.st_size, st_nlink=info.st_nlink,
                                       st_mtime_ns=info.st_mtime_ns + 1,
                                       st_ctime_ns=info.st_ctime_ns)
        return info

    monkeypatch.setattr("mas.git_publish.os.fstat", changing_fstat)
    approve = Mock(return_value=True)
    assert publisher(exports, approve)(root, ["hello.py"], "message") == {
        "ok": False, "code": "invalid_request"}
    approve.assert_not_called()
    git_stub.assert_not_called()
    assert not exports.exists()


@pytest.mark.parametrize("message", ["", "\x00bad", "x" * 4097, "\rbad"])
def test_message_rejected_before_approval(workspace, git_stub, message):
    _, root, exports = workspace
    approve = Mock(return_value=True)
    assert publisher(exports, approve)(root, ["hello.py"], message)["ok"] is False
    approve.assert_not_called()
    git_stub.assert_not_called()
