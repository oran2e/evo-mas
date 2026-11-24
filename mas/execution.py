"""Host-only Docker executor; registers no Agent tools and provides no host execution fallback.

The trust boundary includes the host process, Docker CLI/daemon, and approved image. Only
local Unix sockets are supported; host environment and Docker configuration are not inherited.
The host must prepare images in advance; runtime pulls are forbidden. This module does not
defend against malicious host processes or daemons, nor guarantee protection against container escape.
"""
from __future__ import annotations

import os
import selectors
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from mas.approval import Approval, ExecutionRequest, HostApprovals


class ExecutionError(RuntimeError):
    """The backend is unavailable, the protocol failed, or container cleanup cannot be confirmed."""


@dataclass(frozen=True)
class ExecutionResult:
    returncode: int
    output: bytes
    stop_reason: str


class DockerExecutor:
    def __init__(self, approvals: HostApprovals, *, docker_binary: str,
                 endpoint: str = "unix:///var/run/docker.sock") -> None:
        if (type(approvals) is not HostApprovals or type(docker_binary) is not str
                or not docker_binary.startswith("/") or "\x00" in docker_binary):
            raise ValueError("必须由宿主提供审批实例和 Docker CLI 绝对路径")
        if (type(endpoint) is not str or not endpoint.startswith("unix:///")
                or "\x00" in endpoint or ".." in Path(endpoint[7:]).parts):
            raise ValueError("只支持宿主指定的本地 Unix Docker socket")
        self._approvals = approvals
        self._binary = docker_binary
        self._endpoint = endpoint

    @staticmethod
    def _control(command: list[str], options: dict) -> None:
        try:
            result = subprocess.run(command, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, timeout=10, check=False, **options)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ExecutionError("Docker 控制命令不可用或超时") from error
        if result.returncode != 0:
            raise ExecutionError("Docker 控制命令失败")

    @staticmethod
    def _attached(command: list[str], options: dict, *, timeout_seconds: int,
                  output_bytes: int) -> ExecutionResult:
        try:
            process = subprocess.Popen(command, stdout=subprocess.PIPE,  # timeout enforced below; noqa: robustness
                                       stderr=subprocess.STDOUT, **options)
        except OSError as error:
            raise ExecutionError("Docker 启动失败") from error
        output = bytearray()
        reason = "exited"
        deadline = time.monotonic() + timeout_seconds
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                while True:  # bounded by monotonic deadline and output cap; noqa: robustness
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        reason = "timeout"
                        break
                    if not selector.select(remaining):
                        reason = "timeout"
                        break
                    chunk = os.read(process.stdout.fileno(),
                                    min(65536, output_bytes - len(output) + 1))
                    if not chunk:
                        break
                    available = output_bytes - len(output)
                    output.extend(chunk[:available])
                    if len(chunk) > available:
                        reason = "output_limit"
                        break
            if reason == "exited":
                try:
                    code = process.wait(timeout=max(0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    reason = "timeout"
                else:
                    return ExecutionResult(code, bytes(output), reason)
            return ExecutionResult(-1, bytes(output), reason)
        finally:
            # Reap the local attached client first; the outer finally then explicitly removes the container with rm --force.
            try:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired) as error:
                raise ExecutionError("Docker 客户端回收失败") from error
            finally:
                process.stdout.close()

    def execute(self, request: ExecutionRequest, approval: Approval) -> ExecutionResult:
        snapshot = self._approvals.consume(approval, request)
        with tempfile.TemporaryDirectory(prefix="mas-exec-", dir="/tmp") as temporary:
            private = Path(temporary).resolve(strict=True)
            config = private / "docker-config"
            config.mkdir(mode=0o700)
            staged = private / "inputs"
            staged.mkdir(mode=0o755)
            for name, data in snapshot:
                target = staged / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                target.chmod(0o444)
            workdir = staged / request.cwd
            workdir.mkdir(parents=True, exist_ok=True)
            # The temporary directory contains no source permissions or links; ensure non-root containers can traverse these new directories.
            for directory, _, _ in os.walk(staged):
                Path(directory).chmod(0o755)
            base = [self._binary, "--config", str(config), "--host", self._endpoint]
            options = {
                "stdin": subprocess.DEVNULL, "shell": False, "close_fds": True,
                "cwd": str(private),
                "env": {"PATH": "/usr/bin:/bin", "HOME": str(config), "LANG": "C"},
            }
            # Image-declared VOLUMEs bypass the read-only root by creating writable anonymous volumes; reject them before create.
            inspection = self._attached(
                base + ["image", "inspect", "--format", "{{len .Config.Volumes}}", request.image],
                options, timeout_seconds=10, output_bytes=32,
            )
            if (inspection.stop_reason != "exited" or inspection.returncode != 0
                    or inspection.output.strip() != b"0"):
                raise ExecutionError("镜像不可用或声明了不允许的匿名卷")
            name = "mas-" + uuid4().hex
            limits = request.limits
            command = base + [
                "create", "--name", name, "--pull", "never",
                "--network", "none", "--user", "65534:65534", "--read-only",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                "--pids-limit", str(limits.pids),
                "--cpus", f"{limits.cpu_millis / 1000:.3f}",
                "--memory", str(limits.memory_bytes),
                "--memory-swap", str(limits.memory_bytes),
                "--restart", "no", "--log-driver", "none", "--no-healthcheck",
                "--mount", f"type=bind,src={staged},dst=/work,readonly,bind-propagation=rprivate",
                "--workdir", "/work" + ("/" + request.cwd if request.cwd != "." else ""),
                "--entrypoint", request.argv[0], request.image, *request.argv[1:],
            ]
            try:
                self._control(command, options)
                return self._attached(base + ["start", "--attach", name], options,
                                      timeout_seconds=limits.timeout_seconds,
                                      output_bytes=limits.output_bytes)
            finally:
                # A create timeout may still leave a container; every attempt requires daemon-confirmed removal.
                # Removal failure must not be treated as a normal timeout or exit.
                try:
                    self._control(base + ["rm", "--force", "--volumes", name], options)
                except ExecutionError as error:
                    raise ExecutionError(f"无法确认容器销毁：{name}") from error
