"""将 schema2 bench 报告投影为 UI schema1；不导入 runner，不读取环境配置。"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import stat
import sys
import tempfile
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
    """缺失/null 表示未提供遥测；显式零/false 经过严格校验后保留。"""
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
    # 限定日期时间语法，避免 fromisoformat 接受任意单字符分隔符后被透传。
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
    """仅投影报告声明的配置；不补 runner 默认值，也不证明执行门禁。"""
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
    """仅展示已支持协议的声明；不读取 manifest、不推断或认证隔离性质。"""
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
    """只构造显式列出的字段，不复制任何报告自由文本或嵌套遥测。"""
    raw = object_value(raw)
    require(type(raw.get("schema_version")) is int and raw["schema_version"] == 2)
    source = {
        "commit": commit_value(commit),
        "backend": enum(raw.get("backend"), BACKENDS),
        # 缺失来源不由 backend 推断；仅允许 runner 的固定标签与 unknown。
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
    if "failure_counts" in aggregate:
        for key, value in object_value(aggregate["failure_counts"]).items():
            failures[enum(key, FAILURES)] = count(value)
    else:
        for task in tasks:
            if not task["passed"]:
                failures[task["failure_class"] or "unknown"] += 1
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


def read_report(path):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_REPORT_BYTES)
    # 不跟随末级符号链接；非阻塞打开避免检查后被替换为 FIFO 时挂起。
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(stat.S_ISREG(opened.st_mode) and opened.st_size <= MAX_REPORT_BYTES)
        require((before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino))
        content = stream.read(MAX_REPORT_BYTES + 1)
    require(len(content) <= MAX_REPORT_BYTES)
    return json.loads(content.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant, parse_float=finite_float)


def atomic_write(path, data):
    path = Path(path)
    try:
        target = path.lstat()
    except FileNotFoundError:
        target = None
    require(target is None or stat.S_ISREG(target.st_mode))
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".ui-report-", suffix=".tmp",
                                         delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ReportError()


def main(argv=None):
    parser = SafeArgumentParser(prog="export_ui_report.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--report", required=True, help="schema2 普通 JSON 文件，不接受符号链接")
    parser.add_argument("--out", required=True, help="显式指定输出文件，允许原子覆盖")
    parser.add_argument("--commit", required=True, help="操作者提供的 40 位十六进制提交标识，非签名证据")
    try:
        args = parser.parse_args(argv)
        commit = commit_value(args.commit)
        report_path, out_path = Path(args.report), Path(args.out)
        require(report_path.absolute() != out_path.absolute())
        if out_path.exists():
            require(not os.path.samefile(report_path, out_path))
        projected = project_report(read_report(report_path), commit)
        atomic_write(out_path, projected)
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        # JSON、路径、系统异常及 argparse 错误均不回显用户内容或异常详情。
        print(ERROR_MESSAGE, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
