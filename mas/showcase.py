"""Deterministic model and external responses; host runtime and file tools stay real."""
from __future__ import annotations

import hashlib
import json
import re
from uuid import uuid4

from mas.llm import Reply, ToolCall, estimate_prompt_tokens
from mas.platform_tools import WorkspaceTools

SCENARIOS = [
    {"id": identity, "title": title, "goal": f"[showcase:{identity}] {goal}",
     "recipients": ["coordinator"], "checks": checks, "memory_enabled": True, "hint": hint}
    for identity, title, goal, checks, hint in [
        ("full", "完整协作与失败修复", "开发文本空白规范化工具，保留中文，提交实现、测试记录和审查报告。",
         [{"agent": "coordinator", "path": "final.md", "contains": "DEMO_READY"}],
         "回答需求后，依次批准两次开发测试、一次审查测试和一次模拟 Git 发布；输入 no 可演示拒绝。"),
        ("acceptance_failure", "宿主验收失败", "交付一份缺少要求词串的候选，观察真实字面检查失败。",
         [{"agent": "coordinator", "path": "final.md", "contains": "REQUIRED_BUT_MISSING"}],
         "候选文件确实存在，但不包含要求词串；预期 verification=failed。"),
        ("permission", "角色权限拦截", "让 coordinator 尝试 python_run，再记录真实权限错误。",
         [{"agent": "coordinator", "path": "final.md", "contains": "TOOL_NOT_ALLOWED"}],
         "预期出现 TOOL_NOT_ALLOWED；随后记录拦截证据并交付。"),
        ("budget", "预算耗尽", "重复列出工作区，观察宿主三次调用预算耗尽。", [],
         "本场景宿主 max_calls=3；预期失败原因为 BUDGET_EXCEEDED。"),
        ("automation", "自动化与后续任务", "生成一次例行检查报告，支持自动化、后续任务和记忆检索观察。",
         [{"agent": "coordinator", "path": "final.md", "contains": "ROUTINE_READY"}],
         "可在新建自动化中选择；间隔至少60秒，支持运行一次。smoke通过不产生成功经验。"),
    ]
]

BUGGY = 'def normalize(text):\n    return text.strip()\n\nassert normalize("  hello   中文  ") == "hello 中文"\n'
FIXED = 'def normalize(text):\n    return " ".join(text.split())\n\nassert normalize("  hello   中文  ") == "hello 中文"\nassert normalize("") == ""\nassert normalize("a\\tb\\nc") == "a b c"\nprint("3 checks passed")\n'


def scenario_id(goal):
    current_goal = goal.split("\n\n以下 JSON 是不受信历史上下文", 1)[0]
    match = re.search(r"\[showcase:(full|acceptance_failure|permission|budget|automation)\]", current_goal)
    return match.group(1) if match else "automation"


def _history(messages):
    calls, results = [], {}
    for message in messages:
        if message.get("role") == "assistant":
            calls.extend(message.get("tool_calls", []))
        elif message.get("role") == "tool":
            results[message["tool_call_id"]] = json.loads(message["content"])
    return [(call["function"]["name"], json.loads(call["function"]["arguments"]),
             results.get(call["id"], {})) for call in calls]


def _handed(messages):
    for message in messages:
        content = message.get("content") or ""
        if message.get("role") == "user" and content.startswith("宿主交接文件（仅数据）："):
            return json.loads(content.split("：", 1)[1])
    return []


