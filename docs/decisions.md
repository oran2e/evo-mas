# Decision Log

> ADR-lite. One entry per judgement call. Append only — never rewrite history.
> Format: date · decision · reason · evidence · reversible?
> Mirrored as a summary table in `HANDBOOK.md` §3.6.

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-10-27 | D0 | Frame the project as a domain-general unattended task executor, not a vertical demo | The Test Set is unknown and only `.md`/`.txt` are allowed; domain-specific tuning cannot generalise | assignment spec §3–§4 | no |
| 2026-10-27 | D1 | Termination is rendered by machine-checkable `done_when` predicates, never by an agent's self-report | Largest single intervention in MAST: one high-level objective verification step = +15.6% success, same model | MAST, NeurIPS 2025 | no |
| 2026-10-27 | D2 | Bounded Contract-Net (announce → bid → award), one round, no negotiation loop | Free-form debate causes step repetition and O(n²) context growth | MAST: step repetition 15.7%, system design 44.2% | yes |
| 2026-10-27 | D3 | Subprocess + per-agent directory isolation; Docker is a pluggable backend, off by default | 1–2 s container cold start per call would dominate the execution-time metric | endpoint probe, vLLM tp8 | yes |
| 2026-10-27 | D4 | Build on native OpenAI tool calls; no ReAct text parser fallback | Verified working on HKGAI on day 1, including tool-result round-trip | `architecture.md` §14 | no |
| 2026-10-27 | D5 | Memory ships only if the 12-task ablation shows Δcompletion > 0 | Otherwise "evolution" is an unfalsifiable claim in the report | `plan.md` Phase 4 gate | yes |
| 2026-10-27 | D6 | Write our own orchestration layer; do not use LangGraph / AutoGen | The graded artefact is the routing logic; frameworks hide it and remove context control | project scope | yes |
| 2026-11-05 | D7 | Route **single-agent by default**; fan-out only when it earns lower wall-clock or higher TCR | Multi-agent gains over single agents "often remain minimal"; both graded metrics punish extra turns | MAST + Phase 3 gate design | yes, by measured gate |
| 2026-11-05 | D8 | Tool schemas: ≤3 flat required params, validation in handler, errors returned as `ok=False` data | Right-tool-wrong-arguments calls succeed silently and corrupt artifacts; strict-schema compilation breaks on nested conditionals | open-model tool-calling literature | no |
| 2026-11-05 | D9 | Public GitHub repo `oran2e/evo-mas`, daily commits from day 1, key in `.env` only | Commit history is graded and cannot be reconstructed; key leakage is an integrity risk | assignment spec §Deliverables | no |
| 2026-11-05 | D10 | `HANDBOOK.md` is a hub that links to `architecture.md` / `plan.md` instead of duplicating them | Two copies of a contract drift apart | — | yes |
| 2026-11-05 | D11 | Team = 2, broad shared ownership, no fine-grained module split; repo name stays `evo-mas`; no extra scaffolding files for now | User decision — keep momentum over process granularity | — | yes |
| 2026-11-05 | D12 | Robustness is enforced by CI from day 1 rather than reviewed by hand at the end | The graded metrics fail on unbounded calls, swallowed errors and crashed batches; those are mechanically detectable | `docs/robustness.md` F-01…F-12 | no |
| 2026-11-05 | D13 | Artifact tasks need a content predicate; verifier failures cannot crash a run; runner isolates per task; global deadline; graded HITL budget = 0 s | Closes the five highest-severity contract holes found in the review | `architecture.md` §15 | no |
| 2026-11-05 | D14 | CI runs in NORMAL mode now, `--strict` from the Test Set freeze | Strict-from-day-1 would block legitimate scaffolding | `docs/robustness.md` §2 | yes |
| 2026-11-13 | D15 | Deliver P1 offline measurement before implementing collaboration/evolution; CI must no longer skip missing code/tests | The repository had no executable baseline at revision `8c27195`; smoke plumbing cannot prove SOTA | local implementation; README research references | yes |
| 2026-11-13 | D16 | Require positive literal content on the artifact; defer regex/script predicates and shell until an isolation backend exists | Conflict-marker absence also accepts empty/garbage output; cwd is not access control | `architecture.md` §16; regression tests | yes |
| 2026-11-13 | D17 | Treat GEPA reflective evolution and CEPO/CATS as future comparisons, with family-disjoint feedback/selection/held-out splits and matched budgets | Retrieval win rates are not reflective optimisation; October preprints do not prove superiority here | GEPA v2, CEPO v1, CATS v1; README | yes |
| 2026-11-13 | D18 | Implement a text-only P2 loop and explicit fake/live runner before shell or collaboration; protect inputs with an artifact write allowlist | No configured local HKGAI credentials or Docker CLI; cannot claim full P2 approval without real baseline and OS isolation | `architecture.md` §17; local tests | yes |
| 2026-11-13 | D19 | Do not reveal expected predicate text or fixture responses to the planner; killed model requests report unknown total usage | Answer leakage and silent zero-token failure would corrupt baseline comparisons | single-agent prompt and progress-ledger tests | no |
| 2026-11-13 | D20 | Treat repair ON/OFF scripted replay as controlled fault injection, not a model ablation | Fixed prewritten responses deliberately include one incomplete artifact; repeated success is not generalisation | `runs/phase2` replay JSON evidence | no |
| 2026-11-13 | D21 | Record the first live single-agent baseline as 2/5 without loosening predicates or hiding failures | One authorized pass: 33 calls / 74,980 provider tokens / 0 crashes; two turn-limit and one literal predicate miss. Development fixtures with coarse verification feedback cannot support SOTA, generalisation or uncertainty claims | `runs/phase2/live-probe.json`, `runs/phase2/baseline-live.json`; README | yes |
| 2026-11-15 | D22 | Add answer-free structured verification feedback and a stagnation abort as **opt-in** ablation switches; keep `plain` byte-identical to the recorded live baseline | Two of five live tasks burned the 8-call cap with an unchanged failed-check set (MAST step repetition). Leaking expected predicate text would invalidate any later comparison, and silently changing the default would make the 2/5 baseline unreproducible. Passive stagnation telemetry runs in all modes; only the abort is gated | `tests/test_repair_feedback.py` (20 tests), `runs/phase2/replay-*.json`; scripted replays are plumbing checks, not model-accuracy evidence | yes |
| 2026-11-16 | D23 | Add a deterministic evaluation-split protocol and repeat-run statistics before any optimisation experiment | README requires family-disjoint feedback/selection/held-out sets and uncertainty intervals, but no tool enforced either. A seed-reproducible digest-validated manifest plus a runner gate makes held-out reuse a machine-checkable error; seeded bootstrap/paired helpers make any later interval claim reproducible. Opt-in so recorded reports stay unchanged | `bench/splits.py`, `bench/stats.py`, `tests/test_eval_protocol.py` (20 tests). Current 5-task pool has one task per family, so `family_disjoint=false` and the pool must grow before a held-out claim. Offline plumbing, not model-accuracy evidence | yes |
| 2026-11-16 | D24 | Expand the development task pool from 5 to 15 tasks (3 per family) and use equal-split ratios for family-disjoint manifests | D23 noted the 5-task pool was not family-disjoint. With 3 tasks per family and ratios (1/3, 1/3, 1/3), each family contributes one task to each split, yielding 5/5/5 with `family_disjoint=True`. The runner no longer re-checks the task file's `split` field in manifest mode — the manifest owns the assignment. Default 0.6/0.2/0.2 ratios still yield heldout=0 at this pool size | `tests/test_expanded_pool.py` (19 tests), `bench/fixtures/development.json` (15 entries), `runs/phase2/expanded-replay.json` (45/45 passed); scripted replays are plumbing, not model-accuracy evidence | yes |

## Open decisions

| id | pending decision | blocking | due |
|---|---|---|---|
| O1 | τ_high / τ_low initial values for the HITL confidence gate | Phase 5 | P5 |
| O2 | Whether multi-agent ships by default | Phase 3 gate result (B1 vs B0) | P3 |
| O3 | Whether memory ships | Phase 4 ablation result | P4 |
| ~~O4~~ | ~~Repo name~~ | **closed** — keep `evo-mas` | — |
| O5 | Second member's name and GitHub handle | commit-history evidence | W2 |
