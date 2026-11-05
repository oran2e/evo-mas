# Project Handbook — Evolutionary Multi-Agent Collaboration System

> **Status:** living document · v0.1 · last updated 2026-11-05
> **Team:** 2 people (Zhang Zicheng + teammate TBC) · broad shared ownership, no strict split
> **Repository:** https://github.com/oran2e/evo-mas
> **Course:** NLP final project · presentation week 13
>
> Status legend used throughout: **SETTLED** = decided, do not re-litigate without new data ·
> **DRAFT** = direction agreed, details may change · **TODO** = intentionally empty, to be filled.

---

## 0. How to use this handbook

This is the **hub**, not the source of truth. It answers "what is this project, where are we,
and what do I do on Monday morning". Authoritative technical detail stays in the two documents
below; duplicating it here would create two versions that drift apart.

| I want to… | go to |
|---|---|
| understand *why* the project is framed this way | §1 Proposal, §2 Requirements decoded |
| check a contract, schema or design decision | §3 → [`architecture.md`](architecture.md) |
| know what to build next and when a phase is done | §4 → [`plan.md`](plan.md) |
| see the calendar and milestone line | §5 Roadmap |
| remember how we work day to day | §6 Working agreement |
| check what must be submitted | §7 Deliverables |
| fill in measured numbers at the end | §8 Metrics & report skeleton |
| see what is still undecided | §9 Open questions |

Reading paths: **new teammate** → §1, §2, §3, §6, then `architecture.md`.
**Before writing any code** → §4 Phase 1 + §6. **Writing the final report** → §8.

![Handbook information architecture — four blocks, ten chapters](figures/handbook-map.png)

*Figure: the handbook as a hub. Full-resolution map also on the `System Blueprint` canvas,
Sheet 3.*

> **TODO** — add a 3-minute onboarding note once a second member joins.

---

## 1. Proposal — SETTLED

### 1.1 One-paragraph pitch

We build a **domain-general, unattended task executor**. Given a natural-language goal and a
workspace, the system plans, routes, delegates, calls tools, and produces a verifiable `.md` /
`.txt` artifact — with no human present. Multiple heterogeneous agents, group chat, memory and
evolution are all in scope, but they are **means**, not the objective. The objective is measured
by two numbers: task completion rate and wall-clock time on a closed test set nobody has seen.

### 1.2 Problem

Multi-agent LLM frameworks chat convincingly and finish unreliably. MAST (NeurIPS 2025, 1,642
annotated traces across 7 frameworks) reports failure rates of **41%–86.7%**, dominated by
system-design faults (44.2%), inter-agent misalignment (32.3%) and verification/termination
faults (23.5%). The single largest failure mode is *step repetition* (15.7%). The same study
finds multi-agent gains over a single agent "often remain minimal", while two interventions —
tighter role specs (**+9.4%**) and one high-level objective verification step (**+15.6%**) —
improve success with the same model and no retraining.

Our assignment grades exactly the two things those failures damage. So the engineering problem
is not "how do we make agents talk", it is **"how do we make a run terminate with a correct
artifact, fast, when nobody is watching"**.

### 1.3 Thesis and hypotheses

> **Thesis.** Everything that does not raise completion rate or lower wall-clock time is out of scope.

| # | hypothesis | how we test it | status |
|---|---|---|---|
| H1 | Machine-checkable `done_when` predicates, evaluated by the orchestrator, raise completion rate | Phase 3 gate vs Phase 2 baseline | DRAFT |
| H2 | Single-agent-by-default routing is faster without hurting completion; fan-out must earn its keep | Phase 3 gate: `TCR_multi ≥ TCR_base` **and** `Time_multi < Time_base` | DRAFT |
| H3 | Structured lesson memory improves later runs on similar tasks | Phase 4 ablation, memory ON/OFF, same seed, 12 tasks | DRAFT |
| H4 | Bounded HITL (ask → 8 s → conservative assumption) preserves completion on a closed set | count of auto-decisions + TCR with HITL enabled | TODO |

Hypotheses may be **falsified**. A negative result with clean measurement is a valid finding
and goes in the report — see §8.4.

### 1.4 Scope and non-goals

**In scope:** 1:1 and group messaging, autonomous decomposition and delegation, HITL with
timeout degradation, per-agent memory and private sandboxes, search / filesystem / code
execution / git, a metrics harness, and a written architecture + performance report.