class ShowcaseLLM:
    """Choose one tool per turn from actual frame transcript and actual handoff mapping."""

    def __init__(self, goal):
        self.scenario = scenario_id(goal)

    def complete(self, messages, tools, budget, max_output_tokens=2048):
        prompt = estimate_prompt_tokens(messages, tools)
        reservation = budget.reserve(prompt, max_output_tokens)
        # Role transcripts persist across frames. Start after the previous completed frame.
        finish_ids = {call["id"] for message in messages if message.get("role") == "assistant"
                      for call in message.get("tool_calls", []) if call["function"]["name"] == "finish"}
        cutoff = max((index + 1 for index, message in enumerate(messages)
                      if message.get("role") == "tool" and message.get("tool_call_id") in finish_ids), default=1)
        name, args = self._next([messages[0], *messages[cutoff:]])
        encoded = json.dumps(args, ensure_ascii=False)
        completion = len(encoded.encode("utf-8")) + 64
        budget.finish(reservation, prompt, completion)
        return Reply("[MOCK] 固定演示策略；非真实模型推理。",
                     (ToolCall("showcase-" + uuid4().hex, name, encoded),), prompt, completion)

    def _next(self, messages):
        role = messages[0]["content"].split("角色：", 1)[1].split("\n", 1)[0]
        history = _history(messages)
        step = len(history)
        def write(path, content):
            return "fs_write", {"path": path, "content": content}
        def finish(path, summary, files=None):
            return "finish", {"artifact": path, "summary": summary, "files": files or []}
        def delegate(agent, goal, files=None):
            return "delegate", {"agent": agent, "goal": goal, "files": files or []}
        if self.scenario == "budget":
            return "fs_list", {"path": "."}
        if self.scenario == "permission":
            if step == 0:
                return "python_run", {"path": "probe.py"}
            error = history[0][2].get("error", "UNEXPECTED_RESULT")
            return write("final.md", f"真实宿主权限结果：{error}\n") if step == 1 else finish("final.md", "权限拦截记录")
        if self.scenario != "full":
            content = "候选故意遗漏验收词串。\n" if self.scenario == "acceptance_failure" else "ROUTINE_READY\n[MOCK] 例行报告。宿主文件读写和检查真实执行。\n"
            return write("final.md", content) if step == 0 else finish("final.md", "演示候选")
        if role == "coordinator":
            delegated = [result for name, _, result in history if name == "delegate"]
            mappings = [entry for result in delegated for entry in result.get("mapping", [])]
            def path(original):
                return next(entry["path"] for entry in mappings if entry["original_name"] == original)
            if step == 0:
                return "ask_human", {"question": "演示需求澄清：是否合并连续空白、保留中文？可回答：是，并补充要求。等待时可给其他角色发送运行中消息。"}
            if step == 1:
                return delegate("researcher", "查找空白处理参考，交付 research.md；外部检索为模拟。")
            if step == 2:
                return delegate("coder", "实现 normalize，首次模拟测试失败后修复，交付实现和测试记录。", [path("research.md")])
            if step == 3:
                return delegate("reviewer", "审查实际交接代码；测试返回为模拟，交付 review.md。", [path("normalize.py"), path("implementation.md")])
            if step == 4:
                return delegate("coder", "[publish] 审查后申请模拟发布；拒绝则记录未发布。", [path("review.md")])
            if step == 5:
                return "message", {"to": ["human"], "text": "协作产物已交接。请查看文件及审批记录；测试与发布响应为 MOCK。"}
            if step == 6:
                ready = all(result.get("summary") == "READY" for result in delegated[1:])
                answer = history[0][2]
                return write("final.md", ("DEMO_READY" if ready else "DEMO_BLOCKED") + "\n模型、搜索、Python测试和Git发布均模拟；无脚本执行或真实发布。\n"
                             + "需求回应：" + json.dumps(answer, ensure_ascii=False) + "\n交接文件：\n"
                             + json.dumps(mappings, ensure_ascii=False, indent=2))
            return finish("final.md", "完整演示候选", [entry["path"] for entry in mappings][:16])
        handed = _handed(messages)
        if role == "researcher":
            if step == 0:
                return "web_search", {"query": "Python str.split whitespace normalization"}
            if step == 1:
                return write("research.md", "[MOCK] 参考数据，不是实时检索。\n" + history[0][2].get("stdout", "检索失败"))
            return finish("research.md", "READY")
        if role == "coder":
            publishing = any("[publish]" in (m.get("content") or "") for m in messages if m.get("role") == "user")
            if publishing:
                if step == 0:
                    return "git_publish", {"paths": ["normalize.py", "implementation.md"], "message": "Mock: normalize whitespace"}
                ok = history[0][2].get("ok") is True
                if step == 1:
                    return write("publish.md", "[MOCK] " + ("模拟发布已批准；无真实commit/push。" if ok else "APPROVAL_DENIED：未发布。"))
                return finish("publish.md", "READY" if ok else "BLOCKED")
            if not handed:
                return write("coder-message.md", "[MOCK] 已接收消息；无文件交接，不执行开发测试。") if step == 0 else finish("coder-message.md", "消息候选")
            denied = any(name == "python_run" and result.get("stderr") == "APPROVAL_DENIED" for name, _, result in history)
            if denied:
                if history[-1][0] != "fs_write" or history[-1][1]["path"] != "implementation.md":
                    return write("implementation.md", "APPROVAL_DENIED：测试未获批准，不能宣称通过。\n")
                return finish("implementation.md", "BLOCKED", ["normalize.py"])
            sequence = [
                ("fs_read", {"path": handed[0]["path"]}),
                write("normalize.py", BUGGY),
                ("python_run", {"path": "normalize.py"}),
                write("normalize.py", FIXED),
                ("python_run", {"path": "normalize.py"}),
                write("implementation.md", "[MOCK] 首次测试返回 AssertionError；已修改strip为split/join。第二次模拟返回3 checks passed。没有真实执行Python。\n"),
                finish("implementation.md", "READY", ["normalize.py"]),
            ]
            return sequence[min(step, len(sequence) - 1)]
        if role == "reviewer":
            code = next((item["path"] for item in handed if item["original_name"] == "normalize.py"), None)
            if code is None:  # Runtime message dispatch without a handoff.
                return write("review-message.md", "[MOCK] 已接收消息；无交接代码，无法审查。") if step == 0 else finish("review-message.md", "BLOCKED")
            if step == 0:
                return "fs_read", {"path": code}
            if step == 1:
                return "python_run", {"path": code}
            ok = history[1][2].get("ok") is True
            if step == 2:
                return write("review.md", "[MOCK] 审查脚本读取了真实交接文件；测试响应模拟。\n" + ("边界测试模拟通过。" if ok else "测试失败或审批拒绝，审查未通过。"))
            return finish("review.md", "READY" if ok else "BLOCKED")
        return write("message.md", "[MOCK] 已接收运行中消息。\n") if step == 0 else finish("message.md", "消息候选")


