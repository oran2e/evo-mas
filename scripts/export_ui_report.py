"""Project schema2 bench reports into UI schema1 without importing the runner or reading environment configuration."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import secrets
import stat
import sys
from datetime import datetime
from pathlib import Path

MAX_REPORT_BYTES = 16 * 1024 * 1024
MAX_SAFE_INTEGER = 2**53 - 1
ERROR_MESSAGE = "导出失败：输入、参数或输出不符合安全要求。"
BACKENDS = frozenset({"live", "fake", "stub"})
TOKEN_SOURCES = frozenset({
    "provider_usage_or_conservative_reservation", "synthetic_fixture", "none", "unknown",
})
SPLITS = frozenset({"smoke", "development", "selection", "heldout"})
FAILURES = frozenset({
    "predicate_miss", "budget_exceeded", "turn_limit", "tool_error",
    "worker_exception", "task_deadline", "run_deadline", "invalid_task",
    "invalid_reply", "tool_limit", "duplicate_tool_call", "stalled",
    "llm_error", "verifier_error", "agent_exception", "subtask_failed",
    "decomposeerror", "safety_error", "orchestrator_exception", "unknown",
})
NOTICE = (
    "仅为报告的白名单静态投影，已导入不等于验收通过；"
    "不证明实时后端状态、语义正确性、泛化能力或 SOTA。"
    "source.commit 由操作者通过 --commit 提供，非签名证据，未核验报告与提交的绑定。"
    "calls、elapsed_s、汇总 known_tokens 缺失或 null 时为未知，显式零保留；"
    "未知总用量不记为零，known_tokens 独立记录；重复编号/崩溃标记缺失或 null 为未知。"
    "UI 当前失败图仅展示 predicate_miss、budget_exceeded、turn_limit 三类，"
    "其他白名单分类保留在计数与任务中。"
)


class ReportError(ValueError):
    def __init__(self):
        super().__init__(ERROR_MESSAGE)


def require(condition):
    if not condition:
        raise ReportError()


def object_value(value):
    require(type(value) is dict)
    return value


def count(value):
    require(type(value) is int and 0 <= value <= MAX_SAFE_INTEGER)
    return value


def boolean(value):
    require(type(value) is bool)
    return value


def duration(value):
    require(type(value) in (int, float))
    require(0 <= value <= MAX_SAFE_INTEGER and math.isfinite(value))
    return value


def optional_value(record, key, validator):
    """Missing/null means telemetry was not provided; preserve explicit zero/false after strict validation."""
    value = record.get(key)
    return None if value is None else validator(value)


def enum(value, allowed):
    require(type(value) is str and value in allowed)
    return value


def identifier(value):
    require(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", value))
    return value


def commit_value(value):
    require(type(value) is str and re.fullmatch(r"[0-9a-fA-F]{40}", value))
    return value


def timestamp(value):
    # Restrict datetime syntax so arbitrary single-character separators accepted by fromisoformat are not passed through.
    require(type(value) is str and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
        r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?", value))
    try:
        return datetime.fromisoformat(value).isoformat()
    except ValueError:
        raise ReportError() from None


def usage(record, token_key, complete_key):
    value = record.get(token_key)
    if value is not None:
        count(value)
    complete = boolean(record.get(complete_key, False)) and value is not None
    return (value if complete else None), complete


def project_task(raw):
    raw = object_value(raw)
    passed = boolean(raw.get("passed"))
    failure = raw.get("failure_class")
    if failure is None:
        failure = "" if passed else "unknown"
    else:
        failure = enum(failure, FAILURES | {""})
    tokens, complete = usage(raw, "tokens", "usage_complete")
    if "known_tokens" in raw:
        count(raw["known_tokens"])
    return {
        "id": identifier(raw.get("id")),
        "family": identifier(raw.get("family") if raw.get("family") is not None else "unknown"),
        "repetition": optional_value(raw, "repetition", count),
        "passed": passed,
        "crashed": optional_value(raw, "crashed", boolean),
        "calls": optional_value(raw, "calls", count),
        "tokens": tokens,
        "usage_complete": complete,
        "elapsed_s": optional_value(raw, "elapsed_s", duration),
        "failure_class": failure,
    }


def project_budget(raw):
    """Project only the configuration declared by the report; do not fill in runner defaults or attest to execution gates."""
    raw = {} if raw is None else object_value(raw)
    result = {key: optional_value(raw, key, count) for key in (
        "max_turns", "max_calls", "max_tokens", "max_repairs", "max_output_tokens", "stall_limit",
    )}
    result["feedback_mode"] = optional_value(
        raw, "feedback_mode", lambda value: enum(value, {"plain", "structured"}))
    result["multi_agent"] = optional_value(raw, "multi_agent", boolean)
    return result


def protocol_version(value):
    require(type(value) is int and value == 2)
    return value


def project_protocol(raw, source_split):
    """Display only declarations for supported protocols; do not read manifests or infer or certify isolation properties."""
    raw = {} if raw is None else object_value(raw)
    result = {
        "schema_version": optional_value(raw, "schema_version", protocol_version),
        "strategy": optional_value(
            raw, "strategy", lambda value: enum(value, {"within_family_stratified"})),
        "split": optional_value(raw, "split", lambda value: enum(value, SPLITS)),
        "split_task_count": optional_value(raw, "split_task_count", count),
        **{key: optional_value(raw, key, boolean) for key in (
            "task_disjoint", "family_disjoint", "template_disjoint", "all_splits_nonempty",
        )},
    }
    require(result["split"] is None or result["split"] == source_split)
    return result


def project_report(raw, commit):
    """Construct only explicitly listed fields; do not copy report free text or nested telemetry."""
    raw = object_value(raw)
    require(type(raw.get("schema_version")) is int and raw["schema_version"] == 2)
    source = {
        "commit": commit_value(commit),
        "backend": enum(raw.get("backend"), BACKENDS),
        # Do not infer missing provenance from backend; allow only fixed runner labels and unknown.
        "token_source": enum(raw.get("token_source", "unknown"), TOKEN_SOURCES),
        "split": enum(raw.get("split"), SPLITS),
        "started_at": timestamp(raw.get("started_at")),
    }
    require(type(raw.get("tasks")) is list)
    tasks = [project_task(task) for task in raw["tasks"]]
    aggregate = object_value(raw.get("aggregate"))
    total = count(aggregate.get("total_tasks"))
    passed = count(aggregate.get("passed_tasks"))
    require(total == len(tasks) and passed == sum(task["passed"] for task in tasks))
    tokens, complete = usage(aggregate, "Tokens", "UsageComplete")
    complete = complete and all(task["usage_complete"] for task in tasks)
    failures = {key: 0 for key in sorted(FAILURES)}
    task_failures = {key: 0 for key in failures}
    for task in tasks:
        if not task["passed"]:
            task_failures[task["failure_class"] or "unknown"] += 1
    if "failure_counts" in aggregate:
        for key, value in object_value(aggregate["failure_counts"]).items():
            failures[enum(key, FAILURES)] = count(value)
        require(failures == task_failures)
    else:
        failures = task_failures
    return {
        "schema_version": 1,
        "source": source,
        "budget": project_budget(raw.get("budget")),
        "evaluation_protocol": project_protocol(raw.get("evaluation_protocol"), source["split"]),
        "summary": {
            "total": total, "passed": passed,
            "calls": optional_value(aggregate, "Turns", count),
            "tokens": tokens if complete else None,
            "known_tokens": optional_value(aggregate, "KnownTokens", count),
            "usage_complete": complete,
            "elapsed_s": optional_value(raw, "elapsed_s", duration),
            "failures": failures,
        },
        "tasks": tasks,
        "notice": NOTICE,
        "gates": [
            {"id": "baseline", "title": "基线验收", "status": "pending",
             "detail": "已导入不等于验收通过"},
            {"id": "docker", "title": "Docker 验收", "status": "blocked",
             "detail": "静态投影不提供 Docker 隔离与运行验收证据。"},
            {"id": "multi-agent", "title": "多 agent 验收", "status": "pending",
             "detail": "尚需独立评估多 agent 效果，不由导出或测试结果推断通过。"},
            {"id": "memory", "title": "Memory 验收", "status": "pending",
             "detail": "尚需独立评估 memory 效果与数据边界。"},
        ],
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_constant(_value):
    raise ReportError()


def finite_float(value):
    result = float(value)
    require(math.isfinite(result))
    return result


def read_report(path, *, with_identity=False):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_REPORT_BYTES)
    # Do not follow the final symlink; open nonblocking to avoid hanging if the file is replaced with a FIFO after checking.
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        stream = os.fdopen(descriptor, "rb")
    except BaseException:
        # Ownership transfers only after wrapping succeeds.
        os.close(descriptor)
        raise
    with stream:
        opened = os.fstat(stream.fileno())
        require(stat.S_ISREG(opened.st_mode) and opened.st_size <= MAX_REPORT_BYTES)
        require((before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino))
        content = stream.read(MAX_REPORT_BYTES + 1)
    require(len(content) <= MAX_REPORT_BYTES)
    data = json.loads(content.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant, parse_float=finite_float)
    return (data, (opened.st_dev, opened.st_ino)) if with_identity else data


def atomic_write(path, data, *, input_identity=None):
    """Publish in the opened parent directory, even if its pathname is moved.

    Initial ancestor resolution and writers inside the directory must be trusted.
    Directory descriptors pin directories, not entries; no crash durability is promised.
    Missing POSIX capabilities fail closed without path-based fallback.
    """
    require(all(hasattr(os, flag) for flag in ("O_DIRECTORY", "O_CLOEXEC", "O_NOFOLLOW")))
    path = Path(path)
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    temporary = None
    try:
        require(stat.S_ISDIR(os.fstat(parent).st_mode))
        try:
            target = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            target = None
        require(target is None or (stat.S_ISREG(target.st_mode) and
                (target.st_dev, target.st_ino) != input_identity))
        for _attempt in range(16):
            candidate = ".ui-report-" + secrets.token_hex(16) + ".tmp"
            try:
                descriptor = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                                     os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent)
            except FileExistsError:
                continue
            temporary = candidate
            break
        else:
            raise ReportError()
        try:
            stream = os.fdopen(descriptor, "w", encoding="utf-8")
        except BaseException:
            os.close(descriptor)
            raise
        with stream:
            json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path.name, src_dir_fd=parent, dst_dir_fd=parent)
        # Replacement consumes our name; never unlink a subsequently reused entry.
        temporary = None
    finally:
        try:
            if temporary is not None:
                try:
                    os.unlink(temporary, dir_fd=parent)
                except FileNotFoundError:
                    pass
        finally:
            os.close(parent)


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ReportError()


class SingleValueAction(argparse.Action):
    """Reject repeated options before inspecting any input or output file."""

    def __call__(self, parser, namespace, values, option_string=None):
        if hasattr(namespace, self.dest):
            raise ReportError()
        setattr(namespace, self.dest, values)


def main(argv=None):
    parser = SafeArgumentParser(prog="export_ui_report.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--report", required=True, action=SingleValueAction, default=argparse.SUPPRESS,
                        help="schema2 普通 JSON 文件，文件本身不接受符号链接；父目录及祖先须可信且稳定")
    parser.add_argument("--out", required=True, action=SingleValueAction, default=argparse.SUPPRESS,
                        help="显式指定输出文件，允许原子覆盖；初次解析及目录内写入者须可信；父目录改名后写入已打开目录，不保证原路径或断电持久性")
    parser.add_argument("--commit", required=True, action=SingleValueAction, default=argparse.SUPPRESS,
                        help="操作者提供的 40 位十六进制提交标识，非签名证据")
    try:
        args = parser.parse_args(argv)
        commit = commit_value(args.commit)
        report_path, out_path = Path(args.report), Path(args.out)
        require(report_path.absolute() != out_path.absolute())
        if out_path.exists():
            require(not os.path.samefile(report_path, out_path))
        raw, input_identity = read_report(report_path, with_identity=True)
        projected = project_report(raw, commit)
        atomic_write(out_path, projected, input_identity=input_identity)
    except (OSError, ValueError, TypeError, RecursionError, OverflowError, NotImplementedError):
        # JSON, path, system, and argparse errors must not echo user content or exception details.
        print(ERROR_MESSAGE, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
