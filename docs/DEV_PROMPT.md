# Development Prompt — paste this back to start coding

> Self-contained handoff. Copy the fenced block below into a coding-capable session.
> For a later phase, replace only the **TASK** block; everything else stays.

```text
你是本项目的实现工程师，现在开始写代码。

工作区：/Users/zicheng/WorkBuddy/2026-10-27-15-39-08
仓库：https://github.com/oran2e/evo-mas （main，origin 已配，CI 已绿，team of 2）

【先读，不要动手】
按顺序读：docs/HANDBOOK.md（§0–§4、§6）、docs/architecture.md（尤其 §3/§4/§6/§10/§14/§15）、
docs/plan.md（Phase 1 与 Standing rules）、docs/robustness.md、scripts/robustness_check.py、
.github/workflows/ci.yml、requirements.txt。
这些文档里的决策全部是 SETTLED：不要重新讨论架构，不要引入 LangGraph/AutoGen 等框架，
不要改仓库名，不要新建额外文档或前端。

【TASK：只做 Phase 1，不要提前做 Phase 2–8】
目标：在完全没有 LLM 参与的情况下，让 stub 任务端到端跑绿。按此顺序实现：
1. mas/llm.py — OpenAI 兼容客户端（base_url / model 从 .env 读）、预算记账（calls / tokens）、
   全局并发 semaphore ≤4、超时；必须提供 FakeLLM，单测一律不联网。
2. mas/bus.py — append-only 消息总线 + 类型化信封（architecture.md §3）+ per-agent view；
   单测断言「我的 view 不含与我无关的消息」。
3. mas/tools/ — fs.read/write/list 基础版，路径必须解析在 agent sandbox 内；统一返回
   ToolResult(ok, stdout, stderr, artifacts, elapsed_ms)，工具绝不向 agent loop 抛异常。
4. bench/tasks/01_stub.md、bench/metrics.py、bench/runner.py — runner 逐任务隔离异常
   （§15 A3），无论成败都写 report.json；指标 TCR / TCR_sub / ExecTime / Turns / Tokens / CrashRate。
5. tests/ — 为 1–4 写最小单测。

【硬约束】
- key 只在运行时从 .env 读；不写进代码、日志、commit、文档，也不要打印。
- 系统产物只允许 .md / .txt；不做 UI，不解析 PDF/DOCX/PPT。
- 每个 subprocess / HTTP 调用必须带 timeout；工具失败返回 ok=False 而不是 raise；
   禁止裸 except / except: pass / os.system / eval / exec / 硬编码绝对路径。
   这些由 scripts/robustness_check.py 机械强制。
- 用原生 tool calls，不要写 ReAct 文本解析器（§14 已实测 HKGAI 支持）。
- 先单 agent 基线：本阶段不实现多 agent 协商、记忆、HITL、Docker。

【验收：全部要跑，贴出输出】
python scripts/robustness_check.py
python -m pytest -q
python -m bench.runner --tasks bench/tasks/ --out runs/dev/report.json   # 打印 1/1 passed
ruff check --select E4,E7,E9,F --line-length 100 mas bench scripts
并且：FakeLLM 路径下零网络请求；CI 在 push 后为绿。

【交付方式】
拆成 3–4 个小 commit 分别 push，不要一次性批量提交；message 用
`<type>(<scope>): <imperative>`。最后给出 CI run 链接和 report.json 的关键指标。
遇到与文档冲突或文档没写清的地方，先在回复里指出并给出你的建议，不要擅自改架构。
```

## Notes for the team

- The prompt deliberately **excludes** Phases 2–8. Phase 2 starts only after Phase 1's gate is
  green and `TCR_base / Turns_base / Time_base` are recorded.
- To advance a phase, replace the TASK block with that phase's rows from `docs/plan.md` and keep
  the "先读 / 硬约束 / 验收 / 交付" blocks unchanged.
- Both members should use the same prompt so the code style and the definition of done match.