**Explicit non-goals:** elaborate frontend (spec: *no extra credit*), PDF/DOCX/PPT parsing or
generation (spec: `.md` / `.txt` only), model fine-tuning, OpenAI/Anthropic APIs (prohibited),
and free-form multi-agent debate as a coordination mechanism.

### 1.5 Success criteria

Primary: `TCR` and `ExecTime` on the closed Test Set. Internal: every Phase gate in §4 green,
every number in the report traceable to a `report.json`, and a commit history that is continuous
from day 1.

> **TODO** — one sentence on the intended contribution for the defence slide, once H1–H4 resolve.

---

## 2. Requirements decoded — SETTLED

What the spec says is not what the grader sees. This table drives every priority call.

| spec item | real weight | our response |
|---|---|---|
| Task Completion Rate | **decisive** | verifier predicates, artifact-exists rule, fast failure with reason |
| Execution Time | **high** | route single by default, cap turns, global semaphore ≤4 concurrent calls |
| Communication topologies (§2.1) | compliance | message bus with 1:1 and group *views*; views are not the control plane |
| Memory & isolation (§2.2) | compliance + report | SQLite lesson table + per-agent cwd/sandbox; ablation to prove the claim |
| Action space (§2.3) | compliance | 4 tools, all with timeout, output cap and `ok=False` on failure |
| User Interface (§2.5) | **zero** | CLI only |
| PDF / DOCX / PPT (§2.4) | **zero, prohibited** | markdown and plain text only |
| Commit history | **compliance risk** | daily commits from day 1; screenshots kept in `docs/commits/` |

### 2.1 Three contradictions in the spec

These are the traps that fail silently, only visible when the closed set runs.

1. **HITL vs. an empty room.** Agents are told to pause and ask humans; during grading there is
   nobody to answer. → our policy is *degrade, don't block* (§3.4).
2. **"Evolution" is unfalsifiable without a control.** "Learns from experience" remains a claim
   until an ablation shows a delta on identical tasks. → Phase 4 gate is a hard ship/no-ship.
3. **Group chat is O(n²) in context.** Every agent re-reading the full transcript exhausts the
   budget before the logic fails. → per-agent views + one rolling summary.

All three are architectural, not prompt-level, fixes.

### 2.2 Backbone constraint

`https://api1.hkgai.net/v1`, model `t2_hkgai-v3_fp8_1m_e7`. OpenAI-compatible, native tool
calls, JSON mode, ~1.5 s per call. Full probe results in Appendix A and `architecture.md` §14.
The practical consequence: **turn count is the metric that predicts execution time**, and
concurrency above ~4 queues. Neither can be fixed at the end.

---

## 3. System architecture — SETTLED (detail: `architecture.md`)

### 3.1 Design principles

1. **Verification over self-report.** An agent never declares a task done; a predicate does.
2. **Deterministic coordination.** Free-form chatter is a view, not the control plane.
3. **Budget is a first-class resource.** Every call draws from a global token/time budget.
4. **Isolation by default.** Each agent has its own directory, cwd and env allowlist.
5. **Harness before agents.** The benchmark runner exists before the second agent does.

### 3.2 Shape of the system

```
human (CLI/bot) → Gateway → Message Bus ──→ Orchestrator (L1)
                                             ├→ Worker A · B · C (L2, private sandboxes)
                                             └→ Tool layer (L3): fs · shell · search · git
                                                  └→ Memory + Metrics
```

Three layers, one append-only bus. Group chat renders bus events; it never drives them. Full
topology and the six-stage execution pipeline are drawn on the `System Blueprint` canvas page
(Sheets 1 and 2).

### 3.3 Six-stage execution pipeline

`01 INGEST → 02 ROUTE → 03 DECOMPOSE → 04 BID & AWARD → 05 EXECUTE → 06 VERIFY`

Three exits, every one terminating: **REPAIR** (predicate failed → re-plan once, ≤2 iterations),
**ASK** (below τ → 8 s → conservative assumption, logged), **STOP** (budget/deadline → fail fast
with a reason). Hard caps: retries 2 · delegation depth 2 · subtasks 12 · rounds 3.

