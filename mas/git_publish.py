"""Git export publisher for trusted hosts, requiring approval for each invocation.

The host must ensure root is a private agent workspace, export_root and its parents are
trusted, and git_binary is a trusted absolute path; these settings must not come from the
model. Reject symlinks at every component; immediate working directories must be owned by
the current user and not writable by the group or others. This module does not protect
against malicious same-UID processes, malicious approval callbacks, or disclosure through
file contents; the approver must still review the selected content. SHA-256 binds the byte
snapshot read, not new source-file contents written after approval.

export_root may already exist or be absent under an existing trusted parent. Only literal
True approval allows directory creation or Git invocation. After each approval, create a
fresh random directory within it. repo contains only explicit snapshots and new Git metadata;
home/hooks/template are isolated control directories. Preserve failed exports for host review;
return values and exceptions expose neither local paths nor stderr.

Authentication is unconfigured by default; real GitHub pushes without credentials are expected
to fail. The host may explicitly supply credential_helper (an absolute path to a trusted,
executable regular gh file, with no symlinks) and optionally gh_config_dir (an existing absolute
directory owned by the current user and not writable by other users). Both and their parents
must be host-managed and outside the model workspace and export tree; configuration is not
discovered through PATH, the environment, or model parameters. The host CLI should explicitly
enable this through --gh-binary / --gh-config-dir. This module validates metadata only; it reads
neither tokens nor gh configuration contents. Only Git invokes gh to read configuration.
The parent HOME, tokens, proxies, and full environment are not inherited; without a configuration
directory, gh can use only the isolated HOME. Credentials are used only for the fixed github.com
HTTPS endpoint; HTTP redirects are forbidden. Commit signing is not explicitly disabled;
isolated configuration does not inherit host Git policy, and signing failures are not retried
with signing disabled. push_completed means only that Git push exited with code 0, not that
GitHub state was independently verified. Calls return ok/code; nonzero Git exits additionally
return stage/returncode. There is no automatic cleanup, retry, force-push, or source repository modification.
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
    """Open each component without following links; do not resolve before opening, which would silently follow links."""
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
    """Check only host-configured paths and metadata; do not open credential files or execute gh."""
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
    """Configuration comes only from the host; approve receives an independent request dictionary, not references to execution parameters."""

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
            except Exception:  # noqa: BLE001 Host approval callbacks may raise arbitrary exceptions; deny publication without exposing raw exception text.
                return {"ok": False, "code": "approval_error"}
            if approved is not True:
                return {"ok": False, "code": "denied"}

            # Revalidate host configuration after approval; ignore credential settings injected into the approval dictionary.
            _credentials(helper, config_dir)
            # Fail closed if a directory was replaced during approval; do not reread or reinterpret the approval dictionary.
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
        # Do not copy os.environ; PATH is also a fixed system path, not an inherited, injectable helper search path.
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
            # Restrict the remote to github.com and forbid redirects; clear all helpers before setting the sole entry point.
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
