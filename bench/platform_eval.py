"""Host-manifest-driven development evaluation; not an official/closed benchmark.

Run from the project root (the output directory must not exist):
    python -m bench.platform_eval --manifest /tmp/dev.json --output /tmp/eval-fake
    python -m bench.platform_eval --manifest /tmp/dev.json --output /tmp/eval-live \
        --backend live --allow-live --env-file /absolute/path/to/.env \
        --max-calls 24 --max-tokens 200000 --seconds 120

Minimal manifest (train_tasks is optional; IDs must be unique across both splits):
    {"scope":"development","official":false,
     "tasks":[{"id":"eval-1","goal":"Write acceptance notes in result.md",
               "checks":[{"path":"result.md","contains":"acceptance"}]}],
     "train_tasks":[]}

path is the original filename of a final artifact/files entry; only top-level .md files are supported.
contains is a nonempty, case-sensitive literal substring; no scripts, regexes, or model self-reports.
FakeLLM constructs answers from checks to validate only the harness; all results are marked synthetic.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import time
from dataclasses import dataclass, replace
from pathlib import Path

from bench.stats import bootstrap_ci, paired_delta
from mas.llm import Budget, Config, FakeLLM, LiveLLM, Reply, ToolCall
from mas.platform import CollaborationSession
from mas.platform_tools import WorkspaceTools, _safe_name

MODES = ("single", "multi", "memory")
MAX_REPEATS = 20
LIMITATIONS = [
    "development / non-official；正式 closed 集未发布，本工具不提供或冒充该数据集。",
    "contains 只验证最终提交 Markdown 的字面子串，不证明语义质量或一般任务能力。",
    "synthetic FakeLLM 直接使用 checks 构造答案，仅验证 harness，不能作为模型指标。",
    "memory 是运行时经验检索，不是模型参数训练；无 train 时标记 memory-untrained，不声称效果。",
    "训练任务成本单列；每个 eval 使用独立训练记忆副本，不累计其他 eval 的经验。",
    "时间预算在同步边界检查，不是阻塞请求的硬终止；token 预留使用现有保守估算。",
    "未知 tokens 为 null；known_tokens 仅是已知部分，不代替总量。失败及等待人工均计入分母。",
    "模型工具仅支持 Markdown 文件和角色协作；不执行 Python/Git，不提供 LLM 之外的网络后端。",
]


@dataclass(frozen=True)
class Limits:
    max_calls: int = 24
    max_tokens: int = 200000
    seconds: float = 120

    def __post_init__(self):
        if (type(self.max_calls) is not int or not 0 <= self.max_calls <= 1024
                or type(self.max_tokens) is not int or not 0 <= self.max_tokens <= 10000000
                or type(self.seconds) not in (int, float)
                or not math.isfinite(self.seconds) or not 0 <= self.seconds <= 3600):
            raise ValueError("预算超出 CollaborationSession 支持范围")

    def as_dict(self):
        return {"max_calls": self.max_calls, "max_tokens": self.max_tokens,
                "seconds": self.seconds}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("manifest 不允许重复 JSON 字段")
        result[key] = value
    return result


def _md_name(path):
    return _safe_name(path) and Path(path).suffix == ".md"


def load_manifest(path):
    document = json.loads(Path(path).read_text(encoding="utf-8"),
                          object_pairs_hook=_unique_object)
    if (type(document) is not dict
            or set(document) - {"scope", "official", "tasks", "train_tasks"}
            or document.get("scope") != "development"
            or document.get("official") is not False):
        raise ValueError("manifest 必须明示 scope=development、official=false")
    seen = set()
    for split in ("tasks", "train_tasks"):
        tasks = document.get(split, [] if split == "train_tasks" else None)
        if type(tasks) is not list or (split == "tasks" and not tasks):
            raise ValueError("tasks 必须为非空列表；train_tasks 必须为列表")
        for task in tasks:
            if type(task) is not dict or set(task) != {"id", "goal", "checks"}:
                raise ValueError("任务必须且只能包含 id、goal、checks")
            identifier, goal, checks = task["id"], task["goal"], task["checks"]
            if (type(identifier) is not str
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", identifier)):
                raise ValueError("任务 id 必须为 1–128 位字母、数字、下划线或连字符")
            if identifier in seen:
                raise ValueError("任务 id 重复或 train/eval id 重叠")
            seen.add(identifier)
            if type(goal) is not str or not goal.strip() or len(goal) > 16000:
                raise ValueError("goal 必须为非空文本且不超过 16000 字符")
            if type(checks) is not list or not 1 <= len(checks) <= 64:
                raise ValueError("checks 必须包含 1–64 项")
            for check in checks:
                if (type(check) is not dict or set(check) != {"path", "contains"}
                        or not _md_name(check["path"])
                        or type(check["contains"]) is not str
                        or not check["contains"].strip()
                        or len(check["contains"].encode("utf-8")) > 65536):
                    raise ValueError("check 必须为安全 .md 文件名和非空 contains 字符串")
        document[split] = tasks
    return document


class MarkdownTools(WorkspaceTools):
    def dispatch(self, name, args):
        if name not in ("fs_read", "fs_write", "fs_list"):
            return {"ok": False, "stderr": "TOOL_NOT_ALLOWED", "stdout": ""}
        if name != "fs_list" and not _md_name(args.get("path")):
            return {"ok": False, "stderr": "INVALID_PATH", "stdout": ""}
        return super().dispatch(name, args)


def configure_session(session, mode):
    allowed = {"fs_read", "fs_write", "fs_list", "finish", "ask_human"}
    if mode != "single":
        allowed.update(("delegate", "message"))
    # The trusted host narrows permissions; runtime _execute checks also reject forged tool calls.
    for agent, profile in session.profiles.items():
        session.profiles[agent] = replace(
            profile, tools=tuple(name for name in profile.tools if name in allowed))


def verify_final(session, task):
    # Called before run returns; reuse the runtime final candidate and safe full-byte reads.
    candidate = session._final
    failed = [{"path": c["path"], "passed": False} for c in task["checks"]]
    if not candidate:
        return failed
    agent = candidate["agent"]
    submitted = [candidate["artifact"], *candidate["files"]]
    if any(not _md_name(path) for path in submitted):
        return failed
    names = {}
    for path in submitted:
        original = session._original_names[agent].get(path, path)
        if original in names and names[original] != path:
            return failed
        names[original] = path
    checked_paths = {names.get(c["path"]) for c in task["checks"]}
    if candidate["artifact"] not in checked_paths:
        return failed
    checks = []
    for check in task["checks"]:
        try:
            path = names[check["path"]]
            text = session.files[agent]._files.data(path).decode("utf-8")
            passed = check["contains"] in text
        except (KeyError, OSError, ValueError, UnicodeError):
            passed = False
        checks.append({"path": check["path"], "passed": passed})
    return checks


def synthetic_llm(task, mode):
    replies = []

    def add(name, **args):
        replies.append(Reply(None, (ToolCall(f"synthetic-{len(replies)}", name,
                                           json.dumps(args)),), 2, 3))

    documents = {}
    for check in task["checks"]:
        documents.setdefault(check["path"], []).append(check["contains"])
    paths = list(documents)
    if mode != "single":
        add("message", to=["reviewer"], text="请提交 Markdown 格式检查记录。")
    for path, pieces in documents.items():
        add("fs_write", path=path, content="\n".join(pieces))
    add("finish", summary="synthetic 候选，不是模型能力证据", artifact=paths[0], files=paths[1:])
    if mode != "single":
        add("fs_write", path="review.md", content="synthetic 调度检查")
        add("finish", summary="synthetic 候选", artifact="review.md")
    return FakeLLM(replies)


def run_task(task, mode, root, limits, llm_factory, *, synthetic, memory_root=None,
             seed_memory=None, split="eval"):
    started = time.monotonic()
    budget = Budget(**limits.as_dict())
    session = None
    checks = [{"path": c["path"], "passed": False} for c in task["checks"]]
    result = {"status": "failed", "passed": False, "error": "HARNESS_ERROR",
              "tokens": None, "candidate": None, "dispatch_count": 0}
    try:
        if seed_memory is not None:
            shutil.copytree(seed_memory, memory_root)
        session = CollaborationSession(
            root, llm_factory(task, mode), budget,
            tool_factory=lambda agent, workspace: MarkdownTools(workspace),
            memory_enabled=mode == "memory", memory_root=memory_root,
            auto_dispatch=mode != "single", max_turns=128, max_dispatches=1024)
        configure_session(session, mode)

        def verifier():
            checks[:] = verify_final(session, task)
            return checks

        goal = task["goal"] + ("\n交付要求：仅使用 Markdown（.md），最终 finish 提交全部交付文件。"
                               "不能执行 Python/Git 或访问网络；无人参与交互。")
        result = session.run(goal, agent="coder" if mode == "single" else "coordinator",
                             verifier=verifier)
    except Exception:  # noqa: BLE001 — Sanitize host exceptions; failed tasks remain in the evaluation denominator.
        result["error"] = "HARNESS_ERROR"
    elapsed = time.monotonic() - started
    completed = (result["status"] == "completed" and result["passed"] is True
                 and all(c["passed"] for c in checks) and budget.remaining_seconds > 0)
    trace = session.trace if session is not None else []
    return {"id": task["id"], "split": split, "mode": mode, "scope": "development",
            "official": False, "synthetic": synthetic, "budget": limits.as_dict(),
            "completed": completed, "status": result["status"], "error": result["error"],
            "checks": checks, "calls": budget.calls, "tokens": result["tokens"],
            "elapsed_s": elapsed, "candidate": result["candidate"],
            "dispatch_count": result["dispatch_count"],
            "memory_retrieved_count": sum(len(e.get("ids", [])) for e in trace
                                          if e["event"] == "memory_retrieval"),
            "memory_errors": sum(e["event"] == "memory_error" for e in trace),
            "root": str(root)}


def aggregate(rows):
    unknown = sum(row["tokens"] is None for row in rows)
    known = sum(row["tokens"] for row in rows if row["tokens"] is not None)
    completed = sum(row["completed"] for row in rows)
    return {"task_count": len(rows), "completed": completed,
            "completion_rate": completed / len(rows) if rows else None,
            "elapsed_s": sum(row["elapsed_s"] for row in rows),
            "calls": sum(row["calls"] for row in rows),
            "tokens": None if unknown else known, "known_tokens": known,
            "unknown_token_tasks": unknown}


def _repeat_summary(runs):
    rates = [run["aggregate"]["completion_rate"] for run in runs]
    elapsed = [run["aggregate"]["elapsed_s"] for run in runs]
    calls = [run["aggregate"]["calls"] for run in runs]
    tokens = [run["aggregate"]["tokens"] for run in runs]
    return {
        "completion_rate": bootstrap_ci(rates) if all(v is not None for v in rates) else None,
        "elapsed_s": bootstrap_ci(elapsed),
        "calls": bootstrap_ci(calls),
        "tokens": bootstrap_ci(tokens) if all(v is not None for v in tokens) else None,
    }


def _paired_comparisons(modes_data):
    comparisons = {}
    pairs = (("multi_vs_single", "single", "multi"), ("memory_vs_multi", "multi", "memory"))
    for label, base_mode, treat_mode in pairs:
        if base_mode not in modes_data or treat_mode not in modes_data:
            continue
        base_runs = modes_data[base_mode]["runs"]
        treat_runs = modes_data[treat_mode]["runs"]
        entry = {}
        for metric in ("completion_rate", "elapsed_s", "calls", "tokens"):
            base_vals = [run["aggregate"][metric] for run in base_runs]
            treat_vals = [run["aggregate"][metric] for run in treat_runs]
            if all(v is not None for v in base_vals) and all(v is not None for v in treat_vals):
                entry[metric] = paired_delta(base_vals, treat_vals)
            else:
                entry[metric] = None
        comparisons[label] = entry
    return comparisons


def _run_mode_once(document, mode, mode_root, limits, factory, *, synthetic):
    training = []
    memory_root = mode_root / "train-memory"
    if mode == "memory":
        memory_root.mkdir(mode=0o700)
        for index, task in enumerate(document["train_tasks"]):
            training.append(run_task(task, mode, mode_root / f"train-{index}", limits,
                                     factory, synthetic=synthetic, memory_root=memory_root,
                                     split="train"))
    rows = []
    for index, task in enumerate(document["tasks"]):
        rows.append(run_task(task, mode, mode_root / f"eval-{index}", limits, factory,
                             synthetic=synthetic,
                             memory_root=mode_root / f"eval-memory-{index}" if mode == "memory" else None,
                             seed_memory=memory_root if mode == "memory" else None))
    return rows, training


def run_evaluation(manifest, output, limits, *, modes=MODES, live_config=None, repeats=1):
    if not modes or len(set(modes)) != len(modes) or any(m not in MODES for m in modes):
        raise ValueError("评测模式无效或重复")
    if type(repeats) is not int or not 1 <= repeats <= MAX_REPEATS:
        raise ValueError(f"repeats 必须为 1–{MAX_REPEATS} 的整数")
    document = load_manifest(manifest)
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    output = output.resolve(strict=True)
    started = time.monotonic()
    synthetic = live_config is None
    report = {"scope": "development", "official": False, "synthetic": synthetic,
              "backend": "fake" if synthetic else "live", "model": None if synthetic else live_config.model,
              "manifest": str(Path(manifest).absolute()), "budget_per_task": limits.as_dict(),
              "limitations": LIMITATIONS, "modes": {}}
    if repeats > 1:
        report["repeats"] = repeats

    def factory(task, mode):
        return synthetic_llm(task, mode) if synthetic else LiveLLM(live_config)

    for mode in modes:
        mode_root = output / mode
        mode_root.mkdir(mode=0o700)
        if repeats == 1:
            rows, training = _run_mode_once(document, mode, mode_root, limits, factory,
                                            synthetic=synthetic)
            report["modes"][mode] = {
                "memory_status": ("memory-train-attempted" if training else "memory-untrained")
                if mode == "memory" else "disabled",
                "tasks": rows, "aggregate": aggregate(rows),
                "training": {"tasks": training, "aggregate": aggregate(training)}}
        else:
            runs = []
            all_rows = []
            all_training = []
            for repeat_index in range(repeats):
                repeat_root = mode_root / f"repeat-{repeat_index}"
                repeat_root.mkdir(mode=0o700)
                rows, training = _run_mode_once(document, mode, repeat_root, limits, factory,
                                                synthetic=synthetic)
                runs.append({
                    "repeat": repeat_index,
                    "tasks": rows,
                    "aggregate": aggregate(rows),
                    "training": {"tasks": training, "aggregate": aggregate(training)},
                })
                all_rows.extend(rows)
                all_training.extend(training)
            report["modes"][mode] = {
                "memory_status": ("memory-train-attempted" if all_training else "memory-untrained")
                if mode == "memory" else "disabled",
                "tasks": all_rows, "aggregate": aggregate(all_rows),
                "training": {"tasks": all_training, "aggregate": aggregate(all_training)},
                "runs": runs, "repeat_stats": _repeat_summary(runs)}
    if repeats > 1:
        report["comparisons"] = _paired_comparisons(report["modes"])
    report["elapsed_s"] = time.monotonic() - started
    (output / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2,
                                                   allow_nan=False) + "\n", encoding="utf-8")
    (output / "report.md").write_text(markdown_report(report), encoding="utf-8")
    return report


def _format_ci(stat):
    if stat is None or stat.get("mean") is None:
        return "N/A"
    low, high = stat.get("ci_low"), stat.get("ci_high")
    if low is None or high is None:
        return f"{stat['mean']:.3f} (CI: N/A)"
    return f"{stat['mean']:.3f} [{low:.3f}, {high:.3f}]"


def markdown_report(report):
    lines = ["# 平台 development 评测（non-official）", "",
             "synthetic：仅验证 harness，不能作为模型指标。" if report["synthetic"]
             else "live：仅为宿主 development 任务的观测，不是 official 成绩。", "",
             f"每 task 统一预算：`{json.dumps(report['budget_per_task'])}`。", "",
             "| 模式 / split | 完成数 / 总数 | completion_rate | elapsed_s | calls | tokens |",
             "| --- | --- | --- | --- | --- | --- |"]
    for mode, data in report["modes"].items():
        for split, values in (("eval", data["aggregate"]),
                              ("train（成本单列）", data["training"]["aggregate"])):
            rate = "N/A" if values["completion_rate"] is None else f"{values['completion_rate']:.3f}"
            tokens = "unknown" if values["tokens"] is None else str(values["tokens"])
            lines.append(f"| {mode} / {split} | {values['completed']} / {values['task_count']} | "
                         f"{rate} | {values['elapsed_s']:.3f} | {values['calls']} | {tokens} |")
    if report.get("repeats", 1) > 1:
        lines.extend(["", f"## 重复对照统计（repeats={report['repeats']}）", "",
                      "| 模式 | completion_rate (95% CI) | calls (95% CI) | elapsed_s (95% CI) |",
                      "| --- | --- | --- | --- |"])
        for mode, data in report["modes"].items():
            stats = data.get("repeat_stats", {})
            lines.append(f"| {mode} | {_format_ci(stats.get('completion_rate'))} | "
                         f"{_format_ci(stats.get('calls'))} | {_format_ci(stats.get('elapsed_s'))} |")
        comparisons = report.get("comparisons") or {}
        if comparisons:
            lines.extend(["", "| 配对比较 | delta completion_rate (95% CI) | direction |",
                          "| --- | --- | --- |"])
            for label, entry in comparisons.items():
                delta = entry.get("completion_rate")
                if delta is None:
                    lines.append(f"| {label} | N/A | inconclusive |")
                else:
                    low, high = delta.get("ci_low"), delta.get("ci_high")
                    span = (f"{delta['delta_mean']:+.3f} [{low:+.3f}, {high:+.3f}]"
                            if low is not None and high is not None
                            else f"{delta['delta_mean']:+.3f} (CI: N/A)")
                    lines.append(f"| {label} | {span} | {delta['direction']} |")
    if "memory" in report["modes"]:
        status = report["modes"]["memory"]["memory_status"]
        lines.extend(["", f"记忆状态：**{status}**；不据此声称效果提升。", ""])
    lines.extend(["", "逐 task 结果、独立检查与未知 token 数见 `results.json`。", "",
                  *[f"- {item}" for item in report["limitations"]], ""])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="development / non-official 平台评测")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="必须不存在的新输出目录")
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES))
    parser.add_argument("--backend", choices=("fake", "live"), default="fake")
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--max-calls", type=int, default=24)
    parser.add_argument("--max-tokens", type=int, default=200000)
    parser.add_argument("--seconds", type=float, default=120)
    parser.add_argument("--repeats", type=int, default=1,
                        help=f"每模式独立重复次数（1–{MAX_REPEATS}）")
    args = parser.parse_args(argv)
    if args.backend == "live" and (not args.allow_live or args.env_file is None):
        parser.error("live 必须同时显式提供 --allow-live 和 --env-file")
    if args.backend == "fake" and (args.allow_live or args.env_file is not None):
        parser.error("fake 不读取环境文件，也不接受 live 参数")
    try:
        limits = Limits(args.max_calls, args.max_tokens, args.seconds)
        config = None
        if args.backend == "live":
            if not args.env_file.is_file():
                raise ValueError("显式 env 文件不存在")
            config = Config.from_env(args.env_file, environ={})
        report = run_evaluation(args.manifest, args.output, limits,
                                modes=args.modes, live_config=config, repeats=args.repeats)
    except (OSError, ValueError, UnicodeError):
        parser.error("配置、manifest 或输出目录无效；请检查字段、权限及输出目录是否已存在")
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
