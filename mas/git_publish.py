"""仅供受信任宿主使用的、逐次审批的 Git 导出发布器。

宿主必须保证 root 是私有 agent 工作区，export_root 及其父目录受信任，
且 git_binary 是受信任的绝对路径；不能把这些配置交给模型。逐级拒绝符号
链接，直接工作目录要求当前用户所有且不可由组或其他用户写入。本模块不
是同 UID 恶意进程、恶意审批回调或文件内容泄密的防护边界；批准者仍须审查
选定内容。SHA-256 绑定读取到的字节快照，不绑定批准后源文件的新内容。

export_root 可已存在，也可在受信任的已存在父目录下尚未创建。只有字面
True 的批准才会创建目录或调用 Git。每次批准后在其中建立新的随机目录，
repo 仅包含显式快照及新建的 Git 元数据，home/hooks/template 是隔离控制
目录。失败时保留导出供宿主审阅；返回值和异常信息不暴露本地路径或 stderr。

默认不配置鉴权，真实 GitHub 无凭据 push 预期失败。宿主可显式传入
credential_helper（可信 gh 可执行普通文件的绝对路径，不接受符号链接）及
可选 gh_config_dir（当前用户所有、不可由其他用户写入的现存绝对目录）。
两者及父目录必须由宿主管理，不能位于模型工作区或导出树内；不从 PATH、
环境或模型参数发现配置。宿主 CLI 应通过 --gh-binary / --gh-config-dir 显式
启用；本模块只校验元数据，不读取 token 或 gh 配置内容，仅由 Git 调用 gh
读取配置。不继承父 HOME、token、代理或完整环境；未提供配置目录时 gh 仅
能使用隔离 HOME。凭据仅用于固定 github.com HTTPS，禁止 HTTP 重定向。
不主动禁用提交签名；隔离配置不继承宿主 Git 策略，签名失败不降级重试。
push_completed 仅表示 Git push 进程返回 0，不代表已独立核实 GitHub 状态。
调用返回 ok/code，Git 非零退出额外返回 stage/returncode；不自动清理、
重试、强推或修改源仓库。
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets
import shlex
import stat
import subprocess
from collections.abc import Callable
from pathlib import Path

_MAX_FILES = 16
_MAX_BYTES = 64 * 1024
_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_REMOTE = re.compile(
    r"https://github\.com/[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/"
    r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}\.git"
)
_BRANCH = re.compile(r"mvp/[A-Za-z0-9_-]{1,128}")


def _absolute(path: Path) -> None:
    if (not isinstance(path, Path) or not path.is_absolute()
            or ".." in path.parts or "\x00" in str(path) or path == Path("/")):
        raise ValueError("需要无穿越的绝对目录")


def _directory(path: Path) -> int:
    """逐级 no-follow 打开；不 resolve 后再打开，以免静默跟随链接。"""
    fd = os.open("/", _DIR_FLAGS)
    try:
        for part in path.parts[1:]:
            child = os.open(part, _DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def _trusted(fd: int) -> None:
    info = os.fstat(fd)
    if info.st_uid != os.geteuid() or info.st_mode & 0o022:
        raise ValueError("目录必须属于当前用户且禁止其他用户写入")


def _credentials(helper: str | None, config_dir: Path | None) -> None:
    """只检查宿主配置的路径和元数据，不打开凭据文件或执行 gh。"""
    if helper is None:
        if config_dir is not None:
            raise ValueError("gh 配置目录需要显式指定可信 gh")
        return
    if type(helper) is not str or any(ord(c) < 32 or ord(c) == 127 for c in helper):
        raise ValueError("gh 必须是宿主提供的可信绝对路径")
    path = Path(helper)
    _absolute(path)
    fd = _directory(path.parent)
    try:
        info = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid not in (0, os.geteuid())
                or info.st_mode & 0o022
                or not os.access(path.name, os.X_OK, dir_fd=fd, follow_symlinks=False)):
            raise ValueError("gh 必须是不可由其他用户写入的可信可执行普通文件")
    finally:
        os.close(fd)
    if config_dir is not None:
        _absolute(config_dir)
        if any(ord(c) < 32 or ord(c) == 127 for c in str(config_dir)):
            raise ValueError("gh 配置目录无效")
        fd = _directory(config_dir)
        try:
            _trusted(fd)
        finally:
            os.close(fd)


def _identity(fd: int) -> tuple[int, int]:
    info = os.fstat(fd)
    return info.st_dev, info.st_ino


def _text(value: str, limit: int, *, multiline: bool = False) -> None:
    if (type(value) is not str or not value.strip()
            or len(value.encode("utf-8")) > limit
            or any((ord(c) < 32 and not (multiline and c in "\n\t"))
                   or ord(c) == 127 for c in value)):
        raise ValueError("文本参数无效")


def _snapshot(root: Path, paths: list[str]) -> tuple[tuple[str, bytes], ...]:
    if type(paths) is not list or not 1 <= len(paths) <= _MAX_FILES:
        raise ValueError("只能选择 1 至 16 个文件")
    names = tuple(paths)
    for name in names:
        if (type(name) is not str or len(name.encode("utf-8")) > 255
                or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]*\.(?:py|md|txt)", name)
                or Path(name).name != name):
            raise ValueError("仅允许非隐藏、平坦的 py/md/txt 文件名")
    if len(set(names)) != len(names):
        raise ValueError("文件不能重复")
    fd = _directory(root)
    try:
        _trusted(fd)
        snapshot = []
        for name in names:
            source_fd = os.open(
                name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
            )
            with os.fdopen(source_fd, "rb") as source:
                before = os.fstat(source.fileno())
                if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                        or before.st_size > _MAX_BYTES):
                    raise ValueError("文件类型、链接数或大小不符合限制")
                data = source.read(_MAX_BYTES + 1)
                after = os.fstat(source.fileno())
            if (len(data) > _MAX_BYTES or len(data) != before.st_size
                    or after.st_nlink != 1
                    or (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                    != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
                raise ValueError("读取期间文件变化或超限")
            snapshot.append((name, data))
        return tuple(snapshot)
    finally:
        os.close(fd)


class ApprovedGitPublisher:
    """配置只来自宿主；approve 接收独立 request 字典，不获得执行参数引用。"""

    def __init__(
        self, export_root: Path, *, remote: str, branch: str,
        author_name: str, author_email: str, approve: Callable[[dict], bool],
        git_binary: str = "/usr/bin/git", credential_helper: str | None = None,
        gh_config_dir: Path | None = None,
    ) -> None:
        _absolute(export_root)
        if type(remote) is not str or _REMOTE.fullmatch(remote) is None:
            raise ValueError("只允许严格的 GitHub HTTPS 仓库地址")
        if type(branch) is not str or _BRANCH.fullmatch(branch) is None:
            raise ValueError("只允许宿主指定的 mvp 分支")
        _text(author_name, 256)
        _text(author_email, 256)
        if (any(c in author_name for c in "<>")
                or not re.fullmatch(r"[^\s<>@]+@[^\s<>@]+", author_email)):
            raise ValueError("作者信息无效")
        if (type(git_binary) is not str or not git_binary.startswith("/")
                or ".." in Path(git_binary).parts
                or any(ord(c) < 32 or ord(c) == 127 for c in git_binary)):
            raise ValueError("Git 必须是宿主提供的可信绝对路径")
        if not callable(approve):
            raise TypeError("需要宿主审批回调")
        try:
            _credentials(credential_helper, gh_config_dir)
        except OSError:
            raise ValueError("gh 或配置目录不可用") from None
        self._settings = (export_root, remote, branch, author_name, author_email,
                          approve, git_binary, credential_helper, gh_config_dir)

    def __call__(self, root: Path, paths: list[str], message: str) -> dict:
        (export_root, remote, branch, author_name, author_email, approve, git,
         helper, config_dir) = self._settings
        parent_fd = export_fd = None
        try:
            _absolute(root)
            _text(message, 4096, multiline=True)
            for trusted_path in (Path(helper) if helper is not None else None, config_dir):
                if trusted_path is not None and any(
                    trusted_path == tree or tree in trusted_path.parents or trusted_path in tree.parents
                    for tree in (root, export_root)
                ):
                    raise ValueError("gh 及配置目录必须独立于工作区和导出树")
            _credentials(helper, config_dir)
            if root == export_root or root in export_root.parents or export_root in root.parents:
                raise ValueError("工作区和导出目录不能互相包含")
            parent_fd = _directory(export_root.parent)
            _trusted(parent_fd)
            try:
                export_fd = os.open(export_root.name, _DIR_FLAGS, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
            if export_fd is not None:
                _trusted(export_fd)
            snapshot = _snapshot(root, paths)
            request = {
                "remote": remote, "branch": branch,
                "paths": [name for name, _ in snapshot],
                "hashes": {name: hashlib.sha256(data).hexdigest() for name, data in snapshot},
                "message": message, "author_name": author_name, "author_email": author_email,
            }
            try:
                approved = approve(request)
            except Exception:  # noqa: BLE001 宿主审批回调可抛任意异常，必须拒绝发布且不暴露原文。
                return {"ok": False, "code": "approval_error"}
            if approved is not True:
                return {"ok": False, "code": "denied"}

            # 宿主配置在审批后再校验；不采纳审批字典中注入的凭据设置。
            _credentials(helper, config_dir)
            # 批准期间目录被替换时失败关闭；不复读或重新解释审批字典。
            check_fd = _directory(export_root.parent)
            try:
                _trusted(check_fd)
                if _identity(check_fd) != _identity(parent_fd):
                    raise ValueError("导出父目录已变化")
            finally:
                os.close(check_fd)
            if export_fd is None:
                os.mkdir(export_root.name, 0o700, dir_fd=parent_fd)
                export_fd = os.open(export_root.name, _DIR_FLAGS, dir_fd=parent_fd)
            else:
                check_fd = os.open(export_root.name, _DIR_FLAGS, dir_fd=parent_fd)
                try:
                    if _identity(check_fd) != _identity(export_fd):
                        raise ValueError("导出目录已变化")
                finally:
                    os.close(check_fd)
            _trusted(export_fd)
            job_name = "publish-" + secrets.token_hex(16)
            os.mkdir(job_name, 0o700, dir_fd=export_fd)
            job = export_root / job_name
            job_fd = os.open(job_name, _DIR_FLAGS, dir_fd=export_fd)
            try:
                for name in ("repo", "home", "hooks", "template"):
                    os.mkdir(name, 0o700, dir_fd=job_fd)
                repo_fd = os.open("repo", _DIR_FLAGS, dir_fd=job_fd)
                try:
                    for name, data in snapshot:
                        out_fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                         0o600, dir_fd=repo_fd)
                        with os.fdopen(out_fd, "wb") as output:
                            output.write(data)
                finally:
                    os.close(repo_fd)
            finally:
                os.close(job_fd)
            return self._publish(job, git, remote, branch, author_name, author_email,
                                 tuple(name for name, _ in snapshot), message, helper, config_dir)
        except (ValueError, UnicodeError):
            return {"ok": False, "code": "invalid_request"}
        except OSError:
            return {"ok": False, "code": "io_error"}
        finally:
            if export_fd is not None:
                os.close(export_fd)
            if parent_fd is not None:
                os.close(parent_fd)

    @staticmethod
    def _publish(job: Path, git: str, remote: str, branch: str,
                 author_name: str, author_email: str, names: tuple[str, ...], message: str,
                 helper: str | None, config_dir: Path | None) -> dict:
        # 不复制 os.environ；PATH 也是固定的系统路径，不继承可注入的 helper 搜索路径。
        env = {
            "PATH": "/usr/bin:/bin", "HOME": str(job / "home"),
            "XDG_CONFIG_HOME": str(job / "home"),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0", "GIT_ATTR_NOSYSTEM": "1",
            "GIT_LITERAL_PATHSPECS": "1", "GIT_ALLOW_PROTOCOL": "https", "LC_ALL": "C",
            "GH_HOST": "github.com", "GH_PROMPT_DISABLED": "1",
        }
        if config_dir is not None:
            env["GH_CONFIG_DIR"] = str(config_dir)
        prefix = [git, "-c", "credential.helper=", "-c", f"core.hooksPath={job / 'hooks'}",
                  "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
                  "-c", "http.followRedirects=false", "-c", "http.sslVerify=true"]
        if helper is not None:
            # 远端严格限定 github.com 且禁止重定向；先清空所有 helper 再设置唯一入口。
            prefix.extend(["-c", f"credential.helper=!{shlex.quote(helper)} auth git-credential"])
        commands = [
            ("init", ["init", f"--template={job / 'template'}", f"--initial-branch={branch}", "."]),
        ]
        for key, value in (("user.name", author_name), ("user.email", author_email),
                           ("core.hooksPath", str(job / "hooks")), ("credential.helper", ""),
                           ("core.autocrlf", "false")):
            commands.append(("config", ["config", "--local", "--replace-all", "--", key, value]))
        commands.extend([
            ("add", ["add", "--", *names]),
            ("commit", ["commit", "-m", message]),
            ("push", ["push", "--porcelain", "--", remote,
                      f"refs/heads/{branch}:refs/heads/{branch}"]),
        ])
        for stage, args in commands:
            try:
                result = subprocess.run(
                    [*prefix, *args], cwd=job / "repo", env=dict(env), shell=False,
                    timeout=30, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, check=False,
                )
            except subprocess.TimeoutExpired:
                return {"ok": False, "code": "git_timeout", "stage": stage}
            except OSError:
                return {"ok": False, "code": "git_unavailable", "stage": stage}
            if result.returncode != 0:
                return {"ok": False, "code": "git_failed", "stage": stage,
                        "returncode": result.returncode}
        return {"ok": True, "code": "push_completed"}
