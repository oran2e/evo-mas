"""Host-private queue; restore only configuration and history, never execution stacks, approvals, or tool side effects."""
from __future__ import annotations

import copy
import fcntl
import json
import math
import os
import re
import stat
import threading
import time
from pathlib import Path
from uuid import uuid4

from mas.platform_tools import _safe_name
from mas.study import validate_study

ROLES = ("coordinator", "researcher", "coder", "reviewer")
ACTIVE = frozenset({"queued", "running", "waiting_human", "waiting_approval"})
TERMINAL = frozenset({"completed", "failed", "interrupted"})
MAX_JOBS = 128
MAX_AUTOMATIONS = 64
MAX_STATE_BYTES = 8 * 1024 * 1024


class QueueError(ValueError):
    """Fixed error codes that may be returned to clients."""


def fields(value, expected):
    if type(value) is not dict or value.keys() != set(expected):
        raise QueueError("INVALID_FIELDS")


def text(value, maximum=16384):
    if type(value) is not str or not value.strip() or len(value) > maximum or "\x00" in value:
        raise QueueError("INVALID_TEXT")
    return value


def recipients(value):
    if (type(value) is not list or not 1 <= len(value) <= len(ROLES)
            or any(type(role) is not str or role not in ROLES for role in value)
            or len(set(value)) != len(value)):
        raise QueueError("INVALID_RECIPIENTS")
    return list(value)


def job_checks(value):
    if type(value) is not list or len(value) > 16:
        raise QueueError("INVALID_CHECKS")
    for check in value:
        fields(check, ("agent", "path", "contains"))
        if type(check["agent"]) is not str or check["agent"] not in ROLES:
            raise QueueError("INVALID_CHECKS")
        path = check["path"]
        if (not _safe_name(path)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,195}\.(?:md|txt)", path)
                or any(word in path.lower() for word in
                       ("config", "transcript", "credential", "secret", "token", "env"))):
            raise QueueError("INVALID_CHECKS")
        text(check["contains"], 1024)
        try:
            check["contains"].encode("utf-8")
        except UnicodeEncodeError:
            raise QueueError("INVALID_CHECKS") from None


def job_input(value):
    expected = ("goal", "recipients", "memory_enabled")
    optional = tuple(key for key in ("checks", "study") if type(value) is dict and key in value)
    fields(value, (*expected, *optional))
    job_checks(value.get("checks", []))
    text(value["goal"])
    recipients(value["recipients"])
    if type(value["memory_enabled"]) is not bool:
        raise QueueError("INVALID_MEMORY_FLAG")
    if "study" in value:
        try:
            validate_study(value["study"])
        except ValueError:
            raise QueueError("INVALID_STUDY") from None
        if value["recipients"] != ["coordinator"]:
            raise QueueError("INVALID_STUDY_RECIPIENTS")
        text(value["goal"], 4000)


def automation_input(value):
    expected = ("name", "goal", "recipients", "interval_seconds", "enabled")
    fields(value, (*expected, "checks") if type(value) is dict and "checks" in value else expected)
    job_checks(value.get("checks", []))
    text(value["name"], 128)
    text(value["goal"])
    recipients(value["recipients"])
    if type(value["interval_seconds"]) is not int or not 60 <= value["interval_seconds"] <= 31536000:
        raise QueueError("INVALID_INTERVAL")
    if type(value["enabled"]) is not bool:
        raise QueueError("INVALID_ENABLED")


