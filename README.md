# Evolutionary Multi-Agent Collaboration System

[![CI/CD](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml/badge.svg)](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml)

NLP final project — a domain-general task executor that finishes unattended.
Repository: https://github.com/oran2e/evo-mas · Team of 2

## Start here

- **首次使用与现场 Demo**：[`docs/OPERATOR_GUIDE.md`](docs/OPERATOR_GUIDE.md) — 从零启动、界面模板、源码交接主链路、automation、审批与故障排查。
- **课程完成度与补齐计划**：[`docs/COURSE_READINESS.md`](docs/COURSE_READINESS.md) — 题面对照、证据边界、非官方估分和验收门槛。
- 当前功能工作台位于 `ui/app`，使用 `python -m mas.web` 启动；下方旧只读 UI 的历史验收不能替代它的验收。

- **Project handbook** (proposal, roadmap, how we work, deliverables, report skeleton):
  [`docs/HANDBOOK.md`](docs/HANDBOOK.md)
- **System architecture** (contracts, schemas, topology, endpoint probe):
  [`docs/architecture.md`](docs/architecture.md)
- **Execution plan** (8 phases, each with a gate): [`docs/plan.md`](docs/plan.md)
- **Decision log**: [`docs/decisions.md`](docs/decisions.md)
- **Robustness review**: [`docs/robustness.md`](docs/robustness.md)
- **Development prompt** (paste into a coding session to start a phase):
  [`docs/DEV_PROMPT.md`](docs/DEV_PROMPT.md)

