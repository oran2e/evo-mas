# Evolutionary Multi-Agent Collaboration System — Architecture v0

> Status: draft, W1. Team: 2 people, broad shared ownership. Scope locked 2026-10-27.

## 0. Thesis

**A domain-general task executor that finishes unattended.** Given a natural-language task
and a workspace, it plans, delegates, calls tools, and produces a verifiable artifact — with
no human in the loop during grading.

Everything that does not raise *task completion rate* or lower *wall-clock time* is out of scope.

## 1. Design principles

1. **Verification over self-report.** An agent never decides a task is done; a predicate does.
2. **Deterministic coordination.** Free-form agent chatter is a view, not the control plane.
3. **Budget is a first-class resource.** Every call consumes from a global token/time budget.
4. **Isolation by default.** Each agent gets its own directory, cwd and env allowlist.
5. **Harness before agents.** The benchmark runner ships before the second agent does.

## 2. Runtime topology

```
                        ┌───────────────────────────────┐
   human (CLI / bot) ──▶│  Gateway  (1:1 and group)     │
                        └───────────────┬───────────────┘
                                        │
                                 ┌──────▼──────┐
                                 │  Message Bus │  append-only log, per-agent views
                                 └──────┬──────┘
                                        │
                            ┌───────────▼────────────┐
                            │  Orchestrator (L1)     │
                            │  decompose → award →   │
                            │  supervise → verify    │
                            └───┬────────┬───────┬───┘
                                │        │       │
                          ┌─────▼──┐ ┌───▼───┐ ┌─▼──────┐
                          │Worker A│ │Worker B│ │Worker C│   (L2, N specialists)
                          └───┬────┘ └───┬───┘ └─┬──────┘
                              │          │       │
                          ┌───▼──────────▼───────▼───┐
                          │  Tool layer (L3)          │
                          │  fs · shell · search · git│
                          └───┬───────────────────────┘
                              │
                          ┌───▼──────────────┐
                          │ Memory + Metrics  │  SQLite + artifacts
                          └──────────────────┘
```

Three layers, one bus. The group chat renders bus events; it does not drive them.

## 3. Message envelope

Every message on the bus is immutable and typed. No free-text control signals.

```json
{
  "id": "msg_7f3a",
  "ts": "2026-10-27T10:12:03Z",
  "from": "worker_b",
  "to": ["orchestrator"],
  "type": "BID | AWARD | PROGRESS | QUESTION | ANSWER | ARTIFACT | VERDICT",
  "task_id": "t3.2",
  "payload": {},
  "tokens": 812,
  "cost_ms": 2140
}
```

Rules:
- `type` is a closed enum. Free text lives only inside `payload`.
- Each agent's LLM context is assembled from **its own view**: messages where it is `from`/`to`,
  plus one rolling summary of the group conversation. Never the full transcript.
- Summary is regenerated every N messages by the orchestrator, not by each agent.

## 4. Task model

```python
Task(
  id, parent_id,
  goal: str,                    # one sentence, imperative
  done_when: list[Predicate],   # at least one, machine-checkable
  inputs: list[path],           # files the agent may read
  artifact: path,               # file that must exist on success
  budget: Budget(tokens, seconds),
  assignee: agent_id | None,
  status: PENDING | BIDDING | RUNNING | VERIFYING | DONE | FAILED
)
```

`done_when` predicate kinds — the entire vocabulary, keep it small:

| kind | args | meaning |
|---|---|---|
| `file_exists` | path | artifact written |
| `file_contains` | path, regex | required section present |
| `script_exits_zero` | path | code runs |
| `tests_pass` | path | pytest green |
| `no_conflict_marker` | path | output is not garbage |

**A task without `done_when` cannot be created.** The decomposer is prompted with this schema
and rejects its own output if any subtask lacks a predicate.

**Content predicate rule (amended 2026-11-05, robustness review F-04):** for any task that
declares an `artifact`, at least one predicate must inspect *content* — `file_contains`,
`tests_pass` or `no_conflict_marker`. `file_exists` alone is never sufficient: an empty or
garbage file would otherwise pass the decisive metric silently.

## 5. Delegation protocol (bounded Contract-Net)

### 5.0 Route first: single agent by default

Multi-agent adds failure surface *and* turns, and both graded metrics punish that. So the
orchestrator decides the **topology** before it decides the subtasks:

```
goal arrives
  ├─ one ToolLoop can plausibly finish it (single artifact, no parallelism) → 1 agent, no bidding
  ├─ ≥2 subtasks genuinely independent (can run concurrently)               → FAN-OUT (parallel wins time)
  └─ needs named specialisation (search-heavy vs code-heavy)                → SPECIALISTS + bidding
```