**Route before decompose** is the most important line in the system: a single ToolLoop is the
default; fan-out is used only when ≥2 subtasks genuinely run concurrently; specialists are used
only when the specialisation can be named. Never fan out "because the assignment says multi-agent".

### 3.4 The five contracts

| contract | one-line rule | authority |
|---|---|---|
| Message envelope | immutable, typed (`BID/AWARD/PROGRESS/QUESTION/ANSWER/ARTIFACT/VERDICT`), free text only in `payload` | `architecture.md` §3 |
| Task model | `done_when` is mandatory; **no predicate ⇒ no task** | §4 |
| Tool | ≤3 flat required params, validation in handler, errors returned as `ok=False` data | §6 |
| Sandbox | `runs/<run_id>/agents/<id>/{workspace,scratch,memory.db}`, subprocess with cwd + rlimits; Docker pluggable, off by default | §7 |
| Memory | one SQLite `lesson` row per task, ~200 tokens, retrieve 2 successes + 2 anti-patterns, hard cap | §8 |

Predicate vocabulary is deliberately tiny: `file_exists`, `file_contains`, `script_exits_zero`,
`tests_pass`, `no_conflict_marker`.

### 3.5 Human-in-the-loop, restated

```
confidence ≥ τ_high          → act, log the decision
τ_low ≤ c < τ_high           → ask, 8 s budget
c < τ_low                    → do not act; re-plan once, escalate
no answer within budget      → most conservative assumption, log it
```

Every auto-decision lands in `runs/<id>/decisions.log` and surfaces in the report as
"assumptions made under grading". This turns the biggest completion-rate killer into evidence.

### 3.6 Decision records

| # | decision | reason | evidence | reversible? |
|---|---|---|---|---|
| D1 | verifier predicates, not self-report | largest single lever in MAST (+15.6%) | NeurIPS 2025 MAST | no |
| D2 | single-agent default, gated fan-out | MAS gains often minimal; both metrics punish extra turns | MAST + our baseline | yes, by gate data |
| D3 | subprocess isolation, Docker optional | 1–2 s cold start per call destroys ExecTime | endpoint probe | yes |
| D4 | native tool calls, no ReAct text parser | verified working on HKGAI | `architecture.md` §14 | no |
| D5 | memory ships only if ablation Δ > 0 | otherwise "evolution" is an unfalsifiable claim | Phase 4 gate | yes |
| D6 | own orchestration, no LangGraph/AutoGen | the graded artefact *is* the routing logic; frameworks hide it and lose context control | project scope | yes |

New decisions go here with a date. Do not silently change a SETTLED row.

---

## 4. Execution plan — SETTLED (detail: `plan.md`)

Eight phases, top to bottom, **each with a gate**. Do not start phase N+1 until phase N is green.

| phase | work | gate |
|---|---|---|
| P1 | repo, `llm.py` + budget + `FakeLLM`, `bus.py`, `bench/runner.py` | `python -m bench.runner` green with a **stub**, no LLM involved |
| P2 | single-agent vertical slice: fs + shell, tool loop, stub verifier | 5 self-written tasks pass. Record `TCR_base / Turns_base / Time_base` — **the control for the whole project** |
| P3 | `decompose()`, bidding, award, hard caps | `TCR_multi ≥ TCR_base` **and** `Time_multi < Time_base` on the same 5 tasks |
| P4 | SQLite lesson store, retrieval injection, decay | ablation on 12 tasks, memory ON/OFF, same seed; ship only if Δcompletion > 0 |
| P5 | confidence gate, 8 s budget, tool timeouts/retries | no unhandled exception reaches the agent loop |
| P6 | 12 heterogeneous tasks, MAST-labelled failures | top-3 failure classes each map to a concrete change |
| P7 | **Test Set freeze** | features frozen; every change has before/after `report.json` |
| P8 | report + defence | numbers before prose |

Standing rules: **both people work across the whole codebase, no fine-grained split** (only avoid
editing the same file at the same time) · **daily commits from both people, from day 1** ·
**any number in the report must come from `report.json`, never from memory**.

> Why P1 comes first: after the Test Set arrives there is no time to build measurement, and
> without a baseline you cannot tell a prompt improvement from luck.

---

## 5. Roadmap

