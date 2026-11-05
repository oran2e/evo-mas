# Robustness Review — 2026-11-05

> Reviewer: design/architecture pass · commit at review time: `eb9a1b6`
> Companion: [`architecture.md`](architecture.md) §15 (contract amendments),
> [`plan.md`](plan.md) (gates), [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) (enforcement).

## 0. Scope, honestly stated

At review time the repository contains **zero application `.py` files**. `mas/`, `bench/` and
`mas/tools/` are `.gitkeep` placeholders; the tracked content is documentation, config and one
canvas figure. A line-by-line code review would therefore be theatre.

So this review covers the two places where robustness is actually decided at this stage:

1. **Repository hygiene** — can a bad or secret-bearing commit reach `main` unnoticed?
2. **The architecture contracts** — do the written rules permit a run to hang, crash, silently
   pass a broken artifact, or burn the time metric?

Every finding below is either **fixed in this change**, **enforced by CI from now on**, or
**deferred to a named phase gate**. A re-review is required when Phase 2 lands (see §4).

## 1. Findings

| id | sev | area | finding | disposition |
|---|---|---|---|---|
| F-01 | CRITICAL | secrets | The real HKGAI key exists in local `.env`. It is gitignored and confirmed **404 on the remote**, so no leak occurred — but the key was also pasted into a chat transcript and has never been rotated. `.env.example` used a 48-character `sk-` placeholder, which teaches naive scanners to ignore that file. | **fixed partially** — placeholder shortened to `sk-REPLACE_ME`; secret scanning now covers `.env.example`'s neighbours and all tracked text. **Rotate the key at project end.** |
| F-02 | HIGH | CI | No workflow existed. Any commit could land on `main` broken, with no signal. | **fixed** — `.github/workflows/ci.yml` runs on every push/PR. |
| F-03 | HIGH | reproducibility | No pinned dependency set. The final report must cite a reproducible environment, and CI had nothing to install. | **fixed** — `requirements.txt` (runtime + dev, minor-pinned). |
| F-04 | HIGH | contract | `Task.done_when` required "at least one" predicate. A task with only `file_exists` passes on an **empty or garbage file** — a silent false positive on the decisive metric. | **fixed** — artifact-bearing tasks now require ≥1 content predicate. `architecture.md` §4 / §15. |
| F-05 | HIGH | verifier | Predicates are evaluated in the orchestrator process. `file_contains` accepts a regex produced by the model: an invalid or catastrophic-backtracking pattern can raise or hang, taking down the whole run. | **fixed in contract** — per-predicate timeout, exception ⇒ `FAILED` (never crash), regex length cap, substring preferred. §15. |
| F-06 | HIGH | runner | If `bench/runner.py` crashes on task 3, tasks 4–12 never execute and TCR collapses. Single-process batch runners are the classic way to lose this metric. | **fixed in contract** — per-task exception containment; `report.json` written even on total failure. §15. |
| F-07 | MEDIUM | doc conflict | `architecture.md` §6 table gave `web.search` "3 retries" while the prose directly below says "Retries: max 2". | **fixed** — 2 everywhere. |
| F-08 | MEDIUM | termination | §5 caps depth (2), subtasks (12) and rounds (3) but there is **no absolute wall-clock deadline**. Worst case: 12 × 120 s tool timeout × 3 attempts ≈ 72 min on one task. | **fixed in contract** — run-level deadline with kill, in addition to per-task budgets. §15. |
| F-09 | MEDIUM | HITL / time | The 8 s human-answer budget is correct for a demo but charges dead wall-clock on every ambiguity during a closed-set run — a ranked metric. | **fixed in contract** — `HITL_MODE=graded` sets the budget to 0 while still logging every assumption; interactive mode keeps 8 s. §15. |
| F-10 | MEDIUM | git tool | An agent with `git.push` can pollute the graded commit history, and a retried push can duplicate commits. | **fixed in contract** — git tool disabled in graded runs; orchestrator-only and behind an explicit allowlist. §15. |
| F-11 | LOW | evidence | `runs/` is gitignored, so `report.json` — the only admissible source for report numbers — was not preserved anywhere. | **fixed** — CI uploads it as an artifact with 90-day retention; `deliver` job also emits `commit-history.txt` and `contributors.txt`. |
| F-12 | MEDIUM | team | Team is 2 with broad shared ownership. The spec grades **each** member's contribution; a lopsided history reads as one author plus a passenger. | **monitored** — `deliver` emits `git shortlog -sn` on every push. Check monthly. Add the second handle in `HANDBOOK.md` §9 Q7. |
| F-13 | LOW | reproducibility | `ubuntu-latest` is a moving target (announced migration to Ubuntu 26); official actions v4/v5 still target Node 20 and ran under a forced Node 24. A mid-project image change would silently alter the measured environment. | **fixed** — both jobs pinned to `ubuntu-24.04`, official actions bumped to v7 (Node 24). Two green runs confirm. |

No finding was waived. Two remain open by nature: key rotation (end of project) and the second
member's GitHub handle.

## 2. What CI now enforces, mechanically

`python scripts/robustness_check.py` — stdlib only, runs locally and in CI:

| rule | invariant derived from |
|---|---|
| H1 / H2 / H3 | `.env` ignored and untracked, `runs/` ignored |
| H4 | no `sk-` prefixed secret in any tracked text file |
| R1 / R2 | `subprocess.*` and `requests/httpx.*` must carry a `timeout` — §6 tool guards, §12 risk 4 |
| R3 | no `os.system` / `eval` / `exec` inside the runtime — §7 isolation |
| R4 / R5 | no bare `except` or swallowed exception — §6 "errors are data" |
| R6 | tool modules return `ok=False`, they do not `raise` — §6 |
| R7 | no unbounded `while True` — §5 turn caps, MAST step-repetition countermeasure |
| R8 | no hardcoded `/Users/…`, `/home/…`, `/tmp/…` — §7 sandbox |
| lint / tests / smoke | `ruff`, `pytest`, `bench.runner`, activated automatically as files appear |
| artifacts | `report.json`, docs bundle, `commit-history.txt`, `contributors.txt` |

**`--strict`** turns MEDIUM findings into build failures. Normal mode now, strict from the Test
Set freeze line (Phase 7) — do not enable it earlier or it will block legitimate scaffolding.

Suppress one line with `# noqa: robustness`. New rules belong in the script, not in prose.

## 3. What CI cannot check

These stay as **human review at phase gates** and are written into `plan.md`:

- whether each generated subtask's `done_when` is meaningful (not just syntactically present)
- whether a fan-out actually improved wall-clock (Phase 3 gate, measured)
- whether memory helped (Phase 4 ablation, measured)
- whether the global deadline and HITL mode are wired, not merely documented
- failure-class labelling of every benchmark failure (Phase 6)

## 4. Re-run and re-review

```bash
python scripts/robustness_check.py            # normal
python scripts/robustness_check.py --strict   # from Phase 7 onward
gh run list --limit 5                        # CI status
```

Re-review triggers: **Phase 2 landing** (first real application code), **Phase 6** (12-task
benchmark), and the **Test Set freeze**. At each, append a dated section here rather than
editing this one — the history of what was known when is itself evidence for the report.