Rule: delegation is paid for only if `Time` improves or `TCR` improves on measured data.
See `plan.md` §Gate (Phase 3) for the test that decides whether multi-agent ships by default.

```
1. ANNOUNCE  orchestrator posts subtask + done_when + budget to all workers
2. BID       each worker returns {score: 0..1, cost_s, rationale(≤1 line)}   [no LLM debate]
3. AWARD     highest score above floor wins; ties broken by remaining budget
              → no bid above floor ⇒ orchestrator either splits finer (max depth 2) or does it itself
4. REPORT    assignee emits ARTIFACT + VERDICT; orchestrator runs predicates
```

Bounded on purpose:
- Max delegation depth **2**. Max total subtasks **12**. Max rounds **3**.
- Bidding is one LLM call per worker with a short prompt — not a negotiation loop.
- Termination = *no task in PENDING/BIDDING/RUNNING* **and** all predicates evaluated.
  Never "the model says we're done".

## 6. Tool contract

```python
@tool(name="shell.exec", timeout_s=120, max_output=8000)
def exec(cmd: str, cwd: str) -> ToolResult
```

Every tool returns `ToolResult(ok, stdout, stderr, artifacts, elapsed_ms)`. Never raise into
the agent loop — failures come back as `ok=False` with a one-line reason the agent can read.

| tool | guard |
|---|---|
| `fs.read/write/list/delete` | path must resolve inside the agent's sandbox; delete → trash dir, never unlink |
| `shell.exec` | timeout, output cap, no network by default, cwd locked to sandbox |
| `web.search` | 10 s timeout, 2 retries, returns top-k snippets only (never raw HTML) |
| `git.commit/push` | only the orchestrator holds the token; commit message templated |

Retries: max 2, exponential backoff, and a retry that would exceed the task budget aborts.

### Tool schema rules (from the open-model tool-calling literature — enforce these)

- **≤ 3 parameters per tool.** No nested objects; no `allOf`; no conditionals (they break
  strict-schema compilation on vLLM/DeepSeek-style endpoints).
- **Every parameter required.** Optional-ness is expressed with a nullable union and a sentinel
  value, never with omission.
- **Validation lives in the handler, not the grammar.** The model's job is to pick the tool and
  fill the arguments; ours is to reject bad values deterministically. A right-tool-wrong-arguments
  call *succeeds silently*, which makes it the highest-damage failure mode.
- **Errors are data.** Return `ok=False` with a one-line, machine-readable reason the model can
  act on. Never raise into the agent loop, never return a stack trace.
- Reuse stable schemas: first request with a new schema pays FSM-compile latency.
- Keep the live catalog small (well under ~20). Specialists expose different subsets, not
  one omniscient tool list.

Concrete consequence for our four tools: `fs.write(path, content)`, `shell.exec(command)`
(cwd is set by the runtime, never by the model), `web.search(query)`, `git.commit(message)`.
Every one has ≤ 3 flat parameters.

## 7. Sandbox & filesystem isolation

```
runs/<run_id>/agents/<agent_id>/
  workspace/     # the agent's cwd — nothing outside is readable
  scratch/       # temp, wiped per task
  memory.db      # this agent's private memory
```

- Isolation = subprocess with `cwd` set, env allowlist, `RLIMIT_AS`/`RLIMIT_CPU`.
- Docker is a **pluggable backend**, off by default. Reason: 1–2 s cold start per call destroys
  the execution-time metric. If used, one long-lived container per agent per run, not per call.
- The orchestrator is the only process that sees all workspaces; workers never read siblings'.

## 8. Memory & evolution

SQLite, one table, structured — not a transcript dump:

```sql
CREATE TABLE lesson (
  id INTEGER PRIMARY KEY,
  task_sig   TEXT,      -- normalised goal + tool set + artifact kind
  plan       TEXT,      -- JSON skeleton of subtasks that worked
  outcome    TEXT,      -- success | failure
  failure_class TEXT,   -- timeout | wrong_tool | bad_parse | hallucinated_path | predicate_miss
  lesson     TEXT,      -- one sentence, imperative, reusable
  embedding  BLOB,
  uses       INTEGER DEFAULT 0,
  wins       INTEGER DEFAULT 0
);
```

Evolution loop:
- **Write** after every task: one row, max ~200 tokens. Failure rows carry `failure_class`.
- **Retrieve** top-k by `task_sig` similarity (embedding; BM25 fallback), boosted by `wins/uses`.
- **Inject** into the planner prompt as: 2 successful plan skeletons + 2 anti-patterns. Hard cap.
- **Decay** lessons whose `wins/uses` ratio falls below 0.2 after 5 uses.

