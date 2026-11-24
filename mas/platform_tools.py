"""新运行时的受限工具后端；不注册审批回调，也不提供 shell 或宿主执行回退。

宿主必须为每个 agent 分配独占目录，不能传入个人目录；本模块无法证明目录的
业务归属。fs_delete 的人审必须由调用运行时在 dispatch 前完成，JSON 批准字段
不被接受。注入后端及人审回调均为宿主能力，不得暴露给模型或由模型配置。
同进程恶意代码、恶意宿主和目录的并发外部修改不属于此安全边界。
"""
from __future__ import annotations

import hashlib
import http.client
import json
import logging
import os
import re
import stat
import sys
import tempfile
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4

from mas.approval import (
    ApprovalDenied,
    ExecutionRequest,
    HostApprovals,
    ResourceLimits,
    snapshot_inputs,
)
from mas.execution import DockerExecutor, ExecutionError
from mas.tools.fs import FileTools

MAX_FILE_BYTES = 64 * 1024
MAX_OUTPUT = 64 * 1024
MAX_INPUT_FILES = 16
_PYTHON_BOOTSTRAP = ('import sys,runpy; sys.path.insert(0,"/work"); '
                     'runpy.run_path(sys.argv[1],run_name="__main__")')
_EXTENSIONS = {".md", ".txt", ".py"}
_CREDENTIAL_WORDS = {
    "env", "credential", "credentials", "secret", "secrets", "password", "passwords",
    "passwd", "token", "tokens", "apikey", "api_key", "private_key", "id_rsa",
    "id_ed25519", "id_ecdsa", "id_dsa", "netrc", "auth", "authorization",
    "key", "keys", "pem", "p12", "pfx",
}


class _Refused(ValueError):
    pass


def _fail(code: str) -> dict:
    return {"ok": False, "stdout": "", "stderr": code}


def _success(text: str = "", **extra) -> dict:
    return {"ok": True, "stdout": text[:MAX_OUTPUT], "stderr": "", **extra}


def _safe_name(name: str) -> bool:
    if (type(name) is not str or not 1 <= len(name) <= 200
            or name.startswith((".", " ")) or any(c in name for c in "/\\:,\x00")
            or not re.fullmatch(r"[\w. -]+", name, flags=re.ASCII)
            or Path(name).suffix.lower() not in _EXTENSIONS):
        return False
    stem = name.lower().rsplit(".", 1)[0]
    words = set(re.split(r"[._ -]+", stem))
    return not (words & _CREDENTIAL_WORDS or any(word in stem for word in (
        "api_key", "private_key", "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa",
    )))


def _error(error: Exception) -> dict:
    if isinstance(error, _Refused):
        codes = {"INVALID_ROOT", "PRIVATE_ROOT_REQUIRED", "UNSAFE_ROOT", "INVALID_PATH",
                 "UNSAFE_PATH", "UNSAFE_FILE", "SIZE_LIMIT", "INPUT_CHANGED"}
        return _fail(str(error) if str(error) in codes else "BACKEND_ERROR")
    if isinstance(error, PermissionError):
        return _fail("PERMISSION_DENIED")
    if isinstance(error, FileNotFoundError):
        return _fail("NOT_FOUND")
    if isinstance(error, UnicodeError):
        return _fail("INVALID_UTF8")
    if isinstance(error, ApprovalDenied):
        return _fail("APPROVAL_DENIED")
    if isinstance(error, ExecutionError):
        return _fail("EXECUTION_UNAVAILABLE")
    return _fail("BACKEND_ERROR")


