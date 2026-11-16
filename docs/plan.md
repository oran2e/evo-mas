# Execution Plan — end to end

> Companion to `architecture.md`. Follow phases top to bottom; each has a **gate**.
> Do not start phase N+1 until phase N's gate is green. Two of these phases exist
> specifically because research says skipping them is how multi-agent systems fail.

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

Never fan out "because multi-agent is the assignment". Every fan-out must be paid for
in lower wall-clock time, and we measure it.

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

- tools: `fs.read/write/list`, `shell.exec` (timeout, output cap, cwd locked)
- agent loop on native tool calls, `max_turns` hard cap, no debate, no memory yet
- predicates evaluated by a stub verifier

**Gate:** 5 self-written tasks pass with the single agent. Record `TCR_base`, `Turns_base`,
`Time_base`. **This number is the control for the whole project.**

## Phase 3 — Multi-agent, and the honest test (Day 6–9)

- ✅ `mas/orchestrator.py`: routing (single by default, fan_out for parallel markers),
  decompose via structured output, bounded Contract-Net (depth 2 / 12 subtasks / 3 rounds)
- ✅ opt-in `--multi-agent` runner flag; single-agent baseline unchanged
- ✅ 52 unit tests (routing, decompose validation, bidding, award, fan-out e2e, error paths)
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

**Evaluation protocol gate (2026-11-16).** Before P4 optimisation, use
`bench/splits.py` to build a seed-reproducible, digest-validated manifest and
`bench/runner.py --split-manifest ... --split ...` to keep held-out tasks frozen
(no reflection, memory retrieval or prompt evolution). Report seeded bootstrap
intervals and paired same-budget deltas via `bench/stats.py`; a single repeat has
no estimable interval. The pool was expanded to 15 tasks (3 per family) on
2026-11-16, so equal-split ratios (1/3, 1/3, 1/3) now yield `family_disjoint=True`
with a 5/5/5 split. The default 0.6/0.2/0.2 ratios still produce heldout=0 at this
pool size, so equal ratios must be used explicitly. This is protocol plumbing, not
model-accuracy evidence.

## Phase 7 — Test Set freeze (≈ W6)

Features frozen. Only: timeouts, fallbacks, prompt fixes that move a measured number.
Every change must come with before/after `report.json`. No refactoring after day 1 of this phase.

## Phase 8 — Report & defence (W7–W8)

Narrative spine: baseline → multi-agent (with the honest gate result) → memory ablation →
failure-mode evolution. Numbers before prose.

## Standing rules

- Two people, broad shared ownership — no fine-grained directory split. Only avoid editing the
  same file simultaneously.
- **Both** people commit daily from day 1 — the commit history must show significant
  contributions from every member, and it cannot be reconstructed later.
- Any number in the report must come from `report.json`, never from memory.
- CI must be green on `main` before a phase is called done (see `.github/workflows/ci.yml`).
