# Decision Log

> ADR-lite. One entry per judgement call. Append only — never rewrite history.
> Format: date · decision · reason · evidence · reversible?
> Mirrored as a summary table in `HANDBOOK.md` §3.6.
>
> 更正说明：D23/D24 的原始划分解释有误，以下保留决策编号并明确标注更正，由 D26 记录依据。
> 所有带日期的测试数量和运行数字均为历史记录，不代表当前 HEAD；远程 CI 应按具体 HEAD 的最新检查确认。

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
| 2026-11-13 | D17 | Treat GEPA reflective evolution and CEPO/CATS as future comparisons with matched budgets; family/template-disjoint independent evaluation remains a future requirement, not a property of the public development pool | Retrieval win rates are not reflective optimisation; October preprints do not prove superiority here | GEPA v2, CEPO v1, CATS v1; README | yes |
| 2026-11-13 | D18 | Implement a text-only P2 loop and explicit fake/live runner before shell or collaboration; protect inputs with an artifact write allowlist | No configured local HKGAI credentials or Docker CLI; cannot claim full P2 approval without real baseline and OS isolation | `architecture.md` §17; local tests | yes |
| 2026-11-13 | D19 | Do not reveal expected predicate text or fixture responses to the planner; killed model requests report unknown total usage | Answer leakage and silent zero-token failure would corrupt baseline comparisons | single-agent prompt and progress-ledger tests | no |
| 2026-11-13 | D20 | Treat repair ON/OFF scripted replay as controlled fault injection, not a model ablation | Fixed prewritten responses deliberately include one incomplete artifact; repeated success is not generalisation | `runs/phase2` replay JSON evidence | no |
| 2026-11-13 | D21 | Record the first live single-agent baseline as 2/5 without loosening predicates or hiding failures | One authorized pass: 33 calls / 74,980 provider tokens / 0 crashes; two turn-limit and one literal predicate miss. Development fixtures with coarse verification feedback cannot support SOTA, generalisation or uncertainty claims | `runs/phase2/live-probe.json`, `runs/phase2/baseline-live.json`; README | yes |
| 2026-11-15 | D22 | Add answer-free structured verification feedback and a stagnation abort as **opt-in** ablation switches; keep `plain` byte-identical to the recorded live baseline | Two of five live tasks burned the 8-call cap with an unchanged failed-check set (MAST step repetition). Leaking expected predicate text would invalidate any later comparison, and silently changing the default would make the 2/5 baseline unreproducible. Passive stagnation telemetry runs in all modes; only the abort is gated | `tests/test_repair_feedback.py` (20 tests), `runs/phase2/replay-*.json`; scripted replays are plumbing checks, not model-accuracy evidence | yes |
| 2026-11-16 | D23 | 在优化前加入确定性划分和重复运行统计；原协议解释已更正，见 D26 | seed 可复现和 digest 校验不等于独立评估或防泄漏。`heldout_locked` 仅为策略标签，不保证 reflection、memory 或 prompt evolution 未接触任务。当前 schema v2 拒绝错误 v1，重算验证 metadata，runner 绑定实际任务 SHA-256 / family | `bench/splits.py`、`bench/stats.py`、`tests/test_eval_protocol.py`；历史 20 项测试记录不是当前通过数，离线接线不是模型能力证据 | yes |
| 2026-11-16 | D24 | 开发池扩展至 15 个公开任务（5 个 family、每族 3 个）；原 family-disjoint 结论错误，已更正 | 等比 1/3、1/3、1/3 是 task-ID-disjoint within-family stratified，每族 1/1/1，总计 5/5/5，各 split 共享全部 5 个 family：`task_disjoint=True`、`family_disjoint=False`、`template_disjoint=None`（未验证）、`all_splits_nonempty=True`。默认每族 2/1/0，总计 10/5/0，heldout 为空。公开开发任务重新分配不能形成独立 holdout | `tests/test_expanded_pool.py`（历史 19 项）、`bench/fixtures/development.json`（15 项）、`runs/phase2/expanded-replay.json`（历史 45/45）；旧 v1 结果须重新生成 | yes |
| 2026-11-16 | D25 | Implement the P3 multi-agent orchestrator (routing + bounded Contract-Net) as an **opt-in** `--multi-agent` flag; keep single-agent as the default and unchanged baseline | The orchestrator adds failure surface and turns; both graded metrics punish that (MAST F2). Single-agent must remain byte-identical until a live comparison demonstrates TCR_multi >= TCR_base and Time_multi < Time_base. The common character ``并`` is excluded from parallel markers because it appears in sequential goals like ``计算...并将结果写入``. All LLM calls share one Budget for matched-budget comparison | `mas/orchestrator.py`, `tests/test_orchestrator.py` (52 tests), `bench/runner.py` `--multi-agent` flag; fan-out path is plumbing only, no live comparison yet | yes |

| 2026-11-19 | D26 | 更正 D23/D24 的划分与防泄漏解释，并限定 P3 的实现声明 | schema v2 从实际分配重算 metadata；digest 不是语义验证的替代品。当前 multi-agent 串行调度，关键词只作启发式，不证明独立或可并行；竞标候选只是标签，使用相同 LLM 执行器，默认关闭，未证明并行加速。路径/工具/预算安全控制不是 OS 隔离 | 当前 `bench/splits.py`、runner 与 orchestrator；CI 增加 v2 语义断言和专用 fan-out fake CLI smoke，不预写新的通过数 | yes |
| 2026-11-19 | D27 | 不换框架、不做前端；后续顺序为 baseline → 隔离与审批 → multi-agent → memory / evolution | 先重复同预算 baseline 与反馈对比；shell/code execution 先通过 OS 隔离和审批门禁，再评估 multi-agent，最后评估记忆/演化。独立 holdout 需另行建立未参与开发的任务和防泄漏流程 | README 后续门禁、`plan.md`；尚无新的 live 增益证据 | yes |

## Open decisions

| id | pending decision | blocking | due |
|---|---|---|---|
| O1 | τ_high / τ_low initial values for the HITL confidence gate | Phase 5 | P5 |
| O2 | Whether multi-agent ships by default | Phase 3 gate result (B1 vs B0) | P3 |
| O3 | Whether memory ships | Phase 4 ablation result | P4 |
| ~~O4~~ | ~~Repo name~~ | **closed** — keep `evo-mas` | — |
| O5 | Second member's name and GitHub handle | commit-history evidence | W2 |