20:08 自动化验收：旧只读 UI 安全投影在独立快照中 **437 passed / 0 skipped**，定向 Ruff/JS 语法通过；仅修复测试导入分组，产品行为不变。结果属于 `3633878` + dirty 工作树，不代表浏览器、Docker/live 或新功能工作台验收。详见 [本轮范围与证据](docs/plan.md#2026-11-23-2008-只读-ui-测试-lint-收尾)。

21:08 自动化续验：独立快照 **437 passed / 0 skipped**；真实 Chromium 两视口联合验收，脚本 31 项断言通过（含导出/日志检查，29 项为浏览器断言）。产品/测试未改，浏览器和临时服务已关闭；仍不代表完整视觉、来源绑定或 Docker/live 验收。详见 [当前范围与证据](docs/plan.md#2026-11-23-2108-只读-ui-浏览器联合验收)。

22:08 静态审查：当前源码规则扫描 **9 项命中（1 HIGH / 8 MEDIUM）**，普通模式代码阈值阻断 1 项、strict 阈值阻断 9 项；未运行完整 hygiene/strict CLI，未执行宿主 bootstrap。限定 Ruff、旧 UI JS 语法与 diff-check 通过，产品/测试/规则未改；详见 [规则冲突与后续处理](docs/plan.md#2026-11-23-2208-strict-测试契约静态审查)。

23:08 测试收尾：移除 bootstrap 离线测试中的宿主脚本执行，改为快照/argv/AST 契约，**187 passed / 0 skipped**。源码 R3 HIGH 消除，剩 8 MEDIUM；strict 代码阈值仍未通过，完整 hygiene/strict CLI 未运行。生产行为不变，真实容器运行语义保留为后续验收，详见 [本轮证据边界](docs/plan.md#2026-11-23-2308-bootstrap-离线契约收紧)。

2026-11-24 00:08：补强绝对路径及 Git remote 拒绝测试，**210 passed / 0 skipped**，限定 lint/diff 通过。生产代码与规则未改，源码扫描仍有 8 MEDIUM，strict 尚未通过；不代表真实执行验收，详见 [当前契约与限制](docs/plan.md#2026-11-24-0008-r8-负例拒绝边界补强)。

2026-11-24 01:08：历史上下文压缩补充 **9 项纯内存测试通过（97 项未选，0 跳过）**，限定 lint/diff 通过；现有输入校验下最多 143 次序列化。生产及规则未改，8 MEDIUM 告警保留，strict 未通过；无服务/HTTP、Docker/live 验收，详见 [上界证明与限制](docs/plan.md#2026-11-24-0108-web-历史上下文压缩上界)。

## 协作 MVP 当前状态（2026-11-23）

入口与宿主配置见 **[协作 MVP 操作说明](docs/MVP.md)**。`python -m mas.chat` 使用
`mas/platform.py` 的 `CollaborationSession`：同步、有界的 coordinator / researcher / coder /
reviewer 四角色，各有独立 transcript、workspace 和 JSON 记忆；权限由宿主按角色限制。
`delegate` 递归委派、`finish.files` 显式交接文件，所有角色共享同一 `Budget`。
会话默认 `auto_dispatch=False`，可显式开启 FIFO 有界消息调度；`run_group(goal, recipients)`
按显式角色列表启动并开启调度，无隐式广播或 coordinator。`queued` 仅代表入队。
CLI `mas.chat --group-message` 仍只入队，网页使用 `run_group`；同一会话须在创建线程串行调用。
HITL 仅能由仍持有同一实例的宿主恢复，不能跨进程恢复。

- **本地功能工作台**：`mas.web` 服务 `ui/app`，支持任务、角色消息、人工问答/审批、候选产物
  与 automation；旧 `ui/` 根目录四视图是独立的只读实验控制台。
- **验收边界**：网页 `POST /api/jobs` 支持可选 `checks`，每项包含 `agent/path/contains`，
  接入平台独立 `subtask_verifier(agent, goal, workspace, candidate)` 和最终 `verifier()`。
  宿主按角色检查完成 frame 明确提交的 `finish.artifact/files`；最终取指定角色最后已完成 frame
  的提交清单，安全读取后做大小写敏感 UTF-8 子串匹配，工作区中未提交的文件不算交付。
  省略或空 checks 仍为候选完成、`passed=false / verification=unverified`；配置检查属于
  `verification_scope=smoke`，即使通过也不写入任务成功记忆，不代表语义验收或官方评测。
  先前网页尚未接入两类 verifier 的记录仅描述 checks 接入前状态。
- **automation**：真实间隔定时调度，支持启停与手动运行一次；暂停不取消已排队任务。
  错过的周期不补跑，重启将未结束 job 标为 `interrupted`，重新计算下次时间，不重放旧任务。
  创建支持可选 `checks`，默认 `[]`；旧 version-1 automation/job 缺失该字段时补 `[]`。
  创建配置、手动运行与 tick 生成的 job 均深拷贝 checks；启停接口 `POST /api/automations/{id}`
  仍仅接受 `enabled`，不能编辑 checks。前端新建 automation 已提供 checks 输入。
- **后续任务**：前端可经 `POST /api/jobs/{id}/followup` 创建独立 job，不恢复原 session。
  服务未停止、源 job 为 `completed/failed`、同进程源上下文仍可用且已退出 `running` 时才可用。
  payload 仅含 `text`（最多 4096 字符）和 `recipients`；仅取所选角色最后已完成 frame 明确提交的
  安全文本摘录，历史 JSON 最多 6000 字符，源目标最多 1000、每文件最多 2000、最多 12 个文件。
  新任务使用新预算、新工作区，不继承旧 checks 或审批；源上下文在内存中，重启后不可用于 followup。
  完整限制与前端行为见 [MVP §9](docs/MVP.md#9-本地功能工作台与-automation)。
- **开发评测**：`bench.platform_eval` 提供 `single/multi/memory` 三模式同预算 harness；
  fake 结果标为 `synthetic`，字面 `contains` 只检查最终 Markdown 子串。每个 memory eval
  使用独立训练记忆副本，不回写训练库、不累计其他 eval 经验，不能当作官方成绩或收益证明。

从项目根使用已安装 `requirements.txt` 的 Python 3.11+ 环境启动本地离线工作台：

```bash
python -m mas.web --root runs/web-local --port 8873
```

本机可将 `python` 替换为 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`。
当前真实实例记录为 `runs/web-live-20261123-b`、端口 `8873`；本轮未启动、重启或重新验证该实例。
不要同时占用同一端口或运行目录；live 配置示例与入口差异见 [MVP §9](docs/MVP.md#9-本地功能工作台与-automation)。

已有真实网页消息调度与独立检查实测：**2/2，5 calls、14418 tokens、17.002 秒**。
本次按用户提供的已有记录补记，未重新运行；属于 smoke，非官方评测，不证明多 Agent 增益。

以下为较早 CLI/宿主后端的历史证据，不是本轮网页或新 harness 验收：

- **已有 HKGAI 文本 smoke**：首轮 `TURN_LIMIT` 失败保留；复验为 **19 calls、85789 tokens、
  162.59 秒、3 个专家 candidate**，文本 smoke 通过。这不是课程官方评测，也不证明任务正确率
  或多 Agent 增益。来源为会话根 `outputs/mvp-live-retest-summary.json`，不是本次文档更新重跑。
- 该次 Python / Git 均为 `unavailable`，没有执行 Python/Git。随后已有独立的宿主获批 Python
  后端验收：同目录导入、两断言通过、退出码 0，见 [MVP §6](docs/MVP.md#6-python宿主预拉-digest-镜像逐次人审)。
  本轮仅核对既有安全摘要并同步文档，不是重新执行，也不证明模型自主审批或完整协作执行链。
  Git backend 已实现，但未真实 push；该历史记录不覆盖后来实现的 automation，S-tier 未配置。
- JSON 记忆已实现，可用 `--memory-root` 显式跨会话共享，`--no-memory` 禁止读写；
  同 root/agent 的读改写使用独立文件锁跨线程、进程串行化，并以原子替换持久化。
  尚无性能提升证据，smoke 和未验证候选不写为任务成功记忆。

**两条路线分别记录**：下方 P0–P8 与历史 UI/benchmark gate 属于旧 `bench.runner` →
`mas/orchestrator.py` 实验路线，其 `--multi-agent` 默认关闭、串行 Contract-Net 和同预算收益门禁
不能当成新 platform 功能状态。新 MVP 的实现和文本 smoke 也不替旧路线通过效果、消融或发布门禁。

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

> 2026-11-19 最新授权：推进下一步，同时开展 UI 前端设计，主要设计手册随开发同步。
> 此授权取代旧的“不做前端”限制；保留现有 Python / 原生 tool-call 框架。
> Agent 文档产物仍限 `.md` / `.txt`；静态 UI 及其 JSON 证据投影不是 Agent 产物。

### 旧路线推进边界与历史证据（2026-11-20 快照）

以下 BLOCKED/未运行容器等表述保留当时状态；后续 host-only Docker 和旧协同链复验见
[主手册同日记录](docs/HANDBOOK.md)，新 platform 当前状态见上节。历史推进顺序不构成本次执行授权。

- **历史基线，仅对应 `edf2508`**：15 个公开开发任务 × 3 次重复，19/45，231 calls，
  485,621 tokens，636.43 s。不是当前 HEAD 的新验收，也不是独立 holdout 或增益证据。
- **PR2 Docker：BLOCKED**。2026-11-20 单次空配置探测确认本机 Linux daemon 可用；
  尚未确认获批准的本地 digest 镜像及完整执行门禁，未运行容器验收。
  已有宿主侧一次性审批与受限执行代码及四项 opt-in 测试；daemon 可用、mock 或 skip 均不等于隔离通过。
- multi-agent 仍默认关闭、串行，live 同预算 gate 未通过；memory / evolution 仍受前置 gate 约束。
- UI 是并行的只读展示工作，不改变上述门禁。实现/目标对照见 [主手册 §0.1](docs/HANDBOOK.md)。

### D47 只读 UI：文本间距专项验收（2026-11-21）

产品源码/pytest测试未改。纯合成Chromium页同时覆盖行高1.5、段后2em、字距0.12em、词距0.16em，
320/701/1440三视口四视图及详情态，审阅修订后 **89项通过**。15组合无整页横向溢出，指定HTML
文本未被所测overflow边界裁剪；搜索/筛选及Enter详情往返通过。浏览器/服务关闭，七项指纹与D46一致。
本轮UI **437 passed**、显式排除Docker离线 **1329 passed**；CI指定Ruff、JS、strict、diff通过。
首轮83项也通过，但探针有覆盖缺口，已保留并以verified证据为准；不称产品修复。详情见plan D47。
不覆盖SVG、原生控件字形、遮挡/重叠、clip-path、视觉审阅、真实缩放或完整WCAG。可信绑定与运行门禁不变。
下一步优先原生筛选控件/图表的独立可读性审阅；不要重复本轮间距矩阵或继续生成未审阅截图。
以下D46及更早结果仅作历史。

### D46 只读 UI：指定重排与对比度验收（2026-11-21）

本轮不改产品源码/测试，新增独立合成Chromium验收：320/390/1440 CSS像素四视图，46项断言
通过。12个视口/视图组合无整页横向溢出；指定文本计算样式共161样本（跨视口重复采样），最低
对比度4.8237:1；另含详情Enter激活/焦点几何、3项路由拒绝及指纹稳定。不是完整WCAG或真机验收。
UI专项437、排除Docker离线1329 passed；CI指定Ruff、JS、strict及diff通过，详见plan D46。
截图读取仍未返回可视内容，**视觉审阅未完成**；初次自动点击在视口外被拒绝，保留中断证据后
改用聚焦加Enter，不是产品缺陷修复。生产可信绑定与Docker/live/轮换门禁保持未完成。
以下D45及更早结果仅作历史。

### D45 合成一致性 CLI：资源释放回归（2026-11-21）

仅扩充 `tests/test_local_consistency.py`，新增13个指定退出路径回归，首次通过；不修改生产CLI。
使用真实FD、所有权跟踪及返回后的`EBADF`断言，覆盖正常/无sidecar、目录/成员I/O故障、解析/
摘要拒绝、最终复核、两处中断及关闭后报错。已有清理实现通过，不宣称修复了已证实的泄漏。
不是所有故障点或OS close/EINTR语义的证明，也不是可信来源/隔离验收。最新实际结果见plan D45。
本轮UI未改、浏览器未运行；以下D44结果仅保留为历史。CLI永久unbound，运行门禁保持。

### D44 合成本地一致性 CLI：拒绝重复参数（2026-11-21）

`scripts/verify_local_bundle.py` 在D43实验实现上收紧CLI输入：`--root`、`--expected-run-id`、
`--expected-commit` 各只能出现一次，同值重复也在打开目录前拒绝；空格/等号语法均覆盖。
新增12个回归实例先红后绿，含真实子进程与诊断不泄露断言；本轮一致性81、UI437、排除Docker
离线1316 passed，真实Chromium既有UI矩阵40项通过。具体范围及证据见plan D44。
仅接受受控合成目录的固定四个文件，以大小/字节摘要和外部预期run/commit检查本地一致性。
结果为`local_consistent`/`unbound`/`invalid`，始终`trusted_origin=false`且`source_binding=unbound`。
拒绝软/硬链接、路径穿越、超限、畸形清单及观察到的替换；不解析payload语义、不证明源码或执行，
不是原子快照/完整防重放。**这不是D42生产sidecar或可信绑定**，不用于私有报告、不接入UI、不解锁gate。

### D42 来源绑定设计（2026-11-21，生产绑定尚未实现）

[architecture §18.3.1](docs/architecture.md) 固定最小契约：操作者声明、本地字节一致性与
受信来源分别处理；拟议sidecar绑定报告/投影/实际执行快照和安全输入，默认私有。独立宿主
验证器使用报告之外的信任策略，不由浏览器或报告自身授予信任。第一版拟拒绝dirty快照绑定，
但不清理或提交现有工作树；签名渠道尚待评审，本轮不操作凭据。**设计不等于实现，hash不等于
真实性，可信来源也不解锁运行门禁。** D40/D41及schema保持不变；本轮既有链路复验见plan D42。

### 只读实验控制台（合成报告的真实浏览器检查已通过，完整契约未收尾）

本节仅适用于旧 `ui/` 根目录的 `index.html/app.js/styles.css`，不描述 `ui/app` 功能工作台。
旧控制台已有原生 HTML/CSS/JavaScript、零第三方依赖的静态页面，包含
**overview / task 筛选与详情 / gates / design** 四视图。浅色背景、深色文字、teal 重点色；
2026-11-20 D31 已用合成报告完成真实浏览器 **27 项检查**：四视图、键盘焦点、未知/零、
repetition/crashed 标签与详情、状态筛选、非法/缺失字段拒绝、reduced-motion 媒体匹配与窄屏。
浏览器和本地服务已关闭；不等于完整视觉/无障碍审计。无执行或审批 HTTP API。

`scripts/export_ui_report.py` 已将 runner **schema 2** 白名单投影为 **UI schema 1**。
来源 commit 为操作者声明，不自动证明历史/当前验收或绑定。新增 `source.token_source` 封闭枚举，
缺失为 unknown；UI 显示提供方计量或保守预留、合成用量、无计量或未知，不从 backend 补猜。
summary 的 calls/known_tokens/elapsed_s、task 的 calls/elapsed_s 在源字段缺失或 null 时
投影为 null、显示“未知”，显式零保留，不从其他字段补猜。旧数字投影仍兼容；UI schema 1
直接缺少这些字段仍拒绝。D31 已将 repetition/crashed 缺失或 null 也投影为 null：
UI 显示未知，保留显式 0/false/true，提供独立“崩溃状态未知”筛选，不改写 passed 判定。
旧数字/布尔投影兼容，但无法逆推出旧默认值来源。
D32 新增八字段预算配置白名单及概览只读展示：源对象/字段缺失或 null 显示未知，保留零/false，
不补默认值；旧投影整体缺 budget/null 兼容，提供对象则要求八个 nullable 字段齐全。
配置声明不证明有效执行/审批，未包含时间预算，不能认定同预算对照。
D33 补评测协议八字段声明快照：版本/策略/split/任务数及四项互斥或非空声明，缺失为未知，
显式0/false保留，split 冲突拒绝；不透传 manifest 文件信息、warnings 或覆盖明细。
旧投影整体缺协议/null 兼容；对象须八字段齐全。本页不验证 manifest/任务绑定，不证明独立
holdout、防泄漏或 gate 通过；可信绑定和完整视觉/无障碍审计仍待完成。
D41（11-21 06:08）补门禁清单完整性：baseline/docker/multi-agent/memory必须各出现一次，
空清单、遗漏、重复、未知或额外项拒绝整份导入；完整清单允许重排，不改变任务passed。
新增8实例先红（6失败/2通过）后绿；专项 **437 passed**，排除真实Docker的离线全套
**1235 passed**。本轮真实浏览器结果、命令与局限见 plan D41；仍为3633878 + dirty未提交，
没有新增执行/审批接口，不验证标题/详情真实性或可信报告绑定。以下D40及更早结果为历史。
D40（11-21 05:08）修复展示层信任边界：UI 只接受门禁 `pending/blocked`，直接导入
`passed` 会拒绝整份报告；任务通过语义不变。Commit 标为操作者声明，未核验绑定警告固定在
HTML 中，不受报告备注覆盖；备注仍以不可信文本显示。不是签名验证或可信证据绑定。
新增13个回归实例先红（5失败/8通过）后绿；专项 **429 passed**，排除真实Docker的离线全套
**1227 passed**；真实Chromium在1440/390px两视口 **34项通过**，浏览器/服务关闭、源码指纹一致。
Ruff/JS/strict/diff通过；仍为3633878 + dirty，未提交。实际命令与证据见 plan D40；
完整视觉/无障碍、跨引擎/真机、可信绑定和Docker/live门禁仍未完成。以下D39及更早结果为历史：
D39（11-21 03:08）补真实键盘横滚两端专项，未改产品源码。首次错误假定700px应溢出，
24项后失败并留证；独立副本按顶部导航断点修正预期，真实Chromium五视口 **58项通过**。
701/390/320px实测横滚3/112/182px，1440/700px无需横滚；从右端Tab可见任务、详情返回及
反向退出通过。本轮专项 **416 passed**、排除真实Docker离线全套 **1214 passed**，
Ruff/JS/strict通过，浏览器/服务关闭、源码指纹一致；详细命令/失败证据见 plan D39。
仍为3633878 + dirty，不是干净HEAD/CI、模型或隔离验收；几何不等于遮挡/完整WCAG，
截图视觉审阅、跨引擎/真机与可信绑定仍待补。以下 D38 及更早结果为历史：
D38（11-21 02:08）补真实 Shift+Tab 精确停靠顺序及响应式反向方向键验收，未改产品源码。
首试遗漏表格滚动容器/tabpanel，25项检查后断言失败；独立 verified 副本补齐停靠点，
真实 Chromium 五视口 **304项通过**；本轮专项 **416 passed**、离线全套 **1214 passed**
（显式排除真实Docker），Ruff/JS/strict/diff通过，浏览器/服务关闭，五项源码指纹一致。
普通控件检查外框几何和九点命中；大tabpanel仅检查焦点样式与可见交集，不承诺整框可见。
基点3633878 + dirty，不是干净HEAD/CI或模型/隔离验收；失败证据和范围见 plan D38。
D38当时未覆盖横滚两端（现由D39专项补充）；截图视觉审阅、完整无障碍与可信绑定仍缺。以下 D37 及更早结果为历史：
D37（11-21 01:08）真实键盘复现 701×844 下详情标题外框底部超出视口约7px；
只为标题设置8px滚动留白，并在产品聚焦后 nearest/instant 滚动，补一个结构回归。
验收脚本不代替产品滚动，首次与修正探针的失败证据均保留；修改后专项416、离线全套1214
passed（排除Docker），真实Chromium134项通过，浏览器/服务关闭；实际命令和范围见 plan D37。
不改导出器/schema/执行器，不解锁 Docker/live；五种视口的采样几何检查不是完整无障碍认证。
以下 D36 及更早数据为历史：
D36（23:08）修复小字配色：muted=#5c6b80、accent=#076e65，导航编号 opacity=1，设计令牌说明同步。
新增14项配色回归和1项透明度守卫；专项 **415 passed**、排除真实Docker的离线全套 **1213 passed**。
11-21收尾重新实测：专项415、离线全套1213 passed；真实Chromium **70项通过**，浏览器/服务关闭。
仅修正独立验收脚本的视口滚动与neutral负对照，保留旧点击失败、本轮首试负对照失败证据；
五项源码指纹一致，未改产品源码。完整命令、范围及证据见 plan 的 D36 联合验收收尾。
不改 exporter/schema/JS/执行器，不代表完整 WCAG、非文本对比度或截图视觉验收。
以下 D35 及更早数据为历史：
D35（22:08）用 CSS `transition:none` 修复动态 reduce 切换后旧过渡继续存活的问题。
当时专项 **400 passed**、排除真实 Docker 的离线全套 **1198 passed**；Ruff/JS/strict/diff通过。
真实 Chromium **35 项通过**：桌面/窄屏各两轮暂停真实过渡再切换取消，四视图及实际移动布局
ArrowDown 滚动；浏览器/服务关闭、源码指纹一致。未改 exporter/schema/JS 或执行器。
截图视觉审阅和完整无障碍、可信绑定仍未完成；3633878 + dirty，不是干净 HEAD/CI 或运行门禁
通过。详细命令/证据/边界见 plan D35；以下 D34 及更早结果均为历史：
D34 修正响应式键盘导航：≤700px 用左右键切换视图，>700px 用上下键；Home/End、循环与
焦点跟随保留，非布局轴方向键保留默认行为。新增两个实际 Node 导航回归实例。
D34 当时专项 **399 passed**、排除真实 Docker 的离线全套 **1197 passed**；Ruff/JS/strict/diff通过。
真实浏览器最终 **53 项通过**，浏览器/服务关闭，源码指纹一致；首次fixture缺时间和动态切换
动效的时序失败均保留证据。最终动效仅验证预设reduce；动态切换立即取消已有过渡仍待修复。
截图未完成视觉审阅；基点3633878 + dirty，不是干净HEAD/CI或Docker/live；详细见 plan D34。
以下为历史结果：
D33（20:08 轮次）专项 **397 passed**、离线全套 **1195 passed**（显式排除真实 Docker），
真实浏览器合成协议报告 **21 项通过**；Ruff、JS 语法、strict robustness 和 diff 检查通过。
浏览器/服务已关闭，五项源码指纹收尾一致；基点 3633878 + dirty，不是干净 HEAD/CI 或 Docker/live。
截图读取未返回可视内容，视觉审阅未完成；上述为 D33 历史结果，命令与边界见 plan D33。
以下 D32 也为历史结果：
D32（19:08 轮次）专项 **357 passed**、离线全套 **1155 passed**（显式排除真实 Docker），
真实浏览器合成预算报告 **16 项通过**，浏览器/服务已关闭；五个源码指纹在收尾时核对一致。
截图未完成视觉审阅；D32 当时基于 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty 工作树，
不是干净 HEAD、远程 CI 或 Docker/live 验收。详细命令、结果及剩余边界见 plan D32。

历史 D31 专项 **270 passed**、离线全套 **1068 passed**（显式排除真实 Docker）；
Ruff、JS 语法、strict robustness 与 diff 检查通过；实际命令及证据见 plan D31 记录。
基点 3633878 + 未提交工作树，不是干净 HEAD/远程 CI 或模型/隔离验收。
不从成功率推导 Docker 或实验 gate 已通过。本轮不读取私有报告、不生成 `ui/report.json`。
以下命令供获准后导出与本地预览：

```bash
# 从项目 root 执行；<SHA> 应是报告对应的源码提交，不是随意取当前 HEAD
python scripts/export_ui_report.py --report <report.json> --out ui/report.json --commit <SHA>
# 推荐：仅暴露 ui/，并先确认其中没有符号链接指向仓库外或私有文件
python -m http.server 8765 --bind 127.0.0.1 --directory ui
```

仅在开发时需要核对源码文档相对入口，才临时从项目 root 运行：

```bash
python -m http.server 8765 --bind 127.0.0.1
```

此时打开 `/ui/`。**root 预览仅限开发本地，不推荐托管项目 root**：静态服务会暴露可读取的
仓库文件，gitignore 不提供 HTTP 保护。优先使用仅 serve `ui/` 的方式；正式只发布审核后的
`ui/`。design 中的 `../docs/HANDBOOK.md` 等相对链接是本地源码入口，在仅 serve `ui/`
或正式部署时不会自动可用；手册需单独发布并明确配置链接，不能为修复链接扩大服务根目录。
完整设计、安全边界与同步清单见 [主手册](docs/HANDBOOK.md) 和 [架构 §18](docs/architecture.md)。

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
python -m bench.runner --backend live --allow-live --env-file /absolute/path/.env --tasks bench/tasks/development --out runs/phase2/baseline-live.json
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

完整 P2 门禁**尚未通过**。坚持**不换 Python 框架**；旧“不做前端”限制已由
2026-11-19 最新授权取代，只读 UI 与手册同步并行推进，运行能力仍按以下顺序解锁：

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
