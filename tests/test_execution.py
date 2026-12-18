"""Verify host API and Docker command constraints; mocks do not establish OS isolation."""
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from mas.approval import (
    Approval,
    ApprovalDenied,
    ExecutionRequest,
    HostApprovals,
    ResourceLimits,
)
from mas.execution import DockerExecutor, ExecutionError

IMAGE = "example/task@sha256:" + "a" * 64


@pytest.fixture
def request_spec(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "input.txt").write_bytes(b"approved input")
    return ExecutionRequest("run-1", "task-1", ("/usr/bin/python3", "input.txt"),
                            IMAGE, source, ("input.txt",))


@pytest.fixture
def backend(monkeypatch):
    state = {"data": b"result", "offset": 0, "ready": True, "reads": []}
    process = Mock()
    process.stdout.fileno.return_value = 12345
    process.wait.return_value = 0
    process.poll.return_value = 0
    selector = Mock()
    selector.select.side_effect = lambda timeout: [object()] if state["ready"] else []
    selector.__enter__ = Mock(return_value=selector)
    selector.__exit__ = Mock(return_value=False)
    monkeypatch.setattr("mas.execution.selectors.DefaultSelector", lambda: selector)

    def read(fd, size):
        assert fd == 12345
        state["reads"].append(size)
        data = state["data"][state["offset"]:state["offset"] + size]
        state["offset"] += len(data)
        return data

    inspect_process = Mock()
    inspect_process.stdout.fileno.return_value = 12346
    inspect_process.wait.return_value = 0
    inspect_process.poll.return_value = 0
    state["inspection"] = b"0\n"
    state["inspection_offset"] = 0
    state["inspect_process"] = inspect_process
    state["inspecting"] = False

    def read_dispatch(fd, size):
        if fd == 12346:
            data = state["inspection"][state["inspection_offset"]:state["inspection_offset"] + size]
            state["inspection_offset"] += len(data)
            return data
        return read(fd, size)

    def spawn(command, **options):
        state["inspecting"] = "inspect" in command
        return inspect_process if state["inspecting"] else process

    selector.select.side_effect = lambda timeout: (
        [object()] if state["inspecting"] or state["ready"] else []
    )
    monkeypatch.setattr("mas.execution.os", SimpleNamespace(read=read_dispatch, walk=os.walk))
    state["run"] = Mock(return_value=subprocess.CompletedProcess([], 0))
    state["popen"] = Mock(side_effect=spawn)
    state["process"] = process
    monkeypatch.setattr("mas.execution.subprocess", SimpleNamespace(
        run=state["run"], Popen=state["popen"], DEVNULL=subprocess.DEVNULL,
        PIPE=subprocess.PIPE, STDOUT=subprocess.STDOUT, TimeoutExpired=subprocess.TimeoutExpired,
    ))
    return state


def executor(approvals):
    return DockerExecutor(approvals, docker_binary="/trusted/docker")


def test_exact_docker_commands_and_staged_copy(request_spec, backend, monkeypatch):
    request_spec = replace(request_spec, cwd="nested", argv=("/usr/bin/tool", "a b", ";literal"))
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    monkeypatch.setenv("DOCKER_HOST", "tcp://untrusted:2375")
    monkeypatch.setenv("HOST_PRIVATE_VALUE", "must-not-propagate")
    staged_paths = []

    def control(command, **options):
        if "create" in command:
            mount = command[command.index("--mount") + 1]
            staged = Path(mount.split("src=", 1)[1].split(",", 1)[0])
            staged_paths.append(staged)
            assert staged != request_spec.input_root
            assert (staged / "input.txt").read_bytes() == b"approved input"
            assert sorted(p.name for p in staged.iterdir()) == ["input.txt", "nested"]
            assert (staged / "input.txt").stat().st_mode & 0o777 == 0o444
            assert (staged / "nested").is_dir()
            assert list((staged.parent / "docker-config").iterdir()) == []
        return subprocess.CompletedProcess(command, 0)

    backend["run"].side_effect = control
    result = executor(approvals).execute(request_spec, ticket)
    assert (result.returncode, result.output, result.stop_reason) == (0, b"result", "exited")
    create, cleanup = backend["run"].call_args_list
    command = create.args[0]
    name = command[command.index("--name") + 1]
    private = staged_paths[0].parent
    base = ["/trusted/docker", "--config", str(private / "docker-config"),
            "--host", "unix:///var/run/docker.sock"]
    assert command == base + [
        "create", "--name", name, "--pull", "never", "--network", "none",
        "--user", "65534:65534", "--read-only", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges:true", "--pids-limit", "64",
        "--cpus", "1.000", "--memory", "134217728", "--memory-swap", "134217728",
        "--restart", "no", "--log-driver", "none", "--no-healthcheck", "--mount",
        f"type=bind,src={staged_paths[0]},dst=/work,readonly,bind-propagation=rprivate",
        "--workdir", "/work/nested", "--entrypoint", "/usr/bin/tool", IMAGE, "a b", ";literal",
    ]
    assert backend["popen"].call_args_list[0].args[0] == base + [
        "image", "inspect", "--format", "{{len .Config.Volumes}}", IMAGE,
    ]
    assert backend["popen"].call_args.args[0] == base + ["start", "--attach", name]
    assert cleanup.args[0] == base + ["rm", "--force", "--volumes", name]
    for call in (create, cleanup, backend["popen"].call_args):
        assert call.kwargs["shell"] is False
        assert call.kwargs["stdin"] == subprocess.DEVNULL
        assert call.kwargs["close_fds"] is True
        assert call.kwargs["cwd"] == str(private)
        assert call.kwargs["env"] == {
            "PATH": "/usr/bin:/bin", "HOME": str(private / "docker-config"), "LANG": "C",
        }
    assert not private.exists()
    with pytest.raises(ApprovalDenied, match="已消费"):
        executor(approvals).execute(request_spec, ticket)