**Proof (graded):** ablation on a fixed 12-task set, memory ON vs OFF, same seed.
Report Δcompletion, Δturns, Δtokens. Without this number, "evolution" is an unfalsifiable claim.

## 9. Human-in-the-loop policy

```
confidence >= τ_high            → act, append decision to run log
τ_low <= confidence < τ_high    → ask, with an 8 s answer budget
confidence < τ_low              → do not act; re-plan once, then escalate to orchestrator
no answer within budget         → proceed on the most conservative assumption, log it
```

Every auto-decision is written to `runs/<id>/decisions.log` and surfaces in the report as
"assumptions made under grading". This is the HITL feature *and* the failure-mode evidence.

## 10. Metrics harness

```
TCR        = passed_tasks / total_tasks
TCR_sub    = passed_subtasks / total_subtasks
ExecTime   = wall clock, assignment → final artifact   (report p50, p95, max)
Turns      = LLM calls per task
Tokens     = prompt + completion per task
CrashRate  = runs that raised / total runs
```

`passed` means: all `done_when` predicates true **and** artifact exists **and** no unhandled
exception. Partial credit recorded separately, never folded into TCR.

Runner contract: `bench/runner.py --tasks bench/tasks/ --out runs/<id>/report.json`,
one JSON per task, aggregate at the end. Must be runnable before any agent exists —
stub agents are a valid first target.

## 11. Repo layout

```
mas/
  bus.py            # append-only log + per-agent views
  orchestrator.py   # decompose, award, supervise, verify
  agent.py          # worker loop: plan → act → observe → report
  llm.py            # HKGAI client, budget accounting, retry, tool-call adapter
  tools/            # fs.py shell.py search.py git.py (+ registry)
  memory/           # store.py retrieve.py
  hitl.py
bench/
  runner.py metrics.py tasks/          # md + yaml, no proprietary formats
docs/
  architecture.md  report.md  commits/ # commit-history screenshots
runs/               # gitignored
```

## 12. Open risks (ranked)

| # | risk | mitigation | check by |
|---|---|---|---|
| 1 | HKGAI tool-calling not OpenAI-compatible | probe `tools` param on day 1; fallback = JSON-in-text ReAct parser | W1 D1 |
| 2 | Endpoint/base-URL or model name wrong | `curl /v1/models` before writing code | W1 D1 |
| 3 | Orchestrator loops / never terminates | hard caps: depth 2, 12 subtasks, 3 rounds, global wall clock | W3 |
| 4 | Token budget blown by group chat | per-agent views + rolling summary | W2 |
| 5 | Memory worsens performance | ablation gate; ship memory only if Δ > 0 | W5 |
| 6 | Test-set tasks unlike our 12 | keep tasks deliberately heterogeneous (code + research + file ops) | W5 |

## 13. W1 checklist

- [x] `curl` the endpoint; confirm base URL, model id, and whether `tools` / `response_format` work
- [ ] `.env` + `.gitignore`; key never committed, never echoed in logs
- [ ] `llm.py` with budget accounting and a fake client for tests
- [ ] `bus.py` + message envelope, unit tested
- [ ] `bench/runner.py` + 1 trivial task, driven by a stub agent that writes a fixed file
- [ ] repo public, first commit **this week**, then daily

## 14. Endpoint probe — verified 2026-10-27

| item | result |
|---|---|
| base URL | `https://api1.hkgai.net/v1` (bare `/models` returns 404 — the `/v1` prefix is required) |
| model id | `t2_hkgai-v3_fp8_1m_e7`, `supported_endpoint_types: ["openai"]` |
| SDK | drop-in `openai` client with `base_url` override; no adapter needed |
| native tool calls | **works** — returns `tool_calls` with `finish_reason: "tool_calls"` |
| tool result round-trip | **works** — `role: "tool"` + `tool_call_id` resumes to `finish_reason: "stop"` |
| `response_format: json_object` | **works** — returns a bare JSON object |
| backend | vLLM 0.25.0, tp8, fp8 — batching under load will move latency |
| observed latency | ~1.5 s for a 368-token prompt / 61-token call |

Consequences for the design:
- Risk #1 and #2 are closed. **No ReAct text parser needed** — build directly on native tool calls.
- A 40-call run costs ~60 s of pure model time. Execution time is winnable if we keep turn count
  down, which makes `Turns` the metric to optimise (it appears in §10 for this reason).
- `reasoning` field exists but is null; do not rely on hidden CoT — ask for explicit plan fields.
- Latency is per-call, so **never fan out more than ~4 concurrent calls**; queue the rest and
  keep a global semaphore.

## 15. Robustness amendments — 2026-11-05