> **Dates deferred (decision 2026-11-05).** The spec references a week-13 presentation, a Test
> Set released 3 weeks before the deadline, and a report due after week 13, which does not
> obviously line up with a "two-month" estimate. We are **not** resolving this now — weeks
> below stay relative to project start (2026-10-27). Only the **freeze line** matters operationally:
> once the Test Set lands, features stop. Replace this table when real dates are published.

| week | theme | milestone / evidence | status |
|---|---|---|---|
| W1 | Foundation | repo + remote live; endpoint probe; P1 harness green | **in progress** (repo/probe done, harness TODO) |
| W2 | Vertical slice + coordination | P2 baseline three numbers; P3 gate verdict; P4 memory v1 | TODO |
| W3 | Robustness | P5 HITL + tool guards; P6 12-task benchmark run #1 | TODO |
| W4 | Iteration | fix top-3 failure classes; benchmark run #2 with before/after | TODO |
| W5 | Freeze preparation | internal report draft; docs/commits screenshots started | TODO |
| T−3w | **Test Set released** | feature freeze; baseline run on Test Set within 48 h | — |
| T−2w | Robustness only | prompt/timeout fixes, each with measured before/after | TODO |
| T−1w | Ablation + report | memory ON/OFF numbers, failure-mode evolution section | TODO |
| Week 13 | Defence | slides + demo script | TODO |

**The freeze line is the single most important date in this table.** After it, no refactoring,
no new features, no "one more agent". Only changes that move a measured number.

> **TODO** — replace relative weeks with real dates; add the team-formation deadline
> ("team members finalised by the end of next week" per spec).

---

## 6. Working agreement — DRAFT

### 6.1 Daily loop

```
1. git pull
2. pick the single next unchecked item in the current phase (docs/plan.md)
3. implement only that item
4. run `python -m bench.runner` (or the unit test for the module)
5. commit with a conventional message; push
6. append one line to docs/decisions.md if a judgement call was made
```

A day with no commit is a day of missing evidence. Commit history is graded and **cannot be
reconstructed later** — bulk upload at the end is explicitly penalised.

### 6.2 Commit convention

`<type>(<scope>): <imperative, ≤72 chars>` — types: `chore`, `docs`, `feat`, `fix`, `refactor`,
`test`, `bench`, `perf`. Examples already in the log: `docs: architecture v0 with verified
HKGAI endpoint probe`, `chore: scaffold package layout, ignore .workbuddy`.

Scopes: `llm`, `bus`, `orch`, `tool`, `mem`, `hitl`, `bench`, `docs`. One logical change per
commit; no `misc` or `wip` on `main`.

### 6.3 Definition of done for a change

- the phase gate that this change serves is still green
- `report.json` regenerated if behaviour changed
- no secret, no absolute local path, no `.env` in the diff
- a one-line note in `docs/decisions.md` if a design decision moved

### 6.4 Security and compliance hygiene

- The HKGAI key lives only in `.env` (gitignored). `.env.example` is the committed template.
- Never echo the key in logs, prompts, screenshots, or commit messages. **Rotate at project end.**
- `runs/`, `logs/`, `.workbuddy/` are gitignored; generated artifacts are not deliverables.
- Only `.md` / `.txt` output from the system. No PDF/DOCX/PPT anywhere in the pipeline.

### 6.5 Two-person team — SETTLED

Team size is 2, which is inside the spec's preferred 2–4 range. No instructor confirmation
needed. Ownership is deliberately **broad**: both people work across runtime, orchestration,
memory and evaluation rather than splitting into silos. The only coordination rule is to avoid
concurrent edits to the same file.

The real grading risk is no longer team size, it is **commit distribution**: the spec requires
the history to prove that *every* member made significant contributions throughout the term.
Two people sharing everything only satisfies this if **both commit continuously from week 1**.
A history where one person has 90% of commits will read as one author plus a passenger.

Final documentation wording: "This submission was completed by a two-person team with shared
ownership across all modules; the commit history and decision log document the development
process."

> **TODO** — add the second member's name and GitHub handle to the header and to §7 once known.

### 6.6 Risk register

