"""For trusted host callers only; never register approval instances or this module as model tools.

Approval is an in-process object capability, not an approved field in JSON or a security
boundary against malicious Python code in the same process. The host must review argv,
the image, and the input manifest before explicitly calling approve.
"""
from __future__ import annotations

import os
import re
import stat
import threading
import time
from dataclasses import dataclass
from pathlib import Path


class ApprovalDenied(ValueError):
    """The approval or input does not meet execution constraints."""


def _positive(value: int, maximum: int) -> None:
    if type(value) is not int or not 1 <= value <= maximum:
        raise ApprovalDenied("资源限额必须是范围内的正整数")


def _relative(path: str, *, dot: bool = False) -> tuple[str, ...]:
    if dot and path == ".":
        return ()
    if (type(path) is not str or not 1 <= len(path) <= 512
            or any(c in path for c in "\\\x00:,")
            or any(ord(c) < 32 for c in path)):
        raise ApprovalDenied("必须使用受限相对路径")
    parts = tuple(path.split("/"))
    if any(part in {"", ".", ".."} for part in parts):
        raise ApprovalDenied("禁止绝对路径或路径穿越")
    if any(part.lower().startswith(".env")
           or part.lower() in {".git", ".ssh", ".aws", ".docker", "credentials",
                               "id_rsa", "id_ed25519"}
           or part.lower().endswith((".pem", ".key", ".p12", ".pfx")) for part in parts):
        raise ApprovalDenied("禁止凭据或仓库元数据路径")
    return parts


@dataclass(frozen=True)
class ResourceLimits:
    timeout_seconds: int = 30
    cpu_millis: int = 1000
    memory_bytes: int = 128 * 1024 * 1024
    pids: int = 64
    output_bytes: int = 64 * 1024
    input_bytes: int = 8 * 1024 * 1024

    def __post_init__(self) -> None:
        for value, maximum in (
            (self.timeout_seconds, 300), (self.cpu_millis, 4000),
            (self.memory_bytes, 1024 * 1024 * 1024), (self.pids, 256),
            (self.output_bytes, 1024 * 1024), (self.input_bytes, 16 * 1024 * 1024),
        ):
            _positive(value, maximum)


@dataclass(frozen=True)
class ExecutionRequest:
    run_id: str
    task_id: str
    argv: tuple[str, ...]
    image: str
    input_root: Path
    inputs: tuple[str, ...]
    cwd: str = "."
    limits: ResourceLimits = ResourceLimits()

    def __post_init__(self) -> None:
        for identity in (self.run_id, self.task_id):
            if type(identity) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", identity):
                raise ApprovalDenied("run/task 身份无效")
        if (type(self.argv) is not tuple or not 1 <= len(self.argv) <= 128
                or any(type(arg) is not str or "\x00" in arg for arg in self.argv)
                or sum(len(arg) for arg in self.argv) > 32_768
                or not self.argv[0].startswith("/") or self.argv[0] == "/"):
            raise ApprovalDenied("argv 必须有界，且首项必须是容器内绝对可执行路径")
        if (type(self.image) is not str or len(self.image) > 512
                or not re.fullmatch(r"[a-z0-9][a-z0-9./:_-]*@sha256:[0-9a-f]{64}", self.image)):
            raise ApprovalDenied("镜像必须固定为 sha256 digest")
        if (not isinstance(self.input_root, Path) or not self.input_root.is_absolute()
                or ".." in self.input_root.parts):
            raise ApprovalDenied("输入根目录必须是无穿越的绝对路径")
        if type(self.inputs) is not tuple or len(self.inputs) > 64:
            raise ApprovalDenied("最多允许 64 个显式输入文件")
        for path in self.inputs:
            _relative(path)
        if len(set(self.inputs)) != len(self.inputs):
            raise ApprovalDenied("输入文件不能重复")
        _relative(self.cwd, dot=True)
        if type(self.limits) is not ResourceLimits:
            raise ApprovalDenied("必须显式使用受限资源配置")


def _open_directory(parts: tuple[str, ...], parent: int) -> int:
    fd = os.dup(parent)
    try:
        for part in parts:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except OSError:
        os.close(fd)
        raise


def snapshot_inputs(request: ExecutionRequest) -> tuple[tuple[str, bytes], ...]:
    """Read only manifest-listed files, opening each path component without following links; do not scan directories recursively.

    The content bytes themselves form a bounded snapshot; file modes are not copied. Undeclared files never enter the container.
    """
    total = 0
    snapshot = []
    try:
        anchor = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        try:
            root = _open_directory(request.input_root.parts[1:], anchor)
        finally:
            os.close(anchor)
        try:
            for name in request.inputs:
                parts = _relative(name)
                parent = _open_directory(parts[:-1], root)
                try:
                    fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                                 dir_fd=parent)
                finally:
                    os.close(parent)
                with os.fdopen(fd, "rb") as source:
                    before = os.fstat(source.fileno())
                    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                        raise ApprovalDenied("输入必须是无硬链接的普通文件")
                    remaining = request.limits.input_bytes - total
                    if before.st_size > remaining:
                        raise ApprovalDenied("输入超出总字节上限")
                    data = source.read(remaining + 1)
                    after = os.fstat(source.fileno())
                if (len(data) > remaining or before.st_size != len(data)
                        or (before.st_mtime_ns, before.st_ctime_ns, before.st_size)
                        != (after.st_mtime_ns, after.st_ctime_ns, after.st_size)):
                    raise ApprovalDenied("输入读取期间变化或超限")
                total += len(data)
                snapshot.append((name, data))
        finally:
            os.close(root)
    except OSError as error:
        raise ApprovalDenied("输入不可用或包含不安全路径") from error
    return tuple(snapshot)


class Approval:
    """No serializable approval field; only the object identity of the issued instance is valid."""

    __slots__ = ()


class HostApprovals:
    """Held only by the host; invalid after restart, consumed under a lock, and invalidated after one attempt."""

    def __init__(self) -> None:
        self._pending: dict[Approval, tuple[ExecutionRequest, tuple, float]] = {}
        self._lock = threading.Lock()

    def approve(self, request: ExecutionRequest, *, ttl_seconds: int = 60) -> Approval:
        _positive(ttl_seconds, 300)
        if type(request) is not ExecutionRequest:
            raise ApprovalDenied("必须使用有效执行请求")
        snapshot = snapshot_inputs(request)
        approval = Approval()
        with self._lock:
            now = time.monotonic()
            self._pending = {key: value for key, value in self._pending.items() if value[2] > now}
            self._pending[approval] = (request, snapshot, now + ttl_seconds)
        return approval

    def consume(self, approval: Approval, request: ExecutionRequest) -> tuple[tuple[str, bytes], ...]:
        if type(approval) is not Approval:
            raise ApprovalDenied("需要宿主签发的审批对象")
        with self._lock:
            record = self._pending.pop(approval, None)
        if record is None:
            raise ApprovalDenied("审批未知或已消费")
        expected, snapshot, deadline = record
        if time.monotonic() >= deadline or type(request) is not ExecutionRequest or request != expected:
            raise ApprovalDenied("审批过期或执行参数变化")
        if snapshot_inputs(request) != snapshot:
            raise ApprovalDenied("输入快照变化")
        if time.monotonic() >= deadline:
            raise ApprovalDenied("审批过期")
        return snapshot