@pytest.mark.parametrize("ticket", [None, True, {"approved": True}, "approved", Approval()])
def test_model_cannot_forge_approval(request_spec, backend, ticket):
    with pytest.raises(ApprovalDenied):
        executor(HostApprovals()).execute(request_spec, ticket)
    backend["run"].assert_not_called()
    backend["popen"].assert_not_called()


def test_approval_is_bound_to_host_instance(request_spec, backend):
    ticket = HostApprovals().approve(request_spec)
    with pytest.raises(ApprovalDenied):
        executor(HostApprovals()).execute(request_spec, ticket)
    backend["run"].assert_not_called()


@pytest.mark.parametrize("field,value", [
    ("run_id", "run-2"), ("task_id", "task-2"), ("argv", ("/bin/false",)),
    ("argv", ("/usr/bin/python3", "changed")), ("image", "example/task@sha256:" + "b" * 64),
    ("cwd", "other"), ("inputs", ()),
    ("limits", ResourceLimits(timeout_seconds=1)),
    ("limits", ResourceLimits(cpu_millis=500)),
    ("limits", ResourceLimits(memory_bytes=64 * 1024 * 1024)),
    ("limits", ResourceLimits(pids=16)),
    ("limits", ResourceLimits(output_bytes=4)),
    ("limits", ResourceLimits(input_bytes=20)),
])
def test_changed_request_burns_approval(request_spec, backend, field, value):
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    with pytest.raises(ApprovalDenied, match="参数变化"):
        executor(approvals).execute(replace(request_spec, **{field: value}), ticket)
    with pytest.raises(ApprovalDenied, match="已消费"):
        executor(approvals).execute(request_spec, ticket)
    backend["run"].assert_not_called()


def test_changed_root_is_denied(request_spec, backend, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    (other / "input.txt").write_bytes(b"approved input")
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    with pytest.raises(ApprovalDenied):
        executor(approvals).execute(replace(request_spec, input_root=other), ticket)
    backend["run"].assert_not_called()


@pytest.mark.parametrize("mutation", ["change", "delete", "symlink", "hardlink", "fifo", "directory"])
def test_changed_snapshot_is_denied(request_spec, backend, mutation):
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    target = request_spec.input_root / "input.txt"
    target.unlink()
    if mutation == "change":
        target.write_bytes(b"different data")
    elif mutation == "symlink":
        target.symlink_to("missing")
    elif mutation == "hardlink":
        other = request_spec.input_root / "other.txt"
        other.write_bytes(b"approved input")
        os.link(other, target)
    elif mutation == "fifo":
        os.mkfifo(target)
    elif mutation == "directory":
        target.mkdir()
    with pytest.raises(ApprovalDenied):
        executor(approvals).execute(request_spec, ticket)
    with pytest.raises(ApprovalDenied):
        approvals.consume(ticket, request_spec)
    backend["run"].assert_not_called()


def test_expiry_before_or_during_snapshot(request_spec, backend, monkeypatch):
    clock = Mock(return_value=10)
    monkeypatch.setattr("mas.approval.time.monotonic", clock)
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec, ttl_seconds=1)
    clock.return_value = 11
    with pytest.raises(ApprovalDenied, match="过期"):
        executor(approvals).execute(request_spec, ticket)
    clock.return_value = 20
    ticket = approvals.approve(request_spec, ttl_seconds=1)
    clock.side_effect = [20.5, 21]
    with pytest.raises(ApprovalDenied, match="过期"):
        executor(approvals).execute(request_spec, ticket)
    backend["run"].assert_not_called()