| # | risk | mitigation | check by |
|---|---|---|---|
| 1 | orchestrator loops / never terminates | depth 2, 12 subtasks, 3 rounds, global deadline | P3 |
| 2 | group chat blows the token budget | per-agent views + rolling summary | P2 |
| 3 | right tool, wrong arguments (silent corruption) | ≤3 flat params, validate in handler | P2 |
| 4 | memory makes things worse | ablation gate; do not ship if Δ ≤ 0 | P4 |
| 5 | Test Set unlike our 12 tasks | deliberately heterogeneous task set | P6 |
| 6 | lopsided commit history between the two members | both commit daily from W1; check `git shortlog -sn` monthly | W2 |
| 7 | deadline misread / roadmap on relative weeks | §9 Q1 — deferred until real dates are known | W2 |

### 6.7 CI gate — SETTLED

`.github/workflows/ci.yml` runs on every push and PR to `main`: secret/hygiene gate →
`robustness_check.py` → lint (once code exists) → pytest (once tests exist) → benchmark smoke
(once `bench/runner.py` exists) → artifact upload. The `deliver` job packages the docs bundle,
`commit-history.txt` and `contributors.txt` on every `main` push.

Checks that would fail on an empty repo are staged: they skip with a notice instead of failing,
and activate automatically as files land. Run locally before pushing:

```bash
python scripts/robustness_check.py     # from the Test Set freeze onward: --strict
gh run list --limit 5
```

A phase is not "done" until CI is green. Full findings: [`robustness.md`](robustness.md).

---

## 7. Deliverables & compliance

| # | deliverable | where | status |
|---|---|---|---|
| 1 | GitHub repository link | https://github.com/oran2e/evo-mas | **done** (2026-11-05) |
| 2 | Continuous commit history + screenshots | `docs/commits/` | in progress — start collecting now, not at the end |
| 3 | System Architecture Document | [`architecture.md`](architecture.md) + `HANDBOOK.md` §3 | draft v0 |
| 4 | Test Results & Performance Report | `docs/report.md` | **TODO** — skeleton in §8 |
| 5 | Week-13 presentation | `docs/slides/` | **TODO** |
| 6 | Working codebase with tools, memory, sandbox | `mas/`, `bench/` | **TODO** — Phase 1 next |
| 7 | Metric evidence (`runs/*/report.json`) | gitignored, referenced by report | **TODO** |

Commit-history screenshots: capture `git log --oneline --graph --all` with dates at W3, W6 and
submission, plus `git shortlog -sn` to show both authors. Keep raw PNGs in `docs/commits/`
(create that folder later, when the first screenshot is taken). A history with four commits from
one day followed by a bulk dump — or one author holding 90% of commits — is the exact pattern
the spec warns about.

---

## 8. Metrics & report skeleton — DRAFT / TODO

### 8.1 Metric definitions (SETTLED)

```
TCR        = passed_tasks / total_tasks
TCR_sub    = passed_subtasks / total_subtasks
ExecTime   = wall clock from assignment to final artifact  (report p50, p95, max)
Turns      = LLM calls per task        ← best predictor of ExecTime
Tokens     = prompt + completion per task
CrashRate  = runs that raised / total runs
```

`passed` = **all** `done_when` predicates true **and** artifact exists **and** no unhandled
exception. Partial credit is recorded separately, never folded into TCR.

Runner contract: `bench/runner.py --tasks bench/tasks/ --out runs/<id>/report.json`, one JSON
per task, aggregate at the end.

### 8.2 Report chapters (skeleton)

1. System overview and design rationale
2. Routing logic, delegation protocol, termination criteria
3. Memory / evolution mechanism and isolation
4. Evaluation setup: task set, seeds, hardware, endpoint
5. Results (tables below)
6. Failure-mode analysis, MAST-labelled
7. Memory evolution during testing (ablation)
8. Limitations and negative results
9. Reproducibility: commands, commit hash, environment

### 8.3 Result tables — **TODO, fill from `report.json` only**

| run | config | TCR | TCR_sub | Time p50 | Time p95 | Turns | CrashRate |
|---|---|---|---|---|---|---|---|
| B0 | single agent, no memory (control) | — | — | — | — | — | — |
| B1 | multi-agent, no memory | — | — | — | — | — | — |
| B2 | multi-agent, memory ON | — | — | — | — | — | — |
| T0 | Test Set, frozen build | — | — | — | — | — | — |

Ablation (memory ON vs OFF, same seed, 12 tasks): Δcompletion `—`, Δturns `—`, Δtokens `—`.
Ship decision: `—`.

### 8.4 Failure taxonomy

