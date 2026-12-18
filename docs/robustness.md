# Robustness Review — 2026-11-05

## 2026-12-04 六处用途登记完成

新增两个redaction-canary，均绑定 `tests/test_platform_tools.py` 的 `test_backend_errors_do_not_leak`：

- 第224行 `backend-exception-redacted`，SHA-256 `69fff21ac4e5ab7c2b3f061eb62e90bd693148a7d77351672de1d0d9eddae619`。三个注入hook抛合成异常，断言失败、空stdout与固定BACKEND_ERROR。
- 第234行 `backend-stderr-redacted`，SHA-256 `a55ef20f01084548915880bec2b42498204f3a85a37b13a56f3d8eb0427c7131`。注入Python hook返回合成stderr，完整结果断言固定BACKEND_FAILED及保留stdout。

样本不作文件访问目标，测试仅验证离线错误投影；stdout不属于本次脱敏保证，不证明真实后端隔离。累计六项登记完成，原六条R8 MEDIUM保持，未新增豁免。新增6项绑定失效实例，并精确检查同文件/同函数的过期范围；817 passed / 0 skipped（1.35s），code-only普通0、strict1，完整hygiene未运行。见 [本轮证据](plan.md#2026-12-04-脱敏canary用途登记收尾)。下方为历史时点。

## 2026-12-03 第四项用途登记：MarkdownTools

已登记 `tests/test_triage_eval.py:247` 的 `markdown-absolute-path-rejected`（rejected-input），绑定 `test_markdown_tools_reject_unsafe_paths`，整行SHA-256为 `b64efa690b77fa0e087130ec7d184c2a6f1c3fbb0aeb6391100c788017fc0bd8`。读写路径在名字校验阶段拒绝，固定INVALID_PATH且父类dispatch未调用；工具名拒绝及fs_list委派边界亦有现有断言。这不等于系统级隔离。

累计四项登记，原六条R8 MEDIUM保留，余两个canary待审阅。新增3项绑定变更失效实例；内容变异保持语法有效后再验证STALE，避免顶层装饰器缩进导致INVALID。首轮809通过/1失败，最终810通过/0跳过（1.16s）；code-only普通0、strict1，完整hygiene未运行。见 [本轮证据](plan.md#2026-12-03-markdowntools路径拒绝用途登记)。下方为历史时点。

## 2026-12-03 第三项用途登记：Workspace

已登记 `tests/test_platform_tools.py:58` 的 `workspace-absolute-path-rejected`（rejected-input），绑定 `test_paths_rejected_before_backend` 与整行SHA-256：`e227b6d6550c4eedb4b6f4409e8b77300c4663ef6e21793e05b2ca85d7d1b39d`。同一行三个绝对路径均作拒绝输入；四工具返回INVALID_PATH，python_run的txt样本由扩展名检查更早拒绝。合成workspace初始化后守卫_path、os.open及执行后端，不是系统调用级隔离。

累计三项登记，六条R8 MEDIUM完整保留，余三处待审阅。新增3项绑定失效回归，另断言同文件两个未登记canary没有用途注记。798项离线测试通过、0跳过；code-only普通退出0、strict退出1，完整hygiene与真实隔离未验收。见 [当前证据](plan.md#2026-12-03-workspace路径拒绝用途登记)；下方按历史时点阅读。

## 2026-12-03 第二项用途登记：Manifest

`tests/test_platform_eval.py:124` 已登记 `manifest-absolute-path-rejected`（rejected-input），绑定装饰器所属 `test_manifest_rejects_invalid_or_overlapping_tasks`，整行SHA-256：`6e133a2e4b9fe10a0d91a5ff5907fc36fb303f82fdcd7ec9b21eaa9426962b32`。审阅load_manifest读取指定清单后，_safe_name先拒绝斜杠，未访问样本路径；15实例守卫仅读取一次指定manifest，禁止builtins.open/os.open/Path.stat/lstat。范围限这些入口，不是系统调用审计。

登记累计两项，原六项R8 MEDIUM全保留，余四处未登记。695项离线测试通过、0跳过；新增3项第二登记的内容/行号/函数变更失效回归。code-only普通退出0、strict退出1，完整hygiene和真实隔离未验收。详见 [本轮记录](plan.md#2026-12-03-manifest拒绝样本用途登记)；下方数量及状态按历史时点阅读。

## 2026-12-03 首项实际用途登记

已审阅并登记 `tests/test_git_publish.py:78` 的 `git-remote-local-rejected`（rejected-input），函数 `test_remote_allowlist`，整行SHA-256为 `9a88af2036fba76bea8bfcf2d71fb0b9a59a9a0edcc4a6f9de70d56af8b38c37`。构造器在文件访问及凭据校验之前拒绝非法remote；测试断言固定ValueError、无os.open/审批/Git调用且导出目录不存在。样本未作为实际访问目标使用。

此项只添加用途注记，保留R8 MEDIUM；另五处待逐项审阅。绑定实际源码、变更内容/行号/函数使登记失效的回归通过。57份源码仍六条R8，code-only strict失败，完整hygiene未运行；本轮677项离线测试不代表真实隔离或浏览器验收。以下空表及未登记描述均为历史时点，见 [当前记录](plan.md#2026-12-03-git-remote-首项用途登记)。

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

## 2026-12-03 R8声明CLI接入状态

用途审计已接入 `scan_code`，复用本轮扫描的源码内容、全集检查重复ID；拒绝记录转换为固定原因码ID的HIGH发现，普通与strict均失败。接受记录仅给同位置原R8附用途和ID，严重度及其他规则不变；Findings四元组保持。旧noqa不能遮蔽声明拒绝，失败提示要求修正声明并审阅绑定。`R8_PURPOSE_REVIEWS` 为空，无生产批准条目、无外部清单入口和自动哈希刷新。

新增17项回归先红后绿；两模块最终659 passed / 0 skipped（0.98s），指定Ruff/旧UI JS/diff通过。默认完整CLI的hygiene合并仅用合成替身验证；真实源码code-only扫描57文件，六项原R8保留，普通退出0、strict退出1。完整hygiene和浏览器/Docker/live未运行。见 [本轮记录](plan.md#2026-12-03-r8声明cli接入)；以下“未实现”描述此前时点。

## 2026-12-03 R8纯解析器实现状态

下方设计中的纯解析器已实现于 `scripts/robustness_check.py::audit_r8_purposes`，CLI HIGH接入和生产审阅常量表仍未实现。解析器接受内存源码映射及 `PurposeReview` 元组，合成测试记录不构成真实样本审阅。原扫描器与告警不变。

整行哈希去除CR/LF终止符；格式错误但可恢复合法ASCII ID的候选仍参与重复检查，同组所有声明均拒绝，已先触发的INVALID/STALE等原因保留。嵌套函数的装饰器优先绑定被装饰函数。输出不含源行、哈希、理由或异常文本，未知用途留空，绝对或模糊文件名替换固定标记。有效源码中的字符串伪标记不构成候选；词法/语法失败时恢复候选仅用于拒绝。

本轮新增59项合成回归，联合旧只读投影 **642 passed / 0 skipped（0.96s）**；Ruff、旧UI JS及diff通过。57源码仍六条R8，code-only strict退出1，完整hygiene未运行；浏览器、Docker/live未运行。见 [当前记录](plan.md#2026-12-03-r8用途声明纯解析器)。以下内容是此前设计时点，不表示当前仍无解析器。

## 2026-12-03 R8 用途声明与拒绝契约（设计完成，尚未实现）

### 背景与范围

当前扫描器对逐行正则与 AST 解码字面量取并集；57 份 Python 源码产生六条 R8 MEDIUM。路径负例和脱敏 canary 有必要保留可识别的合成样本，但注释中的用途声明不能证明不会访问宿主路径。本设计为后续实现提供可审阅的契约；本轮不修改扫描器、不添加声明、不消除告警。

首个实现切片只增加**规则专属审计注记**：合法声明仍保留原 R8、MEDIUM 和 strict 失败，只在发现旁附用途 ID。原四元组 Findings 接口、默认 CLI、CI 和其他规则保持兼容；解析器返回独立结构化结果，后续再接入 CLI。任何自动降低严重度或豁免都需要另行设计与审查，不属于本契约。

### 声明语法及绑定

候选格式为单行尾注 `# robustness-purpose: R8 <purpose> <case-id>`。purpose 仅允许 `rejected-input` 或 `redaction-canary`；case-id 为 1–64 个 ASCII 小写字母、数字、连字符，首字符须为字母。整段 COMMENT 必须精确匹配，不允许附加说明、第二条声明或尾部其他标记；解释写在审计清单中。此格式不含旧 `noqa` 字样，不能触发已有跨规则豁免。

首个切片仅接受仓库相对路径 `tests/test_*.py`（tests 根目录），且须满足以下全部条件：

1. 来源能完整分词并成功构造 AST；不执行源码，也不访问字符串指向的路径。
2. 标记是真实 COMMENT token，前面有同一物理行的代码，不接受字符串内标记、独立注释或上一行声明。
3. 该行存在按当前 R8 算法得到的未豁免命中；只绑定这一物理行，不扩展到整个语句、函数或文件。同一行的多个字面量仍只有一条 R8，但须全部列入审阅。
4. case-id 在本次扫描集合中唯一。每个 ID 在仓库维护的审计清单中唯一登记，登记字段包括规则、用途、相对文件、物理行、整行 UTF-8 内容的 SHA-256、测试函数和审阅理由；任意不一致均拒绝。行移动或内容变化要求重新审阅，不能自动刷新哈希。
5. 测试函数必须可由 AST 定位；装饰器参数中的命中绑定被装饰函数，函数体中的命中绑定其最外层 `test_*` 函数。登记的用途和函数存在只说明声明可定位，不证明测试有效。

实现时清单以受版本控制的 Python 常量表保存，放在扫描器中；不导入或执行目标测试，不增加任意外部清单读取入口。本轮不创建清单，也不填造审阅批准或测试证据。

### 拒绝和审计输出

解析器应分别返回 accepted 与 rejected，字段限定为规则、相对文件、行号、用途、case-id、固定原因码；不回显原行、路径字面量或异常文本。候选声明有误不得静默忽略：预留 `R8_DECLARATION_INVALID`、`R8_DECLARATION_SCOPE`、`R8_DECLARATION_UNBOUND`、`R8_DECLARATION_STALE`、`R8_DECLARATION_DUPLICATE` 固定原因码。

词法错误或 AST 失败时，文件内候选声明均不生效；可用行级前缀识别记录无效候选，但它不能授予任何权限。未知规则/用途、超长 ID、重复 ID、缺登记、哈希不符、无 R8 命中、旧 noqa 已遮蔽该命中、跨行或越界声明均拒绝。多个原因按上述校验顺序取首项，输出按文件与行排序；重复 ID 的所有参与项均拒绝，不采用先到先得。

本切片不接入生产退出码。未来 CLI 接入时，无效声明应作为独立 HIGH 发现，使普通及 strict 模式都失败；有效声明仍不能改变 R8 阈值。此项是后续要求，当前 CLI 尚无这些原因码和 HIGH 检查。

### 六处现有发现的候选审阅表

以下是当前源码位置和已有断言，不是已批准的用途清单，也不是本轮重新运行了这些四模块测试的声明。

| 当前位置 | 候选用途 | 已有测试与断言边界 |
|---|---|---|
| `tests/test_git_publish.py:78` | rejected-input | `test_remote_allowlist`：无 os.open、审批或 Git 调用；Git 为替身 |
| `tests/test_platform_eval.py:124` | rejected-input | `test_manifest_rejects_invalid_or_overlapping_tasks`：仅读取指定清单一次，指定访问入口零调用 |
| `tests/test_platform_tools.py:58` | rejected-input | `test_paths_rejected_before_backend`：拒绝路径，指定文件遍历入口和 backend 守卫 |
| `tests/test_triage_eval.py:247` | rejected-input | `test_markdown_tools_reject_unsafe_paths`：准确错误码，父类 dispatch 零调用 |
| `tests/test_platform_tools.py:224` | redaction-canary | `test_backend_errors_do_not_leak`：异常文本替换为固定 BACKEND_ERROR |
| `tests/test_platform_tools.py:234` | redaction-canary | 同一测试：失败 stderr 替换为固定 BACKEND_FAILED |

指定调用守卫不是系统调用级隔离；canary 的断言针对工具返回值，不证明日志或所有输出通道都已脱敏。未来登记须附当时文件哈希、具体测试选择及真实结果，不能引用本表自动批准。

### 后续实现验收矩阵

| 类别 | 最小验收要求 |
|---|---|
| 合法声明 | 两种用途、函数体/装饰器、同一行多个字面量；注记出现，原 R8 与严重度不变 |
| 词法/语法 | 字符串、bytes、f-string、多行字符串内伪标记无效；分词失败、ERRORTOKEN、AST 失败不授予注记 |
| 绑定失败 | 无命中、跨行、独立注释、tests 子目录/生产文件、错误函数、哈希过期、未知规则/用途、缺登记、重复 ID 均拒绝 |
| 拒绝独立性 | 带合法声明的 open/pathlib 访问样本仍有 R8；同一行的 R1/R3 等发现不能被注记移除；旧 noqa 与声明冲突须报拒绝 |
| 副作用与输出 | 合成源仅作为数据扫描；禁用执行及目标访问入口；审计字段不包含源行、异常原文或 canary |
| 兼容性 | 当前六条 R8 完整保留；既有注释豁免、UI/导出器回归通过；默认 Findings 与 CLI 无变化 |

首个实现增量完成到纯解析器和上述合成测试即可；不能把本轮设计或已有 583 项回归计为新解析器验收。CLI HIGH 接入与六处登记另分增量。

### 本轮实际证据与风险

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + 既有 dirty。本轮两模块 `tests/test_robustness.py`、`tests/test_ui_report.py` 得到 583 passed / 0 skipped（1.12s）；仓库 Ruff E4/E7/E9/F/I、旧 UI JS 语法和 diff 检查通过。code-only strict 对 57 源码返回 1，六条 R8 保留，hygiene 未运行。75 文件在检查期间指纹一致，采样不代表独占锁。

旧截图读取仍为空，视觉审阅未完成；没有重跑浏览器矩阵、Docker 或付费模型实验。声明可审计性依赖代码审阅，哈希只绑定内容，不证明来源可信或用途安全。下一步在工作树稳定时实现纯解析器；视觉条件恢复后仍优先完成只读 UI 审阅。详见 [本轮记录](plan.md#2026-12-03-r8用途声明契约设计)。
