from __future__ import annotations

import fcntl
import json
import os
import re
import stat
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

MAX_RECORDS = 128
MAX_TASK_ID_LENGTH = 128
MAX_GOAL_LENGTH = 2048
MAX_LESSON_LENGTH = 4096
MAX_QUERY_LENGTH = 4096
MAX_FILE_BYTES = 4 * 1024 * 1024
# Lowercase identifiers avoid agent filename collisions on case-insensitive file systems.
_AGENT_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}", re.ASCII)
_ASCII_TERM_RE = re.compile(r"[a-z0-9_]+")
_CJK_RUN_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0003134f]+")
_RECORD_KEYS = {"task_id", "goal", "outcome", "lesson", "verified"}


def _text(value: str, name: str, maximum: int) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{name} 必须是非空文本，最多 {maximum} 个字符")
    if any(
        (ord(char) < 32 and char not in "\n\r\t") or 0xD800 <= ord(char) <= 0xDFFF
        for char in value
    ):
        raise ValueError(f"{name} 包含非法控制字符或 Unicode 代理码点")


def _validate_record(record: dict) -> None:
    if type(record) is not dict or set(record) != _RECORD_KEYS:
        raise ValueError("记忆记录字段不符合格式")
    _text(record["task_id"], "task_id（来源引用）", MAX_TASK_ID_LENGTH)
    _text(record["goal"], "goal", MAX_GOAL_LENGTH)
    _text(record["lesson"], "lesson", MAX_LESSON_LENGTH)
    if record["outcome"] not in ("success", "failure"):
        raise ValueError("outcome 必须是 success 或 failure")
    if type(record["verified"]) is not bool:
        raise ValueError("verified 必须是显式布尔值")


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 不允许重复键")
        result[key] = value
    return result


def _terms(text: str) -> set[str]:
    terms = set(_ASCII_TERM_RE.findall(text.casefold()))
    for word in _CJK_RUN_RE.findall(text):
        terms.update(word)
        terms.update(word[index:index + 2] for index in range(len(word) - 1))
    return terms