def test_concurrent_consumption_has_one_winner(request_spec):
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)

    def consume(_):
        try:
            approvals.consume(ticket, request_spec)
            return True
        except ApprovalDenied:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(consume, range(2))) == [False, True]


@pytest.mark.parametrize("path", ["/etc/passwd", "../x", "a/../b", "a//b", "a/./b",
                                  "a\\b", "C:x", "", "x\x00", ".env", ".env.local",
                                  ".ssh/id_rsa", "cert.pem", ".git/config", "x.key"])
def test_unsafe_input_paths_are_rejected(request_spec, path):
    with pytest.raises(ApprovalDenied):
        replace(request_spec, inputs=(path,))


@pytest.mark.parametrize("image", ["python:latest", "python@sha256:abc", "sha256:" + "a" * 64,
                                   "python@sha256:" + "A" * 64, "--privileged"])
def test_unpinned_images_are_rejected(request_spec, image):
    with pytest.raises(ApprovalDenied):
        replace(request_spec, image=image)


@pytest.mark.parametrize("field", ["timeout_seconds", "cpu_millis", "memory_bytes", "pids",
                                   "output_bytes", "input_bytes"])
@pytest.mark.parametrize("value", [0, -1, True, 1.5, float("inf"), 2**40])
def test_invalid_resource_limits(field, value):
    with pytest.raises(ApprovalDenied):
        ResourceLimits(**{field: value})


def test_input_size_bound(request_spec):
    with pytest.raises(ApprovalDenied, match="上限"):
        HostApprovals().approve(replace(request_spec, limits=ResourceLimits(input_bytes=3)))


def test_directory_symlinks_and_root_symlinks_are_denied(request_spec):
    root = request_spec.input_root
    (root / "alias").symlink_to(root, target_is_directory=True)
    for changed in (replace(request_spec, inputs=("alias/input.txt",)),
                    replace(request_spec, input_root=root / "alias")):
        with pytest.raises(ApprovalDenied):
            HostApprovals().approve(changed)


@pytest.mark.parametrize("data,reason", [(b"1234", "exited"), (b"12345", "output_limit"),
                                        (b"x" * 100_000, "output_limit")])
def test_output_is_bounded_during_read(request_spec, backend, data, reason):
    request_spec = replace(request_spec, limits=ResourceLimits(output_bytes=4))
    backend["data"] = data
    backend["process"].poll.return_value = None
    approvals = HostApprovals()
    result = executor(approvals).execute(request_spec, approvals.approve(request_spec))
    assert result.output == data[:4]
    assert result.stop_reason == reason
    assert max(backend["reads"]) <= 5
    assert backend["run"].call_args.args[0][-4:-1] == ["rm", "--force", "--volumes"]
    backend["process"].kill.assert_called_once()
    backend["process"].stdout.close.assert_called_once()


@pytest.mark.parametrize("at_eof", [False, True])
def test_timeout_kills_client_and_explicitly_destroys_container(request_spec, backend, at_eof):
    backend["ready"] = at_eof
    backend["process"].poll.return_value = None
    if at_eof:
        backend["process"].wait.side_effect = [subprocess.TimeoutExpired("start", 30), 0]
    approvals = HostApprovals()
    result = executor(approvals).execute(request_spec, approvals.approve(request_spec))
    assert result.stop_reason == "timeout" and result.returncode == -1
    backend["process"].kill.assert_called_once()
    assert backend["run"].call_args.args[0][-4:-1] == ["rm", "--force", "--volumes"]


@pytest.mark.parametrize("failure", [FileNotFoundError("docker"),
                                     subprocess.TimeoutExpired("create", 10),
                                     subprocess.CompletedProcess([], 125)])
def test_backend_failure_has_no_host_fallback(request_spec, backend, failure):
    backend["run"].side_effect = [failure, subprocess.CompletedProcess([], 0)]
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    with pytest.raises(ExecutionError):
        executor(approvals).execute(request_spec, ticket)
    assert backend["popen"].call_count == 1
    assert "inspect" in backend["popen"].call_args.args[0]
    assert backend["run"].call_count == 2
    with pytest.raises(ApprovalDenied):
        executor(approvals).execute(request_spec, ticket)