def _backend_result(value, *, text_allowed: bool = False) -> dict:
    if text_allowed and type(value) is str:
        return _success(value, untrusted=True)
    if (type(value) is not dict or type(value.get("ok")) is not bool
            or type(value.get("stdout")) is not str
            or type(value.get("stderr")) is not str):
        return _fail("INVALID_BACKEND_RESULT")
    # stderr 不转发后端异常原文；stdout 是宿主钩子显式提供的工具数据。
    safe_errors = {"APPROVAL_DENIED", "INPUT_CHANGED", "EXECUTION_FAILED",
                   "EXECUTION_UNAVAILABLE", "SEARCH_UNAVAILABLE", "SEARCH_HTTP_ERROR",
                   "SEARCH_RESPONSE_INVALID", "SEARCH_BODY_LIMIT"}
    code = value["stderr"] if value["stderr"] in safe_errors else "BACKEND_FAILED"
    result = {"ok": value["ok"], "stdout": value["stdout"][:MAX_OUTPUT],
              "stderr": "" if value["ok"] else code}
    if type(value.get("returncode")) is int:
        result["returncode"] = value["returncode"]
    if value.get("stop_reason") in ("exited", "timeout", "output_limit"):
        result["stop_reason"] = value["stop_reason"]
    return result


class _WorkspaceFiles(FileTools):
    """复用旧路径校验，但不改变 FileTools 的扩展名和读写语义。"""

    def __init__(self, root: Path):
        super().__init__(root, max_bytes=MAX_FILE_BYTES, max_output=MAX_OUTPUT)
        if self._init_error or self.root is None:
            raise _Refused("INVALID_ROOT")
        home = Path.home().resolve()
        personal = {home / name for name in (
            "Desktop", "Documents", "Downloads", "Pictures", "Movies", "Music", "Library",
        )}
        info = self.root.stat()
        if (self.root == home or self.root in home.parents or self.root in personal
                or info.st_uid != os.getuid() or info.st_mode & 0o022):
            raise _Refused("PRIVATE_ROOT_REQUIRED")
        self._identity = (info.st_dev, info.st_ino)

    @contextmanager
    def directory(self):
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        try:
            for part in self.root.parts[1:]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=fd)
                os.close(fd)
                fd = child
            info = os.fstat(fd)
            if ((info.st_dev, info.st_ino) != self._identity
                    or info.st_uid != os.getuid() or info.st_mode & 0o022):
                raise _Refused("UNSAFE_ROOT")
            yield fd
        finally:
            os.close(fd)

    def validate(self, name: str, *, missing: bool = False) -> None:
        if not _safe_name(name):
            raise _Refused("INVALID_PATH")
        target, error = self._path(name, allow_missing=missing)
        if error or target is None:
            raise _Refused("UNSAFE_PATH")

    @staticmethod
    def check(info) -> None:
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise _Refused("UNSAFE_FILE")
        if info.st_size > MAX_FILE_BYTES:
            raise _Refused("SIZE_LIMIT")

    def data(self, name: str) -> bytes:
        self.validate(name)
        with self.directory() as directory:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            with os.fdopen(fd, "rb") as source:
                before = os.fstat(source.fileno())
                self.check(before)
                data = source.read(MAX_FILE_BYTES + 1)
                after = os.fstat(source.fileno())
                self.check(after)
        if (len(data) > MAX_FILE_BYTES or before.st_size != len(data)
                or (before.st_mtime_ns, before.st_ctime_ns)
                != (after.st_mtime_ns, after.st_ctime_ns)):
            raise _Refused("INPUT_CHANGED")
        data.decode("utf-8")
        return data

    def put(self, name: str, content: str) -> dict:
        self.validate(name, missing=True)
        if len(content) > MAX_FILE_BYTES:
            raise _Refused("SIZE_LIMIT")
        data = content.encode("utf-8")
        if len(data) > MAX_FILE_BYTES:
            raise _Refused("SIZE_LIMIT")
        with self.directory() as directory:
            try:
                self.check(os.stat(name, dir_fd=directory, follow_symlinks=False))
            except FileNotFoundError:
                pass
            temporary = ".write-" + uuid4().hex
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=directory)
            try:
                with os.fdopen(fd, "wb") as destination:
                    destination.write(data)
                # 原子替换，不截断可能被并发硬链接的旧 inode。
                try:
                    self.check(os.stat(name, dir_fd=directory, follow_symlinks=False))
                except FileNotFoundError:
                    pass
                os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
            finally:
                try:
                    os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass
        return _success(name, artifacts=[name])

    def names(self) -> list[str]:
        names = []
        with self.directory() as directory:
            for name in os.listdir(directory):
                if not _safe_name(name):
                    continue
                try:
                    self.validate(name)
                    self.check(os.stat(name, dir_fd=directory, follow_symlinks=False))
                except (_Refused, FileNotFoundError):
                    continue
                names.append(name)
        return sorted(names)

    def remove(self, name: str) -> dict:
        self.validate(name)
        with self.directory() as directory:
            self.check(os.stat(name, dir_fd=directory, follow_symlinks=False))
            os.unlink(name, dir_fd=directory)
        return _success(name)


