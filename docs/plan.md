# Execution Plan — end to end

> Companion to `architecture.md`. Follow phases top to bottom; each has a **gate**.
> Do not start phase N+1 until phase N's gate is green. Two of these phases exist
> specifically because research says skipping them is how multi-agent systems fail.

当前执行顺序固定为 **baseline → 隔离与审批 → multi-agent → memory / evolution**。
保持现有原生 tool-call 框架，不换框架、不做前端。先重复单 agent baseline 并做同预算反馈对比；
在启用 shell/code execution 前完成 OS 隔离和审批门禁，再验证 multi-agent，最后评估记忆与演化。
下文阶段是路线图，不代表所有能力已实现；历史测试数量不代表当前 HEAD。

## The two research findings that changed the design

**F1 — MAST (NeurIPS 2025, 1,642 annotated traces across 7 frameworks).**
Failure rates of 41%–86.7%. Failures split: system design 44.2%, inter-agent misalignment
32.3%, verification/termination 23.5%. Single largest mode is **step repetition (15.7%)**,
followed by **unaware of termination conditions (12.4%)** and **reasoning–action mismatch (13.2%)**.
Reported interventions: tightening role specs **+9.4%** success; adding one high-level
task-objective verification step **+15.6%** — same underlying model, no retraining.

→ Our `done_when` predicates and the verifier gate are not decoration; they are the largest
single lever in the paper. The bounded delegation caps are the second.

**F2 — MAS often barely beats a single agent.**
The same study notes multi-agent gains "often remain minimal compared to single-agent
frameworks or simple baselines". Given our two graded metrics are *completion rate* and
*wall-clock time*, and multi-agent adds both failure surface and turns, this is decisive:

→ **The orchestrator must route single-agent by default and fan out only when it pays.**
This becomes the headline routing logic in the architecture doc:

```
goal arrives
  ├─ single ToolLoop can plausibly do it (≤1 artifact, no parallelism)  → ONE agent
  ├─ subtasks genuinely independent (≥2 can run concurrently)           → FAN-OUT
  └─ requires specialisation we can name (search-heavy vs code-heavy)   → SPECIALISTS
```

上述路由是目标设计。当前关键词仅为启发式，尚不能证明子任务独立；实际子任务调度仍串行，
竞标候选仅为标签，使用相同 LLM 执行器。fan-out 控制流不能作为并行执行或加速证据，
`--multi-agent` 默认关闭，须以同预算 live 对比验证收益。

## Phase 1 — Harness before agents (Day 1–2)

| # | task | acceptance |
|---|---|---|
| 1.1 | repo init, `.env`/`.gitignore`, key never committed | `git status` clean of `.env`; `runs/` ignored |
| 1.2 | `llm.py`: OpenAI client with `base_url`, **budget accounting**, `FakeLLM` for tests | unit test asserts token + call count |
| 1.3 | `bus.py`: append-only log, typed envelope, per-agent views | unit test asserts my view excludes unrelated msgs |
| 1.4 | `bench/runner.py` + 1 stub task that writes a fixed file | prints `report.json`, 1/1 passed |

**Gate:** `python -m bench.runner` green with a stub that has no LLM in it.

Why first: after Test Set arrives there is no time to build measurement. And without a
baseline you cannot tell a prompt improvement from luck.

## Phase 2 — Single-agent vertical slice (Day 3–5)

- 当前工具为 `fs.read/write/list`；`shell.exec` 仍待 OS 隔离及审批门禁，timeout、输出上限、cwd 和路径限制不等于 OS 隔离
- agent loop on native tool calls, `max_turns` hard cap, no debate, no memory yet
- predicates evaluated by a stub verifier

**Gate:** 5 self-written tasks pass with the single agent. Record `TCR_base`, `Turns_base`,
`Time_base`. **This number is the control for the whole project.**

## Phase 3 — Multi-agent, and the honest test (Day 6–9)

- ✅ `mas/orchestrator.py`: routing (single by default, fan_out for parallel markers),
  decompose via structured output, bounded Contract-Net (depth 2 / 12 subtasks / 3 rounds)
- ✅ opt-in `--multi-agent` runner flag; single-agent baseline unchanged
- 历史记录：52 项单元测试涉及路由、分解校验、竞标、授标、fan-out 与错误路径；不是当前 HEAD 的通过数
- ⬜ Live gate: `TCR_multi >= TCR_base` **and** `Time_multi < Time_base` on the 15-task pool

**Gate:** `TCR_multi >= TCR_base` **and** `Time_multi < Time_base` on the same 15 tasks.
If it fails, do **not** ship multi-agent by default — ship the router from F2 that falls back
to single, and write that finding into the report. Shipping a worse architecture because the
assignment says "multi-agent" is how you lose both metrics.

## Phase 4 — Memory & evolution (Day 10–12)

- SQLite `lesson` table, write one row per task (~200 tokens max)
- retrieve top-k by `task_sig`, inject 2 plan skeletons + 2 anti-patterns, hard cap
- decay lessons whose win-rate collapses

**Gate:** ablation on the same 12 tasks, memory ON vs OFF, same seed. Ship memory only if
Δcompletion > 0. If negative, that is still a publishable finding — write it up.

## Phase 5 — HITL & robustness (Day 13–15)

- confidence gate with `τ_high` / `τ_low`, 8 s answer budget, conservative fallback
- every auto-decision appended to `runs/<id>/decisions.log`
- tool-level: timeouts everywhere, retries ≤2 with exponential backoff, never raise into
  the agent loop — return `ok=False` with a one-line reason