def test_start_failure_still_destroys_container(request_spec, backend):
    backend["popen"].side_effect = [backend["inspect_process"], OSError("backend lost")]
    approvals = HostApprovals()
    with pytest.raises(ExecutionError, match="启动失败"):
        executor(approvals).execute(request_spec, approvals.approve(request_spec))
    assert backend["run"].call_args.args[0][-4:-1] == ["rm", "--force", "--volumes"]


@pytest.mark.parametrize("failure", [subprocess.CompletedProcess([], 1),
                                     subprocess.TimeoutExpired("rm", 10), OSError("lost")])
def test_cleanup_failure_is_never_reported_as_success(request_spec, backend, failure):
    backend["run"].side_effect = [subprocess.CompletedProcess([], 0), failure]
    approvals = HostApprovals()
    with pytest.raises(ExecutionError, match="无法确认容器销毁：mas-"):
        executor(approvals).execute(request_spec, approvals.approve(request_spec))


def test_nonzero_exit_is_preserved(request_spec, backend):
    backend["process"].wait.return_value = 7
    approvals = HostApprovals()
    result = executor(approvals).execute(request_spec, approvals.approve(request_spec))
    assert result.returncode == 7


@pytest.mark.parametrize("inspection", [b"1\n", b"", b"malformed", b"x" * 1000])
def test_image_volumes_or_invalid_inspection_fail_closed(request_spec, backend, inspection):
    backend["inspection"] = inspection
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    with pytest.raises(ExecutionError, match="镜像不可用"):
        executor(approvals).execute(request_spec, ticket)
    backend["run"].assert_not_called()
    assert backend["popen"].call_count == 1
    with pytest.raises(ApprovalDenied):
        approvals.consume(ticket, request_spec)


def test_missing_daemon_during_inspection_is_denied(request_spec, backend):
    backend["popen"].side_effect = FileNotFoundError("docker unavailable")
    approvals = HostApprovals()
    with pytest.raises(ExecutionError):
        executor(approvals).execute(request_spec, approvals.approve(request_spec))
    backend["run"].assert_not_called()


def test_snapshot_bytes_not_source_are_staged(request_spec, backend, monkeypatch):
    approvals = HostApprovals()
    ticket = approvals.approve(request_spec)
    consume = approvals.consume

    def consume_then_change(approval, request):
        snapshot = consume(approval, request)
        (request.input_root / "input.txt").write_bytes(b"changed after validation")
        return snapshot

    monkeypatch.setattr(approvals, "consume", consume_then_change)

    def check_copy(command, **options):
        if "create" in command:
            mount = command[command.index("--mount") + 1]
            staged = Path(mount.split("src=", 1)[1].split(",", 1)[0])
            assert (staged / "input.txt").read_bytes() == b"approved input"
        return subprocess.CompletedProcess(command, 0)

    backend["run"].side_effect = check_copy
    executor(approvals).execute(request_spec, ticket)


def test_input_read_race_is_rejected(request_spec, monkeypatch):
    actual = os.fstat
    count = 0

    def changed(fd):
        nonlocal count
        info = actual(fd)
        count += 1
        if count == 2:
            return SimpleNamespace(st_mtime_ns=info.st_mtime_ns + 1,
                                   st_ctime_ns=info.st_ctime_ns, st_size=info.st_size)
        return info

    monkeypatch.setattr("mas.approval.os.fstat", changed)
    with pytest.raises(ApprovalDenied, match="读取期间变化"):
        HostApprovals().approve(request_spec)


@pytest.mark.parametrize("endpoint", ["tcp://host:2375", "ssh://host", "unix:///a/../b"])
def test_remote_or_unsafe_backend_is_rejected(endpoint):
    with pytest.raises(ValueError):
        DockerExecutor(HostApprovals(), docker_binary="/trusted/docker", endpoint=endpoint)


def test_fs_interface_does_not_expose_execution(request_spec):
    from mas.tools.fs import FS_TOOL_SCHEMAS, FileTools

    assert {schema["function"]["name"] for schema in FS_TOOL_SCHEMAS} == {
        "fs_read", "fs_write", "fs_list",
    }
    tools = FileTools(request_spec.input_root)
    for name in ("shell", "execute", "approve"):
        assert not tools.call(name, "{}").ok
