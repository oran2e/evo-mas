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
gh run list --commit "$(git rev-parse HEAD)" --limit 5  # 按具体 HEAD 查看最新检查
```

CI (`.github/workflows/ci.yml`) runs the same gate on every push/PR, then packages the docs
bundle, commit history and contributor stats as artifacts.
远程 CI 状态应按具体 HEAD 的最新检查确认，不能由历史记录或徽章推定；
若该 HEAD 没有检查记录，也不能视为通过。本次文档修订未查询远程 CI。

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
| P1 harness before agents | 已实现；下方验收数据仅为历史记录，当前远程 CI 按具体 HEAD 的最新检查确认 |
| P2 single-agent slice | 文本工具循环；历史五任务 live baseline 为 2/5；反馈与停滞检测默认关闭；15 个公开开发任务（每族 3 个）支持 task-ID-disjoint within-family stratified 划分，不是 family-disjoint；shell/OS 隔离及审批门禁仍待完成 |
| P3 multi-agent + gate | 路由与有界 Contract-Net 已实现，`--multi-agent` 默认关闭；当前串行调度，live 对比门禁未通过 |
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

开发池从 5 个扩展为 **15 个公开开发任务**，共 5 个 family、每族 3 个。
`bench/splits.py` 实现的是 **task-ID-disjoint within-family stratified**（族内分层）划分。
等比 (1/3, 1/3, 1/3) 时，每族分别贡献 1/1/1 个任务，得到 development / selection /
heldout = **5/5/5**；各 split 共享全部 5 个 family，因此 `task_disjoint=True`、
`family_disjoint=False`、`template_disjoint=None`（未验证），`all_splits_nonempty=True`。
默认 0.6/0.2/0.2 则每族分配 2/1/0，总计 10/5/0，heldout 为空，
`all_splits_nonempty=False`；它同样不是 family-disjoint。

15 个任务均有脚本化 fake fixture。2026-11-16 的历史回放记录为：12 个非 patch
任务各用 2 次调用，3 个静态 patch 任务各用 4 次调用；关闭 repair 后，三次重复中
对应的 9 个 patch 实例失败，得到 36/45。以上不是当前 HEAD 的验证结果，也不是模型能力证据。
无论如何重新分配这些公开开发任务，都不能宣称得到独立 holdout 或泛化评估集。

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
replies do not read feedback; the historical five-task replay recorded 15/15 for both
arms, not a current-HEAD result or a result for the expanded pool. In the historical offline unit
test with a deliberately repeated write, the abort saved one model call; that is a
demonstration of the mechanism, not a measured live gain. No live run has been
repeated with these switches, so no TCR, confidence interval or generalisation claim
is made. The switches exist so that a later authorized live comparison can hold the
budget fixed and vary exactly one factor.

### Evaluation protocol (2026-11-16)

Before any live comparison, the runner supports an explicit, deterministic split protocol.
This is plumbing for a future matched-budget experiment, not an accuracy result.

- `bench/splits.py` 使用 seed 和最大余数法生成族内分层 manifest，每个 task ID 只分配一次。
  **schema v2 拒绝旧的错误 v1 manifest**，旧文件必须重新生成。加载时不仅检查 SHA-256
  digest，还从任务分配重算并验证 counts、coverage、disjointness、overlap、空 split 与
  warnings 等 metadata；仅重签 digest 不能使错误 metadata 合法。
- `bench/runner.py --split-manifest <file> --split <name>` 限制运行的 split，并在报告中记录
  `evaluation_protocol`。runner 将 manifest 中的任务身份绑定到实际任务文件的 SHA-256
  和 family，拒绝不匹配。`heldout_locked` **只是策略标签和冻结提示，不是已实现的防泄漏机制**；
  它不能证明 reflection、memory 或 prompt evolution 未接触任务，也不能把公开开发任务变成独立 holdout。
  fake backend 限于 development 是运行限制，不是独立评估的证据。manifest 功能为显式启用。
- `bench/stats.py` provides seeded percentile-bootstrap confidence intervals for per-repeat
  metrics and paired deltas for two arms under the same budget. A single repeat yields a
  null interval rather than a deceptively tight one.

**数据边界。** 等比 5/5/5 仅保证任务 ID 互斥与各 split 非空，全部 5 个 family 仍在每个
split 中出现；模板互斥未验证。默认每族 2/1/0，heldout 为空。公开开发任务的任何重新分配
都不构成独立 holdout。`runs/phase2/evaluation-protocol.json` 是历史离线演示，旧 v1
不能作为当前协议证据；需按 v2 重新生成。本次修订没有产生 live 分数、置信区间或增益结论。

完整 P2 门禁**尚未通过**。坚持**不换框架、不做前端**，后续顺序为：

1. **baseline**：在公开开发池上重复单 agent live baseline，固定预算，报告不确定性，
   对 structured feedback / stall-limit 做受控对比；不宣称独立 holdout。
2. **隔离与审批**：在开放 shell/code execution 前完成 OS 级隔离和审批门禁；路径限制、
   工具 allowlist、子进程与预算控制均不能替代 OS 隔离。
3. **multi-agent**：再验证默认关闭的编排器，按相同预算检查
   `TCR_multi >= TCR_base`、`Time_multi < Time_base`，不预设串行 fan-out 会加速。
4. **memory / evolution**：仅在前述门禁完成后测试记忆和反思优化；独立评估还需另行建立
   未参与开发的任务集、冻结流程与可验证的防泄漏措施。

### Multi-agent orchestrator (2026-11-16)

`mas/orchestrator.py` implements the control plane from `architecture.md` §5:

1. **路由**：默认单 agent；“分别 / 各自 / 同时 / 两条 / 两个文件 / 两个产物”等关键词
   只是 fan-out 启发式，不证明子任务独立或可并行。排除“并”也不能构成依赖分析。
2. **分解**：一次结构化 LLM 调用生成带 `done_when` 的子任务；缺少谓词或内容检查则拒绝。
3. **有界 Contract-Net**：announce → bid → award → report，保留硬上限
   (MAX_DEPTH=2, MAX_SUBTASKS=12, MAX_ROUNDS=3, BID_FLOOR=0.3)。
   竞标候选只是标签，获选后仍使用相同 LLM 执行器，不代表独立或异构专家。

`--multi-agent` **默认关闭**；未启用时仍使用 `run_agent`。当前子任务**串行调度**，
fan-out 是逻辑分解，不是已实现的并行执行或加速。所有 LLM 调用共享 `Budget`，
实际对比仍须显式保持双方预算一致。历史记录中的 52 项 orchestrator 测试不是当前 HEAD 的通过数。

普通 development fixture 不含 fan-out 的分解/竞标回复；专用 fixture 可通过真实 CLI 路径
执行离线 smoke（真实指 runner → orchestrator 接线，模型仍是 fake）：

```bash
python -m bench.runner --backend fake --multi-agent --tasks bench/tasks/orchestrator --fixture bench/fixtures/orchestrator.json --out runs/ci/fanout-fake.json --max-calls 16 --feedback-mode structured --stall-limit 2
```

**边界**：fake smoke 只验证控制流，不证明任务独立、多 agent 优越性或并行加速。
安全校验、路径/写入限制及预算上限不是 OS 隔离。只有后续 live 同预算对比才可能支持
`TCR_multi >= TCR_base`、`Time_multi < Time_base` 的结论；目前不能宣称已通过。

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

独立评估是后续要求，不是当前公开池划分已具备的性质：需另行准备未参与开发的任务，
验证 template/family 隔离，建立防泄漏流程并冻结 prompts/memory。当前 v2 的族内分层
不能满足该要求。baseline、multi-agent、memory-only 和 reflective evolution 对比应使用
匹配的推理/优化预算、重复运行与不确定性区间；P1 smoke 不支持 SOTA 或增益声明。

以下验收数字均保留为对应日期的**历史记录，不代表当前 HEAD**；本次修订不预写新的测试通过数。

### Local acceptance — 2026-11-13

Windows / Python 3.13.14: 322 tests passed, 4 skipped (3 symlink permission cases,
1 POSIX FIFO case); lint and strict robustness checks passed without findings.
The single scripted smoke passed with 0 calls / 0 tokens, 0.496 s task wall time
(including worker startup). 当次本地验收未运行远程 CI、未 commit/push；
这不是当前远程 CI 状态，当前状态需按具体 HEAD 的最新检查确认。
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
clean personal/system temp directories. 当次验收无真实模型调用、commit/push 或远程 CI；
以上仅描述 2026-11-13 的历史运行。

### Task pool expansion acceptance — 2026-11-16

440 tests passed, 4 platform skips; lint, strict robustness and whitespace checks passed.
Fifteen tasks repeated three times: **45/45 fake replays passed**, 108 calls and 12,960
synthetic tokens. Disabling repair produced the expected **36/45**, with nine
`predicate_miss` outcomes across the three static-code-patch fixtures. All offline;
no real model calls. 更正当时的协议解释：等比 5/5/5 是 task-ID-disjoint within-family
stratified，各 split 共享全部 5 个 family；`family_disjoint=False`、
`template_disjoint=None`（未验证）。历史 v1 的相反标记是错误，不能沿用。