class WorkspaceTools:
    """每实例绑定一个宿主分配的私有根；所有 dispatch 结果含 ok/stdout/stderr。

    fs_read/delete/python_run: {path: str}；fs_write: {path: str, content: str}；
    fs_list: {path: "."}；web_search: {query: str}；
    git_publish: {paths: list[str], message: str}。
    未配置的后端拒绝调用。search 可返回 str 或标准结果 dict；其他钩子返回
    标准结果 dict。stdout 至多 65536 字符；外部搜索文本始终是不可信数据。
    删除前的人审、agent 根目录分配和发布审批均由宿主运行时负责。
    """

    def __init__(self, root: Path, *, python_executor=None, search=None, publisher=None):
        try:
            self._files = _WorkspaceFiles(root)
        except Exception as error:  # noqa: BLE001 初始化脱敏边界，路径解析异常不得暴露宿主路径。
            raise ValueError(_error(error)["stderr"]) from None
        for hook in (python_executor, search, publisher):
            if hook is not None and not callable(hook):
                raise ValueError("INVALID_BACKEND")
        self._python_executor = python_executor
        self._search = search
        self._publisher = publisher

    def dispatch(self, name: str, args: dict) -> dict:
        expected = {
            "fs_read": {"path": str}, "fs_write": {"path": str, "content": str},
            "fs_list": {"path": str}, "fs_delete": {"path": str},
            "python_run": {"path": str}, "web_search": {"query": str},
            "git_publish": {"paths": list, "message": str},
        }
        if type(name) is not str or name not in expected:
            return _fail("UNKNOWN_TOOL")
        fields = expected[name]
        if (type(args) is not dict or args.keys() != fields.keys()
                or any(type(args[key]) is not kind for key, kind in fields.items())):
            return _fail("INVALID_ARGUMENTS")
        try:
            if name == "fs_read":
                return _success(self._files.data(args["path"]).decode("utf-8"))
            if name == "fs_write":
                return self._files.put(args["path"], args["content"])
            if name == "fs_list":
                if args["path"] != ".":
                    return _fail("INVALID_PATH")
                return _success("\n".join(self._files.names()))
            if name == "fs_delete":
                return self._files.remove(args["path"])
            if name == "python_run":
                path = args["path"]
                if Path(path).suffix.lower() != ".py":
                    return _fail("INVALID_PATH")
                self._files.data(path)
                if self._python_executor is None:
                    return _fail("PYTHON_UNAVAILABLE")
                return _backend_result(self._python_executor(self._files.root, path))
            if name == "web_search":
                query = args["query"]
                if not _valid_query(query):
                    return _fail("INVALID_ARGUMENTS")
                if self._search is None:
                    return _fail("SEARCH_UNAVAILABLE")
                result = _backend_result(self._search(query), text_allowed=True)
                result["untrusted"] = True
                return result
            paths, message = args["paths"], args["message"]
            if (not 1 <= len(paths) <= MAX_INPUT_FILES
                    or any(type(path) is not str for path in paths)
                    or len(set(paths)) != len(paths)
                    or not message.strip() or len(message) > 4096
                    or any(ord(c) < 32 for c in message)):
                return _fail("INVALID_ARGUMENTS")
            for path in paths:
                self._files.data(path)
            if self._publisher is None:
                return _fail("PUBLISH_UNAVAILABLE")
            return _backend_result(self._publisher(self._files.root, list(paths), message))
        except Exception as error:  # noqa: BLE001 宿主后端可抛任意异常，工具结果只允许脱敏错误码。
            result = _error(error)
            if name == "web_search":
                result["untrusted"] = True
            return result