| MAST mode | our countermeasure | observed count | still failing? |
|---|---|---|---|
| step repetition | `max_turns`, done-fact ledger | — | — |
| unaware of termination | `done_when` + global deadline | — | — |
| reasoning–action mismatch | tool results returned verbatim | — | — |
| incomplete verification | separate verifier pass | — | — |
| premature termination | artifact existence mandatory | — | — |
| fail to ask clarification | `QUESTION` + confidence gate | — | — |

Narrative spine for the report: **baseline → multi-agent (with the honest gate result) →
memory ablation → failure-mode evolution**. Numbers before prose. If H2 or H3 is falsified,
say so — a measured negative result is stronger than a claimed positive one.

---

## 9. Open questions & next actions

| # | question | status (2026-11-05) |
|---|---|---|
| Q1 | Actual deadline / Test Set release / week-13 date | **deferred** — relative weeks are fine; only the freeze line matters operationally |
| Q2 | Is a solo submission acceptable? | **closed** — not applicable, team = 2 |
| Q3 | Any second member? | **closed** — yes, 2 people, broad shared ownership |
| Q4 | Final repo name? | **closed** — keep `evo-mas`, do not rename |
| Q5 | Keep `slide-outline.md`? | **closed** — leave untracked, do not add new scaffolding files for now |
| Q6 | τ_high / τ_low initial values? | open — P5 |
| Q7 | Second member's name and GitHub handle | open — needed for §7 commit-history evidence |

**Next three actions, in order**

1. Land CI/CD + the robustness review (`docs/robustness.md`), confirm the first Actions run is green.
2. Start Phase 1: `llm.py` (budget accounting + `FakeLLM`) → `bus.py` → `bench/runner.py` with
   one stub task, until `python -m bench.runner` prints `1/1 passed`.
3. Both people commit and push continuously; do not batch.

---

## Appendix A — Verified endpoint probe (2026-10-27)

| item | result |
|---|---|
| base URL | `https://api1.hkgai.net/v1` — the `/v1` prefix is required; bare `/models` returns 404 |
| model | `t2_hkgai-v3_fp8_1m_e7`, `supported_endpoint_types: ["openai"]` |
| SDK | drop-in `openai` client with `base_url` override; no adapter layer |
| native tool calls | works (`tool_calls`, `finish_reason: "tool_calls"`) |
| tool result round-trip | works (`role: "tool"` + `tool_call_id` → `stop`) |
| `response_format: json_object` | works |
| backend / latency | vLLM 0.25.0 · tp8 · fp8 · ~1.5 s for 368 in / 61 out |

Consequences: no ReAct text parser needed; `reasoning` is null so do not rely on hidden CoT;
never fan out more than ~4 concurrent calls; a 40-call run costs ~60 s of pure model time.

## Appendix B — Document map

| file | role | authority |
|---|---|---|
| `README.md` | 30-second entry point | links only |
| `docs/HANDBOOK.md` | **this file** — hub, proposal, process, deliverables, report skeleton | process |
| `docs/architecture.md` | contracts, schemas, topology, probe results | **technical** |
| `docs/plan.md` | phases, gates, research findings | **schedule** |
| `docs/decisions.md` | chronological decision log (D0–D14) | history |
| `docs/robustness.md` | robustness review, findings, CI coverage map | **technical review** |
| `scripts/robustness_check.py` | machine-enforceable robustness rules | **gate** |
| `.github/workflows/ci.yml` | verify + deliver jobs | **gate** |
| `requirements.txt` | pinned runtime + dev dependencies | reproducibility |
| `docs/report.md` | final performance report | TODO — skeleton in §8 |
| `docs/commits/` | commit-history screenshots | create when first captured |
| `System Blueprint` canvas Sheets 1–3 | runtime topology, execution pipeline, handbook map | visual |

## Appendix C — Glossary

- **TCR** — task completion rate · **ExecTime** — wall clock from assignment to final artifact
- **`done_when`** — machine-checkable predicate list attached to every task
- **HITL** — human-in-the-loop · **MAST** — Multi-Agent System Failure Taxonomy (NeurIPS 2025)
- **Contract-Net** — announce → bid → award protocol, here bounded to one round
- **lesson** — one structured memory row: `task_sig → plan / outcome / failure_class / lesson`
- **freeze line** — 3 weeks before submission; after it, only measured robustness fixes
