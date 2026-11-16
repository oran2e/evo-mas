# Evolutionary Multi-Agent Collaboration System

[![CI/CD](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml/badge.svg)](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml)

NLP final project — a domain-general task executor that finishes unattended.
Repository: https://github.com/oran2e/evo-mas · Team of 2

## Start here

- **Project handbook** (proposal, roadmap, how we work, deliverables, report skeleton):
  [`docs/HANDBOOK.md`](docs/HANDBOOK.md)
- **System architecture** (contracts, schemas, topology, endpoint probe):
  [`docs/architecture.md`](docs/architecture.md)
- **Execution plan** (8 phases, each with a gate): [`docs/plan.md`](docs/plan.md)
- **Decision log**: [`docs/decisions.md`](docs/decisions.md)
- **Robustness review**: [`docs/robustness.md`](docs/robustness.md)
- **Development prompt** (paste into a coding session to start a phase):
  [`docs/DEV_PROMPT.md`](docs/DEV_PROMPT.md)

## Before pushing

```bash
python scripts/robustness_check.py   # secrets, timeouts, swallowed errors, isolation
gh run list --limit 5               # CI status
```

CI (`.github/workflows/ci.yml`) runs the same gate on every push/PR, then packages the docs
bundle, commit history and contributor stats as artifacts.

## Backbone

`https://api1.hkgai.net/v1`, model `t2_hkgai-v3_fp8_1m_e7`. Native OpenAI tool calling,
verified 2026-10-27 — see `docs/architecture.md` §14.

## Setup

```bash
python -m venv .venv
# Activate .venv using your platform's standard command, then:
python -m pip install -r requirements.txt
python -m pytest -q                 # offline; network connections are rejected
python -m bench.runner --tasks bench/tasks/ --out runs/dev/report.json
# Live runs are opt-in: copy .env.example to .env and fill in your own HKGAI key.
# .env is gitignored; offline smoke and fake replay require no credentials or network.
```

## Status

| phase | status |
|---|---|
| P0 endpoint probe | done |
| P1 harness before agents | implemented locally — offline acceptance results below; remote CI unverified |
| P2 single-agent slice | text-only tool loop and first live five-task baseline (2/5 under strict predicates); opt-in structured feedback + stagnation telemetry (2026-11-15), deterministic evaluation-split protocol (2026-11-16), and 15-task pool (3 per family) enabling family-disjoint splits (2026-11-16); shell/OS-isolation gate still pending |
| P3 multi-agent + gate | orchestrator implemented (routing + bounded Contract-Net), opt-in `--multi-agent` flag; live comparison gate not yet passed |
| P4 memory & evolution | pending |
| P5 HITL & robustness | pending |
| P6 self-benchmark | pending |
| P7 Test Set freeze | pending |
| P8 report & defence | pending |

> All document outputs are `.md` / `.txt` only. No frontend work is planned.

### Phase 1 implementation boundaries

- `mas/llm.py`: native tool-call adapter, deadline/token/call budgets, ≤4 global
  concurrent model requests, and scripted `FakeLLM`. Live requests require explicit
  HKGAI configuration; tests never use a live endpoint.
- `mas/bus.py`: append-only typed messages and explicit per-agent recipient views.
- `mas/tools/fs.py`: bounded text read/write/list, strict arguments and relative paths;
  writes are restricted to `.md`/`.txt`. No shell, network, git or deletion tools.
- `bench/runner.py`: spawned task workers, task/run deadlines, atomic checkpoints,
  fresh workspaces, positive artifact-content predicates, failure traces and task hashes.
  JSON metrics are evidence files, not agent-produced document artifacts.
- Only literal `file_contains.text`, `file_exists`, and `no_conflict_marker` predicates
  run in P1. Regex, script execution and pytest predicates are rejected until a proper
  isolation backend exists. `no_conflict_marker` alone cannot satisfy artifact content.
- File path guards are **not OS-level isolation**. No untrusted code is executed in P1;
  changing `cwd` alone would not make shell execution safe.
- The included task is **scripted smoke**, not an LLM benchmark. `Turns=Tokens=0`,
  `TCR_sub=null` (no subtasks yet). Reported time includes worker startup.

### Phase 2 text-only single-agent baseline

`mas/agent.py` now runs native tool calls with real filesystem effects. Tool errors
return as observations; independent verification, not a model self-report, decides
completion. A successful artifact stops immediately without an extra final model call.
A premature plain-text finish can request **one repair**, using the same call/token/time
budget. Turn limits, duplicate tool IDs, malformed replies and oversized batches fail
boundedly. The agent can write only the declared artifact; input files stay read-only.