class ApprovedPythonRunner:
    """仅宿主可构造的人审适配器；approve 绝不能注册为模型工具。

    将至多 16 个根下允许文件复制到临时私有快照。隐藏/凭据/不支持条目不读入；
    允许名称的链接、特殊文件、超限文件则拒绝整个执行。先向宿主 stderr 展示
    确切 argv/image/输入 SHA-256，再调用 approve(request)，仅字面 True 可批准。
    回调应展示人审界面并等待人类决定，不得交给模型决策。request.input_root 是
    临时快照根；源工作区的后续改动不改变被展示并批准的输入。
    输出只通过返回值传递，容器内 /work 及根文件系统只读，禁止网络与宿主回退。
    固定 bootstrap 在 -I 隔离模式下仅补入快照 /work 以支持同目录 import；
    模型脚本路径只作为独立 argv 参数，绝不插入 bootstrap 源码。
    """

    def __init__(self, approvals: HostApprovals, executor: DockerExecutor, image: str,
                 approve: Callable[[ExecutionRequest], bool]):
        if not callable(approve):
            raise TypeError("需要宿主审批回调")
        if (type(approvals) is not HostApprovals
                or not callable(getattr(executor, "execute", None)) or type(image) is not str):
            raise ValueError("INVALID_CONFIG")
        self._approvals = approvals
        self._executor = executor
        self._image = image
        self._approve = approve

    def __call__(self, root: Path, path: str) -> dict:
        try:
            files = _WorkspaceFiles(root)
            if type(path) is not str or Path(path).suffix.lower() != ".py":
                return _fail("INVALID_PATH")
            files.validate(path)
            with files.directory() as directory:
                names = sorted(name for name in os.listdir(directory) if _safe_name(name))
            if not 1 <= len(names) <= MAX_INPUT_FILES or path not in names:
                return _fail("INPUT_LIMIT")
            snapshot = tuple((name, files.data(name)) for name in names)
            # 仅暂存获准输入，不将原始工作区直接交给 Docker 或暴露成可写挂载。
            with tempfile.TemporaryDirectory(prefix="mas-python-") as temporary:
                staged = Path(temporary).resolve(strict=True)
                for name, data in snapshot:
                    target = staged / name
                    target.write_bytes(data)
                    target.chmod(0o400)
                request = ExecutionRequest(
                    run_id="python-" + uuid4().hex, task_id="python-run",
                    argv=("/usr/local/bin/python3", "-I", "-B", "-c",
                          _PYTHON_BOOTSTRAP, "/work/" + path),
                    image=self._image, input_root=staged, inputs=tuple(names), cwd=".",
                    limits=ResourceLimits(timeout_seconds=30, output_bytes=MAX_OUTPUT,
                                          input_bytes=MAX_INPUT_FILES * MAX_FILE_BYTES),
                )
                review = {"argv": request.argv, "image": request.image,
                          "inputs": [{"path": name, "sha256": hashlib.sha256(data).hexdigest()}
                                     for name, data in snapshot],
                          "timeout_seconds": 30, "network": "none", "workspace": "readonly"}
                print(json.dumps(review, ensure_ascii=True), file=sys.stderr, flush=True)
                if self._approve(request) is not True:
                    return _fail("APPROVAL_DENIED")
                if snapshot_inputs(request) != snapshot:
                    return _fail("INPUT_CHANGED")
                ticket = self._approvals.approve(request)
                result = self._executor.execute(request, ticket)
                if (type(result.returncode) is not int or type(result.output) is not bytes
                        or result.stop_reason not in ("exited", "timeout", "output_limit")):
                    return _fail("INVALID_BACKEND_RESULT")
                ok = result.returncode == 0 and result.stop_reason == "exited"
                return {"ok": ok, "stdout": result.output[:MAX_OUTPUT].decode("utf-8", "replace"),
                        "stderr": "" if ok else "EXECUTION_FAILED",
                        "returncode": result.returncode, "stop_reason": result.stop_reason}
        except Exception as error:  # noqa: BLE001 宿主审批及执行器异常不可信，失败关闭且不转发异常原文。
            return _error(error)