## Phase 6 — Self-benchmark & failure taxonomy (Day 16–20)

- 12 tasks, deliberately heterogeneous: file ops / code write+run / web-supported write-up
- label every failure with a MAST-style class (see table below)
- report top-3 classes; each must map to a change in the next iteration

| MAST mode | our countermeasure |
|---|---|
| step repetition (15.7%) | `max_turns`, done-fact ledger, no re-announce of finished work; **P2 addition (2026-11-15)**: passive `stall_events` telemetry plus an opt-in `--stall-limit` abort, and `--feedback-mode structured` answer-free diagnostics. Observed in the first live baseline (2 tasks hit the call cap after repeated rewrites) and in the scripted patch fixture's plain-text `done` turn. Opt-in only; live ablation under matched budgets is still pending |
| unaware of termination (12.4%) | `done_when` predicates + global deadline |
| reasoning–action mismatch (13.2%) | every tool result returned verbatim to the model; no silent handling |
| no/incomplete verification (8.2%) | verifier is a separate pass with its own predicate list |
| premature termination (6.2%) | artifact existence is mandatory before DONE |
| fail to ask clarification (6.8%) | `QUESTION` message type + confidence gate |

**Evaluation protocol gate（更正 2026-11-16 的解释）。** `bench/splits.py` 的 schema v2
拒绝错误 v1；加载时验证 digest 并从分配重算 metadata，runner 再绑定实际任务 SHA-256 / family。
仅修改 metadata 后重签 digest 不能通过语义校验。15 个公开开发任务分属 5 个 family、每族 3 个；
等比 (1/3, 1/3, 1/3) 是 **task-ID-disjoint within-family stratified**，每族 1/1/1，
总计 5/5/5。各 split 共享全部 5 个 family，因此 `task_disjoint=True`、
`family_disjoint=False`、`template_disjoint=None`（未验证）、`all_splits_nonempty=True`。
默认 0.6/0.2/0.2 每族 2/1/0，总计 10/5/0，heldout 为空。

`--split-manifest ... --split ...` 限制运行选择；`heldout_locked` 只是策略标签，
并非已实现的防泄漏保证。公开开发任务无论如何重新分配都不是独立 holdout，
未来独立评估仍需未参与开发的任务、冻结流程与防泄漏验证。`bench/stats.py` 可用于 seeded
bootstrap 区间与同预算配对差值；单次重复不能估计区间。协议接线不能作为模型准确率证据。

## Phase 7 — Test Set freeze (≈ W6)

Features frozen. Only: timeouts, fallbacks, prompt fixes that move a measured number.
Every change must come with before/after `report.json`. No refactoring after day 1 of this phase.

## Phase 8 — Report & defence (W7–W8)

Narrative spine: baseline → multi-agent (with the honest gate result) → memory ablation →
failure-mode evolution. Numbers before prose.

## 2026-11-19 pre-merge review evidence

Current local revision (before commit): 687 pytest tests passed; Ruff E4/E7/E9/F,
`git diff --check`, and strict robustness gate passed. Stub smoke passed 1/1;
15-task FakeLLM baseline and structured-feedback replays each passed 45/45 over
three repetitions; actual fan-out fixture passed 1/1. These are offline engineering
checks, not live model accuracy or generalization evidence. Independent read-only
source review found no confirmed merge blocker in split semantics, manifest/task
binding, artifact permissions, deadline accounting, or top-level acceptance.

Known limits remain: task parsing and hashing are not an atomic filesystem snapshot;
manifest validation does not replay the seed/ratio allocation algorithm; custom
verifiers remain a caller trust boundary; filesystem restrictions are not OS isolation.
Merge still requires fresh CI for the submitted HEAD, followed by main verification.

## 2026-11-19 main baseline and execution-gate status

PR #1 merged after fresh CI on `b11bb54` (run 44486637812). Main `edf2508`
passed a fresh local 687-test run and its own CI (44487479242).
The real plain single-agent baseline on that frozen main used 15 public development
tasks, three repetitions, 8 calls/turns and 32,000 tokens per task. It completed
19/45 checks (42.22%), 231 calls, 485,621 provider-reported tokens, zero crashes,
and 636.43 seconds overall. Failure counts: 12 predicate misses, 5 budget limits,
9 turn limits. This is a development baseline, not independent holdout evidence.
Source: local `runs/review-20261119/baseline-live-main-configured.json`.

The follow-up branch adds `mas/approval.py` and `mas/execution.py`: host-only,
one-attempt approvals bind exact argv, image digest, task identity, resource limits
and input bytes. Docker runs with no network, non-root, read-only root/input mount,
capabilities removed, bounded output and explicit cleanup. No Agent tool is exposed,
no writable workspace or artifact recovery is provided, and no host fallback exists.
Offline validation: 798 tests, scoped Ruff and strict robustness gate passed;
independent source review found no confirmed blocker within this limited boundary.
**Actual Docker isolation acceptance is BLOCKED: the local daemon is unavailable.**
Do not enable execution or advance the multi-agent/memory gates on mock tests alone.
Memory remains unimplemented; multi-agent remains opt-in and serial.

## Standing rules

- Two people, broad shared ownership — no fine-grained directory split. Only avoid editing the
  same file simultaneously.
- **Both** people commit daily from day 1 — the commit history must show significant
  contributions from every member, and it cannot be reconstructed later.
- Any number in the report must come from `report.json`, never from memory.
- CI must be green on `main` before a phase is called done (see `.github/workflows/ci.yml`).