class MemoryStore:
    """Bounded experience data per agent; never execute its contents or treat them as system instructions.

    root must be in a trusted directory tree with no symlinks in any path component.
    task_id is only a required provenance reference; callers must verify provenance and explicitly
    supply verified. This class does not independently verify facts. A separate file lock serializes
    access to the same root/agent across threads and processes. Invalid input, corrupt storage,
    and unsafe paths raise ValueError rather than silently resetting data.
    """

    def __init__(self, root: Path, agent_id: str):
        if not isinstance(agent_id, str) or _AGENT_ID.fullmatch(agent_id) is None:
            raise ValueError("agent_id 必须为 1–64 位小写 ASCII 字母、数字、下划线或连字符，首位为小写字母或数字")
        root = Path(root)
        if ".." in root.parts:
            raise ValueError("root 不允许包含上级路径")
        self.root = root.absolute()
        self.agent_id = agent_id
        self._filename = f"{agent_id}.json"
        self._lockname = f".{agent_id}.lock"
        with self._root_fd(create=True) as directory:
            info = os.fstat(directory)
            self._identity = (info.st_dev, info.st_ino)
            with self._locked(directory):
                self._load(directory)

    @contextmanager
    def _root_fd(self, *, create: bool = False) -> Iterator[int]:
        # Use directory descriptors and O_NOFOLLOW at each level so resolve() cannot conceal symlinks.
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        directory = None
        try:
            directory = os.open(self.root.anchor, flags)
            for part in self.root.parts[1:]:
                if create:
                    try:
                        os.mkdir(part, mode=0o700, dir_fd=directory)
                    except FileExistsError:
                        pass
                child = os.open(part, flags, dir_fd=directory)
                os.close(directory)
                directory = child
            info = os.fstat(directory)
            if hasattr(self, "_identity") and self._identity != (info.st_dev, info.st_ino):
                raise ValueError("记忆根目录已被替换")
            yield directory
        except OSError as exc:
            raise ValueError("记忆路径或文件无法安全访问") from exc
        finally:
            if directory is not None:
                os.close(directory)

    @staticmethod
    def _check_file(info: os.stat_result) -> None:
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("记忆文件必须是无硬链接的普通文件")
        if stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError("记忆文件权限必须为 0600")
        if info.st_size > MAX_FILE_BYTES:
            raise ValueError("记忆文件超过大小上限")

    @contextmanager
    def _locked(self, directory: int) -> Iterator[None]:
        # Never replace or delete the lock file, which could make waiters and new callers lock different inodes.
        # Open independently on each call so flock also provides mutual exclusion between threads in the same process.
        flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
        try:
            descriptor = os.open(
                self._lockname, flags | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        except FileExistsError:
            self._check_file(os.stat(self._lockname, dir_fd=directory, follow_symlinks=False))
            descriptor = os.open(self._lockname, flags, dir_fd=directory)
        try:
            opened = os.fstat(descriptor)
            self._check_file(opened)
            if opened.st_uid != os.geteuid():
                raise ValueError("记忆锁文件必须属于当前用户")
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            self._check_file(os.fstat(descriptor))
            current = os.stat(self._lockname, dir_fd=directory, follow_symlinks=False)
            self._check_file(current)
            if (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino):
                raise ValueError("记忆锁文件已被替换")
            yield
        finally:
            # Closing the descriptor also releases the lock, including on exception paths.
            os.close(descriptor)

    def _load(self, directory: int) -> list[dict]:
        try:
            info = os.stat(self._filename, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return []
        self._check_file(info)
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
        descriptor = os.open(self._filename, flags, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            opened = os.fstat(stream.fileno())
            self._check_file(opened)
            if (info.st_dev, info.st_ino) != (opened.st_dev, opened.st_ino):
                raise ValueError("记忆文件在打开时被替换")
            payload = stream.read(MAX_FILE_BYTES + 1)
            self._check_file(os.fstat(stream.fileno()))
        if len(payload) > MAX_FILE_BYTES:
            raise ValueError("记忆文件超过大小上限")
        try:
            document = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object)
        except (UnicodeError, ValueError, RecursionError) as exc:
            raise ValueError("记忆 JSON 损坏") from exc
        if type(document) is not dict or set(document) != {"version", "agent_id", "records"}:
            raise ValueError("记忆文件字段不符合格式")
        if type(document["version"]) is not int or document["version"] != 1:
            raise ValueError("不支持的记忆版本")
        if document["agent_id"] != self.agent_id:
            raise ValueError("记忆文件所属 agent 不匹配")
        records = document["records"]
        if type(records) is not list or len(records) > MAX_RECORDS:
            raise ValueError("记忆记录超过上限或格式错误")
        for record in records:
            _validate_record(record)
        return records

    def _save(self, directory: int, records: list[dict]) -> None:
        payload = json.dumps(
            {"version": 1, "agent_id": self.agent_id, "records": records},
            ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        if len(payload) > MAX_FILE_BYTES:
            raise ValueError("记忆文件超过大小上限")
        temporary = f".{self.agent_id}.{uuid.uuid4().hex}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
        descriptor = os.open(temporary, flags, 0o600, dir_fd=directory)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
                written = os.fstat(stream.fileno())
                self._check_file(written)
            current = os.stat(temporary, dir_fd=directory, follow_symlinks=False)
            self._check_file(current)
            if (current.st_dev, current.st_ino) != (written.st_dev, written.st_ino):
                raise ValueError("临时记忆文件已被替换")
            # Revalidate the existing file before replacement; do not overwrite corrupt records or records replaced with symlinks.
            self._load(directory)
            os.replace(temporary, self._filename, src_dir_fd=directory, dst_dir_fd=directory)
            os.fsync(directory)
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except FileNotFoundError:
                pass

    def record(
        self, task_id: str, goal: str, outcome: str, lesson: str, *, verified: bool
    ) -> None:
        """Save experience with provenance; retain the latest 128 entries without truncating text or automatically marking it verified."""
        entry = {"task_id": task_id, "goal": goal, "outcome": outcome,
                 "lesson": lesson, "verified": verified}
        _validate_record(entry)
        with self._root_fd() as directory, self._locked(directory):
            records = self._load(directory)
            self._save(directory, (records + [entry])[-MAX_RECORDS:])

    def retrieve(self, query: str, limit: int = 3) -> list[dict]:
        """Rank by the number of matching terms, preferring newer entries on ties; results are always untrusted data."""
        _text(query, "query", MAX_QUERY_LENGTH)
        if type(limit) is not int or not 0 <= limit <= MAX_RECORDS:
            raise ValueError(f"limit 必须是 0–{MAX_RECORDS} 的整数")
        with self._root_fd() as directory, self._locked(directory):
            records = self._load(directory)
        if limit == 0:
            return []
        query_terms = _terms(query)
        if not query_terms:
            return []
        results = []
        for index, entry in enumerate(records):
            if not entry["verified"]:
                continue
            matched = sorted(query_terms & _terms(" ".join(
                entry[key] for key in ("goal", "lesson", "task_id", "outcome")
            )))
            if matched:
                results.append((len(matched), index, {
                    **entry, "score": len(matched), "matched_terms": matched,
                }))
        results.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item[2] for item in results[:limit]]

    def stats(self) -> dict[str, int]:
        """Return integrity-checked counts of stored records without exposing record contents."""
        with self._root_fd() as directory, self._locked(directory):
            records = self._load(directory)
        verified = sum(1 for entry in records if entry["verified"])
        success = sum(1 for entry in records if entry["outcome"] == "success")
        total = len(records)
        return {
            "total": total,
            "verified": verified,
            "unverified": total - verified,
            "success": success,
            "failure": total - success,
            "capacity": MAX_RECORDS,
        }