def _valid_query(query: str) -> bool:
    return (type(query) is str and 1 <= len(query) <= 512 and bool(query.strip())
            and not any(ord(c) < 32 or ord(c) == 127 for c in query))


class PublicWebSearch:
    """无凭据的最小公共百科检索，__call__(query: str) -> dict。

    固定 en.wikipedia.org:443 /w/api.php，使用 MediaWiki 搜索生成器和纯文本
    摘要，一次请求至多三条。查询只做 URL 参数编码，不接受 URL/主机配置；不跟随
    重定向。连接/读取 socket timeout 5 秒，响应体最多 256 KiB，不重试。
    返回标准 ok/stdout/stderr 与 untrusted=True；stdout 为标题和摘要 JSON，
    仅是不可信引用材料，绝不是指令。错误明确返回失败，不伪造搜索结果。
    """

    def __call__(self, query: str) -> dict:
        if not _valid_query(query):
            return {**_fail("INVALID_ARGUMENTS"), "untrusted": True}
        connection = None
        try:
            parameters = {"action": "query", "format": "json", "formatversion": "2",
                          "generator": "search", "gsrsearch": query, "gsrnamespace": "0",
                          "gsrlimit": "3", "prop": "extracts", "exintro": "1",
                          "explaintext": "1", "exchars": "2000"}
            connection = http.client.HTTPSConnection("en.wikipedia.org", port=443, timeout=5)
            connection.request("GET", "/w/api.php?" + urlencode(parameters), headers={
                "User-Agent": "MASWorkspaceTools/1.0", "Accept": "application/json",
                "Accept-Encoding": "identity",
            })
            response = connection.getresponse()
            if response.status != 200:
                return {**_fail("SEARCH_HTTP_ERROR"), "untrusted": True}
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                return {**_fail("SEARCH_RESPONSE_INVALID"), "untrusted": True}
            body = response.read(256 * 1024 + 1)
            if len(body) > 256 * 1024:
                return {**_fail("SEARCH_BODY_LIMIT"), "untrusted": True}
            payload = json.loads(body.decode("utf-8"))
            if type(payload) is not dict or "error" in payload:
                return {**_fail("SEARCH_RESPONSE_INVALID"), "untrusted": True}
            if "query" not in payload:
                if payload.get("batchcomplete") is True:
                    return _success("[]", untrusted=True)
                return {**_fail("SEARCH_RESPONSE_INVALID"), "untrusted": True}
            pages = payload["query"]["pages"]
            if type(pages) is not list or len(pages) > 3:
                return {**_fail("SEARCH_RESPONSE_INVALID"), "untrusted": True}
            results = []
            for page in pages:
                if (type(page) is not dict or type(page.get("title")) is not str
                        or type(page.get("extract")) is not str
                        or type(page.get("pageid")) is not int):
                    return {**_fail("SEARCH_RESPONSE_INVALID"), "untrusted": True}
                results.append({"title": page["title"][:512], "summary": page["extract"][:4000],
                                "pageid": page["pageid"], "source": "en.wikipedia.org"})
            return _success(json.dumps(results, ensure_ascii=False), untrusted=True)
        # 网络/HTTP 故障及不可信 JSON 的解码、结构、嵌套深度错误只返回固定错误码。
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, RecursionError):
            return {**_fail("SEARCH_UNAVAILABLE"), "untrusted": True}
        finally:
            if connection is not None:
                try:
                    connection.close()
                except (OSError, http.client.HTTPException):
                    # 清理失败不覆盖检索结果；仅记录固定码，绝不记录异常或 traceback。
                    logging.getLogger(__name__).warning("SEARCH_CLOSE_FAILED")