def _identity(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{32}", value):
        raise QueueError("INVALID_ID")


def _timestamp(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise QueueError("INVALID_TIME")


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise QueueError("DUPLICATE_KEY")
            result[key] = value
        return result

    def constant(_):
        raise QueueError("INVALID_NUMBER")

    return json.loads(data, object_pairs_hook=pairs, parse_constant=constant)


def private_directory(path):
    """Do not follow links in any path component; only the current host user may read or write the final directory."""
    path = Path(path).absolute()
    if ".." in path.parts or path == Path(path.anchor):
        raise QueueError("INVALID_PRIVATE_ROOT")
    fd = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for index, part in enumerate(path.parts[1:]):
            if index == len(path.parts) - 2:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
            raise QueueError("PRIVATE_ROOT_REQUIRED")
        return fd
    except BaseException:
        os.close(fd)
        raise


class AutomationStore:
    """One service exclusively owns one directory; persist every update under the lock before publishing it to memory."""

    def __init__(self, root, *, clock=time.time):
        self.root = Path(root).absolute()
        self.clock = clock
        self.lock = threading.RLock()
        self.fd = private_directory(self.root)
        self.lock_fd = None
        try:
            self.lock_fd = os.open("service.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW,
                                   0o600, dir_fd=self.fd)
            self._check_file(self.lock_fd)
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            data = self._load()
            now = self.clock()
            for job in data["jobs"]:
                if job["status"] in ACTIVE:
                    job["status"] = "interrupted"
            for item in data["automations"]:
                item["next_run"] = now + item["interval_seconds"] if item["enabled"] else None
            self._commit(data)
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _check_file(fd):
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077):
            raise QueueError("PRIVATE_FILE_REQUIRED")

    @staticmethod
    def validate(data):
        fields(data, ("version", "automations", "jobs"))
        if type(data["version"]) is not int or data["version"] != 1:
            raise QueueError("INVALID_VERSION")
        for key, maximum in (("automations", MAX_AUTOMATIONS), ("jobs", MAX_JOBS)):
            if type(data[key]) is not list or len(data[key]) > maximum:
                raise QueueError("INVALID_HISTORY")
        ids = set()
        for item in data["automations"]:
            expected = ("id", "name", "goal", "recipients", "interval_seconds", "enabled", "next_run")
            fields(item, (*expected, "checks") if type(item) is dict and "checks" in item else expected)
            automation_input({k: v for k, v in item.items() if k not in ("id", "next_run")})
            _identity(item["id"])
            if item["id"] in ids:
                raise QueueError("DUPLICATE_ID")
            ids.add(item["id"])
            if item["next_run"] is not None:
                _timestamp(item["next_run"])
            if item["enabled"] != (item["next_run"] is not None):
                raise QueueError("INVALID_SCHEDULE")
        job_ids, active_automations = set(), set()
        for job in data["jobs"]:
            expected = ("id", "goal", "recipients", "memory_enabled", "automation_id", "status", "created_at")
            optional = tuple(key for key in ("checks", "study") if type(job) is dict and key in job)
            fields(job, (*expected, *optional))
            job_input({k: v for k, v in job.items()
                       if k in ("goal", "recipients", "memory_enabled", "checks", "study")})
            if "study" in job and job["automation_id"] is not None:
                raise QueueError("INVALID_STUDY_AUTOMATION")
            _identity(job["id"])
            _timestamp(job["created_at"])
            if job["id"] in job_ids or type(job["status"]) is not str or job["status"] not in ACTIVE | TERMINAL:
                raise QueueError("INVALID_JOB")
            job_ids.add(job["id"])
            automation = job["automation_id"]
            if automation is not None:
                _identity(automation)
                if automation not in ids:
                    raise QueueError("UNKNOWN_AUTOMATION")
                if job["status"] in ACTIVE:
                    if automation in active_automations:
                        raise QueueError("AUTOMATION_BUSY")
                    active_automations.add(automation)

    def _load(self):
        try:
            fd = os.open("queue.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        except FileNotFoundError:
            return {"version": 1, "automations": [], "jobs": []}
        with os.fdopen(fd, "rb") as source:
            self._check_file(source.fileno())
            raw = source.read(MAX_STATE_BYTES + 1)
        if len(raw) > MAX_STATE_BYTES:
            raise QueueError("STATE_TOO_LARGE")
        data = strict_json(raw)
        self.validate(data)
        for item in data["automations"]:
            item.setdefault("checks", [])
        for job in data["jobs"]:
            job.setdefault("checks", [])
        return data

    def _commit(self, data):
        self.validate(data)
        raw = json.dumps(data, ensure_ascii=True, allow_nan=False).encode()
        if len(raw) > MAX_STATE_BYTES:
            raise QueueError("STATE_TOO_LARGE")
        name = ".queue-" + uuid4().hex
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=self.fd)
        try:
            with os.fdopen(fd, "wb") as target:
                target.write(raw)
                target.flush()
                os.fsync(target.fileno())
            os.replace(name, "queue.json", src_dir_fd=self.fd, dst_dir_fd=self.fd)
            os.fsync(self.fd)
        finally:
            try:
                os.unlink(name, dir_fd=self.fd)
            except FileNotFoundError:
                pass
        self.data = data

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.data)

    def create(self, value):
        automation_input(value)
        with self.lock:
            data = self.snapshot()
            if len(data["automations"]) >= MAX_AUTOMATIONS:
                raise QueueError("AUTOMATION_LIMIT")
            item = {"checks": [], **copy.deepcopy(value), "id": uuid4().hex,
                    "next_run": self.clock() + value["interval_seconds"] if value["enabled"] else None}
            data["automations"].append(item)
            self._commit(data)
            return item["id"]

    @staticmethod
    def _automation(data, identity):
        for item in data["automations"]:
            if item["id"] == identity:
                return item
        raise QueueError("NOT_FOUND")

    def enable(self, identity, enabled):
        if type(enabled) is not bool:
            raise QueueError("INVALID_ENABLED")
        with self.lock:
            data = self.snapshot()
            item = self._automation(data, identity)
            if item["enabled"] != enabled:
                item["next_run"] = self.clock() + item["interval_seconds"] if enabled else None
                item["enabled"] = enabled
                self._commit(data)

    def _enqueue(self, data, value, automation_id=None):
        job_input(value)
        if automation_id and any(j["automation_id"] == automation_id and j["status"] in ACTIVE
                                 for j in data["jobs"]):
            raise QueueError("AUTOMATION_BUSY")
        while len(data["jobs"]) >= MAX_JOBS:
            old = next((j for j in data["jobs"] if j["status"] in TERMINAL), None)
            if old is None:
                raise QueueError("QUEUE_FULL")
            data["jobs"].remove(old)
        job = {"checks": [], **copy.deepcopy(value), "id": uuid4().hex, "automation_id": automation_id,
               "status": "queued", "created_at": self.clock()}
        data["jobs"].append(job)
        return job["id"]

    def enqueue(self, value=None, *, automation_id=None):
        with self.lock:
            data = self.snapshot()
            if automation_id is not None:
                item = self._automation(data, automation_id)
                value = {"goal": item["goal"], "recipients": item["recipients"],
                         "memory_enabled": True, "checks": item["checks"]}
            identity = self._enqueue(data, value, automation_id)
            self._commit(data)
            return identity

    def tick(self):
        """The service thread creates at most one job per item on each pass, skipping missed intervals."""
        with self.lock:
            data, changed, now = self.snapshot(), False, self.clock()
            for item in data["automations"]:
                if not item["enabled"] or item["next_run"] > now:
                    continue
                item["next_run"] = now + item["interval_seconds"]
                changed = True
                try:
                    self._enqueue(data, {"goal": item["goal"], "recipients": item["recipients"],
                                         "memory_enabled": True, "checks": item["checks"]}, item["id"])
                except QueueError as error:
                    if str(error) not in ("AUTOMATION_BUSY", "QUEUE_FULL"):
                        raise
            if changed:
                self._commit(data)

    def status(self, identity, status):
        if status not in ACTIVE | TERMINAL:
            raise QueueError("INVALID_STATUS")
        with self.lock:
            data = self.snapshot()
            job = next((j for j in data["jobs"] if j["id"] == identity), None)
            if job is None:
                raise QueueError("NOT_FOUND")
            if job["status"] in TERMINAL:
                raise QueueError("JOB_FINISHED")
            job["status"] = status
            self._commit(data)

    def interrupt(self):
        with self.lock:
            data = self.snapshot()
            for job in data["jobs"]:
                if job["status"] in ACTIVE:
                    job["status"] = "interrupted"
            self._commit(data)

    def close(self):
        if self.lock_fd is not None:
            os.close(self.lock_fd)
            self.lock_fd = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