Full review and rationale in [`robustness.md`](robustness.md). These are **contract changes**,
not suggestions; they amend §4–§9 above where they conflict.

| # | amendment | amends |
|---|---|---|
| A1 | An artifact-bearing task needs ≥1 **content** predicate, not just `file_exists` | §4 |
| A2 | Each predicate runs with its own timeout. An exception or invalid regex yields `FAILED` for that task — it never propagates out of the verifier. Cap regex length; prefer substring matching. | §4, §10 |
| A3 | The benchmark runner contains failures **per task** (isolated `try/except` or subprocess). `report.json` is written even when the batch aborts. | §10 |
| A4 | A **run-level wall-clock deadline** is enforced in addition to per-task budgets and the four §5 caps. On expiry, kill and write the reason. | §5, §9 |
| A5 | `HITL_MODE=graded` sets the human-answer budget to **0 s** while still logging every conservative assumption; interactive mode keeps 8 s. | §9 |
| A6 | The git tool is **disabled in graded runs**, orchestrator-only and behind an explicit allowlist. `web.search` retries = 2, consistent with §6. | §6 |
| A7 | CI enforces timeouts, `ok=False` error returns, no swallowed exceptions, no absolute paths, no committed secrets — every push, from the first line of code. | §6, §7, §12 |

Machine-enforceable parts live in `scripts/robustness_check.py`; the rest are checked at the
Phase 2 / Phase 6 / freeze gates. **Re-review when Phase 2 lands.**

## 16. Phase 1 implementation clarification — 2026-11-13

The local P1 implementation deliberately executes no shell or untrusted code. Its
spawned workers provide deadlines and crash containment, **not** an OS security
sandbox. `cwd`, environment filtering and resource limits alone do not prevent a
process from reading outside its directory; an OS isolation backend remains a P2 gate.

For P1, artifact acceptance requires a nonempty regular UTF-8 file **and** a positive
literal `file_contains.text` predicate on that artifact. Conflict-marker absence is
only an additional integrity check, not sufficient positive evidence. Generated regex,
script and pytest predicates are rejected rather than executed without isolation.
The verifier reads complete bounded content rather than the agent-visible output cap.
This narrows §4 for P1; the full vocabulary remains a future target.

The runner processes `.md` tasks containing one JSON fence, labelled `split=smoke`.
Actions are scripted and model calls/tokens are zero. Fresh per-run/per-task directories,
task hashes and installed dependency versions are included in JSON evidence;
`TCR_sub` is null until subtasks exist. Task/run deadlines include worker startup and
allow a small bounded termination-cleanup overhead. Reports are atomically checkpointed
between tasks. Storage failures and abrupt process/OS termination cannot be guaranteed
recoverable; the last successfully written checkpoint remains the evidence.

No live endpoint revalidation, multi-agent improvement, memory gain or SOTA claim is
supported by these engineering smoke runs. See README for source-linked research
hypotheses and the required held-out evaluation protocol.

## 17. Phase 2 text-only vertical slice — 2026-11-13

`mas/agent.py` now implements the single-agent native-tool-call loop. Public prompt
fields are only goal, artifact and input filenames; expected predicate text and
scripted fake trajectories are not visible to the planner. All call IDs receive matching
OpenAI tool observations, and repeated IDs / excessive batches are rejected before
side effects. Independent verification runs after tool batches and plain final replies;
valid artifacts stop without paying for an extra final model turn. At most one explicit
repair is allowed after a premature no-tool finish; every attempt shares one budget.

`FileTools(writable_paths=(artifact,))` protects supplied inputs and prohibits undeclared
outputs. This is application-level file guarding, not an OS boundary. Shell, search,
git and executable predicates remain disabled. The five heterogeneous tasks include a
static code text patch, never code execution. Full P2 approval still requires a real
HKGAI baseline and an OS-isolated execution backend before enabling shell.

Runner modes are explicit: default `stub` only for smoke; `fake` requires a separate
fixture and development split; `live` requires `--allow-live` plus configured HKGAI
credentials. Invalid configuration produces an aborted report without a model request.
Repeated runs have separate workspaces. Mixed splits, duplicate IDs, input/artifact
collisions and model tasks containing stub actions are rejected.

The parent observes bounded progress snapshots containing calls, known usage and
trajectories; a hard task deadline terminates the worker. Requests still in flight on
kill have unknown total tokens, represented as null plus KnownTokens, not zero.
Synchronous SDK errors retain conservative reservations. The runner is sequential;
process-local model semaphore and bus are not distributed coordination. Fake token
counts are synthetic and replay TCR is an engineering regression only, not model
accuracy, an evolution ablation, or a SOTA claim.