The planner sees only goal, artifact and input filenames. Expected predicate text and
fake fixtures are never placed in its prompt. Verifier feedback identifies failed
kinds/paths without supplying expected answers. Current predicates are literal text
checks: they can reject valid alternative formatting and do not prove semantic or
executed-code correctness. The code-patch task is explicitly static, not a code test.

```bash
# From the repository root, after activating .venv:
python -m bench.runner --backend fake --tasks bench/tasks/development --fixture bench/fixtures/development.json --repeats 3 --out runs/phase2/baseline-fake.json
# Controlled fault-injection replay, not a model ablation; nonzero exit is expected:
python -m bench.runner --backend fake --tasks bench/tasks/development --fixture bench/fixtures/development.json --repeats 3 --max-repairs 0 --out runs/phase2/no-repair-fake.json
# Real HKGAI run is opt-in and requires your own gitignored .env:
python -m bench.runner --backend live --allow-live --env-file .env --tasks bench/tasks/development --out runs/phase2/baseline-live.json
```

Defaults per task: 8 turns / 8 model calls / 32,000 tokens / 1 repair; task and run
wall deadlines apply. `--repeats` uses fresh workspaces. `--backend fake` requires
separate scripted responses and accepts development tasks only. Live mode never falls
back to fake if configuration is absent. A killed/in-flight request has unknown total
usage (`Tokens=null`, with `KnownTokens` separately); it is never silently counted zero.
Native usage is recorded normally; failed SDK attempts use conservative reservations.
Tasks run sequentially, so the process-local four-request cap is not advertised as a
cross-process scheduler. Progress keeps bounded trajectories for later failure analysis.

Five task families cover information integration, quantity arithmetic, deduplication,
Chinese writing constraints and static code patching. They are **development fixtures**,
not an independent test set. Fake replies have prewritten outputs and synthetic usage;
repeating them does not establish generalisation, uncertainty or real API cost.

### Task pool expansion (2026-11-16)

The development pool was extended from 5 to **15 tasks** (3 per family) so that
`bench/splits.py` can produce a **family-disjoint** manifest with equal-split ratios
(1/3, 1/3, 1/3). With 3 tasks per family, each family contributes exactly one task
to each of development, selection and heldout, yielding a 5/5/5 split with
`family_disjoint=True` and no underpopulated families. The default 0.6/0.2/0.2
ratios still yield `family_disjoint=False` at this pool size (2/1/0 per family),
so equal-split ratios must be used explicitly until the pool grows further.

All 15 tasks have scripted fake fixtures. The 12 non-patch tasks pass in 2 calls
each; the 3 static-code-patch tasks pass in 4 calls each (initial incomplete write,
plain-text `done`, repair, corrected write). The `--max-repairs 0` replay drops
exactly the 3 patch tasks (36/45 passed), matching the original 5-task pattern
scaled to the larger pool.

### First live baseline (2026-11-13, one pass, not SOTA evidence)

An authorized native tool-call probe succeeded: **1 request, 726 provider-reported
tokens**, with the artifact independently verified. The first live five-task development
run then produced **2/5 passed** with `t2_hkgai-v3_fp8_1m_e7`: 33 model calls, 74,980
provider-reported tokens, `CrashRate=0`, `TCR=0.4`, p50 26.1 s. Two tasks exhausted the
8-call/turn cap after repeated rewrites; one ended on a strict literal `file_contains`
miss. The verifier reports only failed predicate kinds/paths, never expected text, so
the model receives deliberately coarse repair feedback. Raw evidence stays in the
gitignored `runs/phase2/baseline-live.json`; no credential is stored in the repository.

This is a **single pass over development fixtures** with substring predicates: no
uncertainty intervals, no held-out test set, no multi-agent or evolution comparison,
and no claim of SOTA or generalisation. It is the baseline that those later experiments
must beat under matched budgets.

### Verification-aware repair (opt-in ablation, 2026-11-15)

The first live baseline exposed MAST's largest failure mode directly: two tasks kept
rewriting until the 8-call cap with an unchanged set of failing checks. The verifier
already reports failures without expected text, but the feedback was too coarse for the
model to tell *what kind* of failure it was. Two switches are now available, both
**off by default so the recorded baseline stays reproducible**:

| switch | default | effect |
|---|---|---|
| `--feedback-mode structured` | `plain` | adds `diagnostics` + a static `guidance` string to verification feedback |
| `--stall-limit N` | `0` (off) | aborts after N consecutive verifications whose failed-check set is unchanged (`failure_class=stalled`) |