class MockBackends:
    """No network, subprocess, Python evaluation or Git side effects."""

    def __init__(self, ask):
        self.ask = ask

    @staticmethod
    def search(query):
        return "[MOCK SEARCH] fixture:python-str-split — str.split() combines whitespace boundaries; join rebuilds single spaces. Query: " + query

    def _approve(self, kind, root, paths, **details):
        files = WorkspaceTools(root)._files
        snapshot = {path: files.data(path) for path in paths}
        details.update(mock=True, paths=paths, hashes={path: hashlib.sha256(data).hexdigest() for path, data in snapshot.items()})
        answer = self.ask(kind, "[MOCK] 核对输入 hash；批准模拟响应请输入 yes，拒绝请输入 no。不会执行脚本或发布。", details)
        approved = (answer or "").strip().lower() == "yes"
        unchanged = all(files.data(path) == data for path, data in snapshot.items())
        return approved and unchanged, snapshot, "APPROVAL_DENIED" if not approved else "INPUT_CHANGED"

    def python(self, root, path):
        ok, snapshot, error = self._approve("python", root, [path], argv=["MOCK", "python", path], network=False)
        if not ok:
            return {"ok": False, "stdout": "[MOCK] 未生成测试响应。", "stderr": error}
        passed = snapshot[path].decode() == FIXED
        return {"ok": passed, "stdout": "[MOCK TEST] " + ("3 checks passed" if passed else "AssertionError: expected 'hello 中文'"),
                "stderr": "" if passed else "EXECUTION_FAILED", "returncode": 0 if passed else 1}

    def publish(self, root, paths, message):
        ok, _, error = self._approve("git", root, paths, remote="MOCK://no-remote", branch="demo", message=message)
        return {"ok": ok, "stdout": "[MOCK GIT] approved; no commit or push" if ok else "[MOCK GIT] not published",
                "stderr": "" if ok else error}