`diagnostics` contains only counters and predicate **kinds** derived from the already
sanitized predicate list: failed/total check counts, sorted `failed_kinds`,
`artifact_state` (`present` / `empty_or_missing` / `unknown`), `repeated_write`,
`unchanged_failures`, remaining calls and turns. `guidance` is assembled from fixed
Chinese templates. Expected predicate text, fixture responses and raw verifier
`reason` fields never enter the transcript; write digests are short one-way hashes
that never include content. `artifact_state=unknown` is reported when the verifier
exposes no `artifact_nonempty` predicate, rather than reading the file behind the
verifier's back. `checks` keeps its exact original shape, and in `plain` mode the
feedback payload is byte-for-byte identical to the recorded live run.

The stagnation signal is **passive telemetry** in every mode (`stall_events`,
`repeated_writes`, `StallEvents`, `RepeatedWrites`, `StalledTasks` in the aggregate);
only the abort is gated. It detects *no verifier progress*, not semantic similarity —
a rewrite that changes wording but fails the same checks is still "stalled". That is
deliberately conservative and must be validated on live tasks before being enabled
by default.

```bash
# Matched-budget ablation pair (development fixtures only, no live credentials):
python -m bench.runner --backend fake --tasks bench/tasks/development \
  --fixture bench/fixtures/development.json --repeats 3 --out runs/phase2/replay-plain.json
python -m bench.runner --backend fake --tasks bench/tasks/development \
  --fixture bench/fixtures/development.json --repeats 3 \
  --feedback-mode structured --stall-limit 2 --out runs/phase2/replay-structured.json
```

**These replays are plumbing checks, not evidence of improvement.** Scripted fake
replies do not read feedback, so both arms return the same 15/15. In the offline unit
test with a deliberately repeated write, the abort saves one model call; that is a
demonstration of the mechanism, not a measured live gain. No live run has been
repeated with these switches, so no TCR, confidence interval or generalisation claim
is made. The switches exist so that a later authorized live comparison can hold the
budget fixed and vary exactly one factor.

### Evaluation protocol (2026-11-16)

Before any live comparison, the runner supports an explicit, deterministic split protocol.
This is plumbing for a future matched-budget experiment, not an accuracy result.

- `bench/splits.py` builds a seed-reproducible manifest assigning each public task id to
  `development` / `selection` / `heldout`, stratified by `family` with largest-remainder
  allocation. Assignments are one-to-one; the manifest carries a SHA-256 digest that is
  re-validated on load.
- `bench/runner.py --split-manifest <file> --split <name>` restricts a run to one split and
  records an `evaluation_protocol` block in the report. A `heldout` run is marked
  `heldout_locked` with a freeze notice: no reflection, memory retrieval or prompt
  evolution may touch it. The scripted `fake` backend is limited to `development`, so a
  replay cannot score the final evaluation set. All of this is opt-in: without a manifest
  the report is byte-for-byte unchanged.
- `bench/stats.py` provides seeded percentile-bootstrap confidence intervals for per-repeat
  metrics and paired deltas for two arms under the same budget. A single repeat yields a
  null interval rather than a deceptively tight one.

**Honest data constraint.** The 15-task pool (3 per family) supports a
family-disjoint split with equal ratios (1/3, 1/3, 1/3): each family contributes
one task to each split, yielding 5/5/5 with `family_disjoint=True`. The default
0.6/0.2/0.2 ratios still produce `family_disjoint=False` at this pool size
(2/1/0 per family, heldout empty), so equal-split ratios must be passed
explicitly to `build_manifest` until the pool grows further. No live request,
repeated live baseline, live confidence interval, held-out score, multi-agent
comparison or evolution experiment was performed here. See
`runs/phase2/evaluation-protocol.json` for the offline demonstration.

The full P2 gate is **still not passed**: shell/code execution has no OS-level isolation
backend. Next: repeat the live baseline with confidence intervals using the now
family-disjoint 15-task pool, validate structured feedback / stall-limit switches under
matched budgets, add an OS-isolated execution backend before shell, then run the
multi-agent gate (TCR_multi >= TCR_base, Time_multi < Time_base) using the opt-in
`--multi-agent` orchestrator, and only then test GEPA-style reflective optimisation.

### Multi-agent orchestrator (2026-11-16)

`mas/orchestrator.py` implements the control plane from `architecture.md` §5:

1. **Route first** — single-agent by default; fan-out only when the goal references
   genuine parallelism (分别 / 各自 / 同时 / 两条 / 两个文件 / 两个产物). The common
   character ``并`` is deliberately excluded because it appears in sequential goals
   like ``计算...并将结果写入`` far more often than in parallel instructions.
2. **Decompose** — one structured-output LLM call producing subtasks with
   ``done_when`` predicates; subtasks lacking predicates or content checks are rejected.
3. **Bounded Contract-Net** — announce → bid → award → report, with hard caps
   (MAX_DEPTH=2, MAX_SUBTASKS=12, MAX_ROUNDS=3, BID_FLOOR=0.3).

The orchestrator is **opt-in**: `python -m bench.runner --multi-agent --backend fake`.
Without the flag, the runner delegates to ``run_agent`` exactly as before. Single-agent
tasks (the default routing) pass through unchanged; fan-out tasks require decompose/bid
fixture replies not present in the current development fixture.

All LLM interactions share one ``Budget``, ensuring matched-budget comparisons. The
entire flow is testable offline with ``FakeLLM`` — 52 unit tests cover routing,
decomposition validation, bidding, award, single-agent delegation, fan-out end-to-end,
error paths, and bounded caps.

**Honest boundary**: the orchestrator's fan-out path is plumbing only until a live
model comparison demonstrates TCR_multi >= TCR_base and Time_multi < Time_base. The
fake replay proves the control flow works; it does not constitute evidence of
multi-agent superiority.

### Research direction (checked 2026-11-13; evolution not implemented yet)

Follow the phase gates rather than adding agents before a baseline exists:

1. **P2/P3 — verification-first baseline and conditional collaboration.** Keep the
   failure-aware design motivated by [MAST](https://arxiv.org/abs/2503.13657).
2. **P4 — GEPA-style prompt evolution, not just historical win-rate retrieval.** Use
   execution + verifier feedback to propose prompt changes; test them under a fixed
   budget and retain complementary per-instance candidates. The reference is
   [GEPA v2](https://arxiv.org/abs/2507.19457v2), accepted to ICLR 2026.
3. **Later comparisons — separate coordinator/executor prompts and compact teams.**
   [CEPO](https://arxiv.org/abs/2610.34722) and
   [CATS](https://arxiv.org/abs/2610.29292) are October 2026 preprints, useful hypotheses,
   not proof of superior performance on our tasks.

Before optimisation, split tasks by template/family into feedback, selection and
held-out evaluation sets. Never expose held-out tasks to reflection or evolving memory;
freeze prompts/memory for final evaluation. Compare baseline, multi-agent, memory-only
and reflective evolution using matched inference/optimisation budgets, repeated runs,
and uncertainty intervals. No SOTA or improvement claim is supported by the P1 smoke.

### Local acceptance — 2026-11-13

Windows / Python 3.13.14: 322 tests passed, 4 skipped (3 symlink permission cases,
1 POSIX FIFO case); lint and strict robustness checks passed without findings.
The single scripted smoke passed with 0 calls / 0 tokens, 0.496 s task wall time
(including worker startup). Remote CI has not been run; no commit or push was made.
The test framework's exit-time temporary-directory cleanup was blocked by the
host safety guard; no manual cleanup or retry was attempted. Test assertions,
lint, robustness and the smoke command completed with exit code 0.

### P2 local acceptance — 2026-11-13

381 tests passed, 4 platform skips; lint, strict robustness and whitespace checks passed.
Five tasks repeated three times: **15/15 fake replays passed**, 36 calls and 4,320
synthetic tokens; p50 task wall time 0.584 s / p95 0.603 s (includes worker startup).
Disabling the one explicit repair produced the expected **12/15**, with three
`predicate_miss` outcomes in the deliberately incomplete code-patch fixture.
This is a regression test of repair wiring, **not a measured model improvement**.
P1 smoke remained 1/1. Tests now use project-local temporary workspaces and do not
clean personal/system temp directories. No real model calls, commit/push or remote CI.

### Task pool expansion acceptance — 2026-11-16

440 tests passed, 4 platform skips; lint, strict robustness and whitespace checks passed.
Fifteen tasks repeated three times: **45/45 fake replays passed**, 108 calls and 12,960
synthetic tokens. Disabling repair produced the expected **36/45**, with nine
`predicate_miss` outcomes across the three static-code-patch fixtures. A
family-disjoint manifest with equal-split ratios (1/3, 1/3, 1/3) yields 5/5/5
with `family_disjoint=True`. All offline; no real model calls.
