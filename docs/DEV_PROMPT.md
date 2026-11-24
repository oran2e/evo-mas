# Development Prompt — paste this back to start coding

> 当前交接更新于 2026-11-23。仅复制“当前开发交接”代码块；下方 2026-11-21 交接和旧 Phase 1 prompt
> 作为历史保留，不再执行。其中旧工作区、CI 已绿、不做 UI、自动 commit/push 均不是当前指令。

## 当前开发交接

操作入口见 [MVP.md](MVP.md)。以下状态只引用已实现代码与已有本地证据。

```text
工作树 /Users/zicheng/WorkBuddy/2026-11-19-13-46-17/evo-mas-next。
先确认现有 dirty/untracked 内容，保留并行工作，不假定分支、HEAD 或远程 CI 状态。

【本次文档范围】
仅编辑 README.md、docs/HANDBOOK.md、docs/architecture.md、docs/plan.md、
docs/decisions.md、docs/DEV_PROMPT.md、docs/MVP.md。
先读七份文档及 mas/platform.py、mas/roles.py、mas/memory/store.py、mas/chat.py。
不运行网络、commit 或 push；不读取 .env/密钥/原始私有转录，不新增 pytest 数量。
保留历史失败、测试数字及原有修改，只补充当前状态与适用范围。

【两条路线】
新 mas.chat → CollaborationSession（mas/platform.py）是同步、有界的四角色运行时；
旧 bench.runner → mas/orchestrator.py 是串行 Contract-Net 实验路线。
旧 --multi-agent 默认关闭与同预算收益 gate 不代表新 platform 未实现；
旧 memory 未实现、SQLite 及 HITL 8 秒降级是旧记录/设计，新 MVP 的实现见 architecture §19。

【当前实现】
coordinator/researcher/coder/reviewer 工具权限不同，各自独立 transcript/workspace/JSON 记忆。
所有角色共享 Budget；delegate 递归压栈，禁止活动角色循环委派，finish.files 显式交接。
交接路径依实际 mapping.original_name/path 获取；finish 返回候选，不等于独立验证。
message/human_message 只返回 queued，不会自动调度；HITL 仅同进程同实例 resume(answer)。
默认 CLI FakeLLM 只是单角色入口 demo，不证明四角色效果。
JSON 记忆默认本会话，--memory-root 显式跨会话，--no-memory 禁止读写。
smoke、专家 candidate 与未验证候选不记为任务成功；没有记忆性能提升证据。

【已有证据与禁止推断】
可读会话根 outputs/mvp-live-retest-summary.json：HKGAI 复验 19 calls、85789 tokens、
162.59 秒、3 个专家 candidate，文本 smoke 通过；首轮 TURN_LIMIT 失败保留。
verification_scope=smoke，不是课程官方评测、完整任务验收或效果提升证据。
该次 Python/Git 均为 unavailable，没有执行 Python/Git。
Python 后端另有独立宿主获批验收，见 MVP.md §6 及 outputs/mvp-python-verification.json：
同目录导入、两断言通过、退出码 0；13:08 轮次仅核对既有安全摘要并同步文档，未重新执行。
不将其视为模型自主审批、完整协作执行链或后续执行授权，也不以旧 host-only Docker 复验替代。
Git backend 已存在但未真实 push；AutoScale/S-tier 未配置，不可声称启用。

【收尾】
核查七文件差异与空白错误；区分既有改动和本次增量。
报告文档变更及 Python 既有验收范围、完整协作执行链、真实 Git 发布、同预算对照、记忆消融等遗留。
历史提交计划和命令示例不构成本次执行授权。
```

## 2026-11-21 开发交接（历史，不再复制执行）

以下保留原文；旧文档白名单、memory 未实现和 UI 下一步均只代表当时状态。

```text
你是本项目实现工程师。先确认当前工作目录确为 evo-mas-next 仓库，不假定分支或 CI 状态。
仓库沿用 https://github.com/oran2e/evo-mas，不改名、不更换 Python / 原生 tool-call 框架。

【最新授权与优先级】
用户已授权：推进下一步，同时开展 UI 前端设计，主要设计手册同步开发。
此授权取代 D27 与旧 prompt 的“不做前端”限制，其余运行门禁继续有效。
如本次任务仅要求同步文档，只改 README.md、docs/HANDBOOK.md、docs/architecture.md、
docs/plan.md、docs/decisions.md、docs/DEV_PROMPT.md，不实现下面的代码目标。
不创建新的 md，不读取 .env，不提交或 push，不编造新测试结果。

【先读】
读 HANDBOOK §0.1–§0.4、architecture §16–§18、plan 最新验收与计划、decisions D28–D47;
再读本次允许改动的代码/测试。历史目标和测试数不能当作当前实现或验收。

【D47收尾与下一安全增量】
D47不改产品源码/测试，合成Chromium文本间距1.5/2/.12/.16专项最终89项通过；320/701/1440
四视图及详情15组合无整页横滚，指定HTML裁剪/按钮标签几何及搜索筛选/Enter往返通过。
UI437/排除Docker离线1329 passed，CI指定Ruff/JS/strict/diff通过，七项指纹与D46一致。
首轮83项保留，审阅修订探针补嵌套文本/非空样本/client边界/详情态及清理，不算产品修复。
未测SVG/native控件字形、clip-path、遮挡、实际缩放或完整WCAG；未生成截图，视觉审阅仍未完成。
下一安全切片优先原生筛选控件/图表独立可读性审阅；需可靠检查或可查看图像，否则报告阻塞停止。
不重复相同间距矩阵，不继续生成未审阅截图；运行门禁与永久unbound不变。详见plan D47。
以下D46为历史：
【D46收尾与下一安全增量】
D46不改产品源码/测试；新增纯合成Chromium320/390/1440四视图验收46项通过，12组合无整页横滚，
指定文本计算样式161样本最低对比度4.8237:1。详情Enter激活、焦点几何与3项路由拒绝另测；
UI437/排除Docker离线1329 passed、CI指定Ruff/JS/strict/diff通过。源码指纹与D45一致。
初次视口外自动点击被拒绝，保留证据后改聚焦加Enter，不能称产品修复。截图读取无可视内容，
视觉审阅仍未完成；不是完整WCAG、缩放、屏幕阅读器或真机。详见plan D46。
下一安全切片优先真正可查看的截图审阅或独立缩放/文本间距检查；不重复同一重排/FD矩阵。
若图像输入仍不可用，明确阻塞，不持续生成截图冒充视觉进展。运行门禁与永久unbound不变。
以下D45为历史：
【D45收尾与下一安全增量】
D45仅新增13个真实FD资源释放回归，首试全绿，不修改生产CLI；覆盖指定拒绝/正常退出路径，
不声称全部系统调用失败点或OS close/EINTR歧义。描述符所有权、EBADF、中断传播和诊断边界
均有断言；本轮离线实测详见plan D45。UI未改且本轮未启动浏览器，D44浏览器结果仅作历史。
下一安全增量优先独立视觉/无障碍审阅，不重复参数判重/相同释放矩阵，不扩展私有报告扫描。
来源绑定最小设计已写于architecture §18.3.1；生产sidecar/受信启动器/签名渠道仍未实现。
以下D44为历史：
D44收紧verify_local_bundle.py的root/run/commit参数唯一性：同值或异值重复均在目录打开前拒绝，
空格/等号语法均覆盖。新增12回归先红后绿，含真实CLI子进程；本轮一致性81/UI437/排除Docker
离线1316 passed，真实Chromium既有合成UI矩阵40项通过；六文档同步，3633878 + dirty未提交。
它仅核验固定合成payload的字节一致性，不验证报告/投影语义、源码或执行，不接入UI；
始终trusted_origin=false/source_binding=unbound，实际结果与局限见plan D44。
D44当时建议的资源释放拒绝路径已由D45补充指定矩阵；独立视觉审阅仍待完成。
保持unbound/local_consistent/invalid，不称可信验证；
后续trusted_origin必须由报告外信任策略核验受控启动器及执行渠道，不能给任意上传报告补签。
dirty工作树只保留局部指纹，不自动清理/提交；第一版绑定拟仅支持不可变干净执行快照。
不生成/读取密钥，不开放新HTTP接口，不修改D40/D41门禁；先写篡改/重放/输入范围回归。
D42仅是设计和既有只读链路复验，实际结果见plan D42，不计新增绑定能力通过。

【事实与 gate】
- edf2508 历史基线：15 个公开开发任务 × 3，19/45，231 calls，485,621 tokens，636.43 s。
  不是当前 HEAD 新验收、独立 holdout 或改进证据。
- PR2 宿主一次性审批、受限 Docker 和四项 opt-in 测试已存在；11-20 探测 daemon 可用。
  获批准的本地 digest 镜像与完整执行门禁未确认，真实验收仍 BLOCKED；无 Agent shell 或宿主回退。
- UI/导出器已有代码；runner schema 2 → UI schema 1，新增封闭 token_source 来源及未知兼容。
  D30 已将 summary calls/known_tokens/elapsed_s、task calls/elapsed_s 源字段缺失/null
  投影为 null 并显示未知；显式零保留、旧数字兼容，UI 直接缺字段仍拒绝，不从其他字段补猜。
  D31 将 repetition/crashed 源字段缺失/null 投影为 null，显式 0/false/true 保留。
  UI 详情/标签/可访问名称显示未知，增加独立崩溃未知筛选；passed 判定与汇总不改写。
  旧数字/布尔投影兼容，直接缺 UI 字段仍拒绝。
  D32 已补八字段 budget 白名单与概览展示：源对象/字段缺失/null→未知、零/false保留。
  旧 UI 投影整体缺 budget/null 兼容；提供对象须八个 nullable 字段齐全。不补默认值，
  配置不证明审批或执行有效，缺时间预算不能认定同预算。
  D33 补协议八字段声明快照：版本/策略/split/任务数和四布尔。源缺失/null未知，零/false保留，
  split冲突拒绝；旧UI整体缺协议/null兼容，提供对象须八字段齐全；自由文本及文件信息不透传。
  不验证manifest/任务绑定，不证明独立holdout/防泄漏/gate通过；以下 D33 为历史验收。
  D33 专项397、显式排除真实Docker的全套1195 passed；Ruff/JS/strict/diff通过。
  合成协议报告真实浏览器21项通过，浏览器/服务关闭，五项源码指纹收尾一致；截图视觉审阅未完成。
  可信绑定、完整视觉/无障碍仍待完成。以下为 D32 历史结果：
  D32 专项 357、显式排除真实 Docker 的全套 1155 passed；Ruff、JS 语法与 strict 安全检查通过。
  D32 合成预算报告真实浏览器 16 项通过，浏览器/服务均已关闭；源码指纹收尾核对一致。
  D31 历史专项270/全套1068、浏览器27项保留在 plan 历史记录，不混作本轮结果。
  截图已生成但未完成视觉审阅；reduced motion 仅验证媒体匹配，非完整无障碍/动效审计。
  D33 基点仍为 36338789f548dad8e514b3132ae8596dec7a2343 + dirty worktree；不是干净 HEAD/CI 或模型/隔离证据，详见 plan D33。
  D34 修正响应式导航：≤700px 左右键、>700px 上下键，Home/End与循环保留；非轴键不拦截。
  两个新增 Node 实例覆盖真实导航函数；专项399、排除真实Docker的全套1197 passed，
  Ruff/JS/strict/diff通过。浏览器验收脚本首次缺必填合成时间，修复fixture，不放宽导出器。
  最终真实浏览器53项通过，浏览器/服务关闭，源码指纹一致；失败记录保留，详见plan D34。
  预设reduce通过，动态切换立即取消已有过渡仍待修复；实际滚动位移和截图视觉审阅未完成。
  D31–D33脚本仅为历史证据，旧的桌面左右键假设已被D34取代。
  D35 用 reduce 下 transition:none 修复旧过渡取消；只改CSS和一个静态回归，未改schema/JS。
  D35当时专项400、显式排除真实Docker的全套1198 passed，Ruff/JS/strict/diff通过；真实Chromium
  35项通过，桌面/窄屏各两轮暂停真实CSS过渡再切换取消，并测ArrowDown实际滚动不切tab。
  浏览器/服务关闭、源码指纹一致；截图视觉审阅未完成。不是所有动画/WCAG/真机/运行门禁验收。
  D34动态切换待修复条目现由D35收尾；后续优先独立视觉/无障碍审查与可信证据绑定。
  D36 修复小字对比度：muted=#5c6b80、accent=#076e65、导航编号opacity=1；设计令牌文字同步。
  新增14配色回归和1透明度守卫，先验证旧样式7失败/8通过，再修复。真实浏览器针对纯色文本样本；
  实际结果见plan D36，不等于完整WCAG、非文本对比度、焦点无遮挡或截图视觉审阅。
  11-21 D36 收尾：旧记录50项后窄屏任务点击超出视口失败，不计通过；独立验收副本先实际滚动，
  检查目标视口边界和中心命中，再真实点击，不改UI源码；负对照临时使用neutral类而非fake的warning类。
  重新实测415/1213 passed（全套排除Docker）；真实Chromium70项通过，浏览器/服务关闭、指纹一致。
  首试63项后负对照失败也保留，不计通过；完整结果见plan的D36收尾节。
  D37（11-21 01:08）复现并修复701×844详情标题焦点外框约7px被裁剪：标题8px scroll-margin，
  focus后nearest/instant滚动，新增一个结构守卫。三份产品/测试文件最小修改，导出器/schema不变。
  保留首试与修正探针的失败证据；修改后416/1214 passed（全套排除Docker），真实Chromium
  五视口134项通过，浏览器/服务关闭、指纹稳定。详见plan D37，不等于完整WCAG/视觉审阅。
  D38（11-21 02:08）仅扩展独立验收，不改产品源码。首试遗漏.table-scroll/tabpanel等停靠点，
  25项后精确目标断言失败，保留证据；verified副本逐次Shift+Tab立即断言精确目标，不用搜索循环。
  五视口反向路径及响应式ArrowLeft/ArrowUp循环补齐，真实Chromium304项通过，两轮浏览器/服务关闭。
  大tabpanel仅检查焦点样式与可见交集，普通控件仍检查外框几何/九点命中，不声称面板整框无遮挡。
  本轮416/1214 passed（全套排除Docker），Ruff/JS/strict/diff通过，五项源码指纹一致；详见plan D38。
  3633878 + dirty，不是干净HEAD/CI或模型/隔离证据；下一小增量可补横滚两端或可信绑定设计。
  D39（11-21 03:08）新增横滚两端独立验收，未改产品源码。首试width<1000溢出假设错误，
  24项后在700px失败；保留证据，verified按响应式布局修正预期，真实Chromium五视口58项通过。
  701/390/320px实际横滚3/112/182px，1440/700px无需横滚；右端Tab保持/恢复首列任务可见，
  详情返回和反向退出通过。两轮浏览器/服务关闭，五项指纹一致，416/1214 passed（排除Docker），
  Ruff/JS/strict通过，实际命令见plan D39。几何采样不等于遮挡/轮廓颜色/完整WCAG。
  下一安全增量优先截图视觉审阅或可信绑定设计；完整无障碍/跨引擎/真机仍缺，仅用现成工具。
  D40（11-21 05:08）修复导入信任边界：gateLabels仅pending/blocked，passed拒绝整份报告；
  任务passed不变。Commit标为操作者声明，未核验绑定/不能解锁门禁的警告固定在HTML，不依赖notice。
  备注标为不可信文本并继续textContent渲染；不验证签名、来源或工作树，不收紧门禁自由文本。
  新增13实例先红5失败/8通过后修复；专项429、排除Docker离线1227 passed，真实Chromium两视口
  34项通过，浏览器/服务关闭、五项指纹一致；Ruff/JS/strict/diff通过，实际命令见plan D40。
  仍为3633878 + dirty未提交；这是展示层防误导，不是可信绑定或运行门禁验收。
  下一步优先可信报告绑定方案或独立截图视觉审阅；不得简单重新开放导入passed。
  D41（11-21 06:08）要求baseline/docker/multi-agent/memory四ID各一次，完整清单可重排；
  空/遗漏/重复/未知/额外项拒绝整份报告，不补造门禁；任务passed和D40状态限制/固定警告不变。
  新增8实例先红6失败/2通过后绿；专项437、排除Docker离线1235 passed。真实浏览器结果见plan D41。
  本轮仅改app.js/test_ui_report.py和六份文档，不改exporter/schema/CSS/执行器；仍未提交。
  title/detail仍不可信，可信绑定与完整视觉/无障碍待补，不能凭清单完整性解锁运行。
- multi-agent 默认关闭且串行，live 同预算 gate 未过；memory 未实现，仍被前置 gate 阻挡。
- 运行顺序 baseline → 隔离与审批 → multi-agent → memory/evolution；UI/文档仅并行展示线。

【本轮代码目标：仅在实现任务授权范围内执行】
1. ui/：原生 HTML/CSS/JavaScript、零第三方依赖，无构建工具、CDN 或远程字体。
   四视图：overview、task 筛选与详情、gates、design；均只读，无执行/审批 HTTP API。
2. scripts/export_ui_report.py：只接受 runner schema 2，以嵌套字段白名单生成 ui/report.json。
   保留来源 commit、历史/当前标记、backend/token 来源和 null；校验类型/长度，未知字段不导出。
   不输出凭据、环境、绝对路径、prompt、转录/trajectory、工具参数/输出、产物或预期答案、原始错误。
   浏览器仅读取同源静态投影，安全文本渲染；不上传、不支持任意路径/URL、不发起模型调用。
3. UI：浅色背景、深色文字、teal 重点；可见 accessible focus、语义化控件、reduced motion、
   responsive 窄屏布局；缺失/空/错误状态明确，不使用伪造数据兜底，不从 TCR 自动解锁 gate。
4. 在单独允许的测试文件范围内补真实 Docker opt-in 入口；daemon 不可用就明确 blocked/skip，
   不安装、启动或更改 daemon 来绕过阻塞；真实执行另需环境就绪和授权。
5. 同步六份主要设计文档，按 HANDBOOK §0.4 核对实现/目标矩阵、数据边界和证据范围。

【导出及预览约定：实现后才运行】
从项目 root：
python scripts/export_ui_report.py --report <report.json> --out ui/report.json --commit <SHA>
<SHA> 必须对应输入报告的运行源码版本；不是默认取当前 HEAD，不是新验收证明。
推荐只 serve ui/，先检查静态目录内容及符号链接：
python -m http.server 8765 --bind 127.0.0.1 --directory ui
只有开发本地联查源码文档时，才临时使用 root 预览（UI 入口 /ui/）：
python -m http.server 8765 --bind 127.0.0.1
不推荐托管项目 root；gitignore 不能保护 HTTP 可读取文件。正式仅发布审核后的 ui/。
../docs/HANDBOOK.md 等相对链接是本地源码入口，only-serve-ui 时不可用；手册需单独发布
并配置链接，不能为修复链接扩大服务根目录。

【验证与交付】
只执行当前任务授权的检查；文档任务先做限定 diff 与 git diff --check，不触发 live/Docker。
实现任务分别检查白名单导出、schema/未知值/恶意文本、四视图筛选与错误状态、focus/
reduced motion/窄屏布局；只报告真实执行的结果，未执行写明原因，不预填通过数。
Docker 实测与离线测试、当前 HEAD 与历史 edf2508、代码存在与 gate 通过必须分开说明。
有授权且需要时才查询具体 HEAD 的 CI；历史 CI 和徽章不能替代当前检查。
不要改动并行工作者的文件，不自动 commit/push，不输出凭据或完整原始报告。
```

## 历史归档：原始 Phase 1 prompt（已被上方交接取代，勿执行）

旧内容保留用于说明项目演进。下方“全部 SETTLED”“不做 UI”“CI 已绿”、旧工作区及
自动提交/push 是当时约定，现均不能作为操作授权；当前边界以上方交接和 D28 为准。

```text
你是本项目的实现工程师，现在开始写代码。

工作区：/Users/zicheng/WorkBuddy/2026-10-27-15-39-08
仓库：https://github.com/oran2e/evo-mas （main，origin 已配，CI 已绿，team of 2）

【先读，不要动手】
按顺序读：docs/HANDBOOK.md（§0–§4、§6）、docs/architecture.md（尤其 §3/§4/§6/§10/§14/§15）、
docs/plan.md（Phase 1 与 Standing rules）、docs/robustness.md、scripts/robustness_check.py、
.github/workflows/ci.yml、requirements.txt。
这些文档里的决策全部是 SETTLED：不要重新讨论架构，不要引入 LangGraph/AutoGen 等框架，
不要改仓库名，不要新建额外文档或前端。

【TASK：只做 Phase 1，不要提前做 Phase 2–8】
目标：在完全没有 LLM 参与的情况下，让 stub 任务端到端跑绿。按此顺序实现：
1. mas/llm.py — OpenAI 兼容客户端（base_url / model 从 .env 读）、预算记账（calls / tokens）、
   全局并发 semaphore ≤4、超时；必须提供 FakeLLM，单测一律不联网。
2. mas/bus.py — append-only 消息总线 + 类型化信封（architecture.md §3）+ per-agent view；
   单测断言「我的 view 不含与我无关的消息」。
3. mas/tools/ — fs.read/write/list 基础版，路径必须解析在 agent sandbox 内；统一返回
   ToolResult(ok, stdout, stderr, artifacts, elapsed_ms)，工具绝不向 agent loop 抛异常。
4. bench/tasks/01_stub.md、bench/metrics.py、bench/runner.py — runner 逐任务隔离异常
   （§15 A3），无论成败都写 report.json；指标 TCR / TCR_sub / ExecTime / Turns / Tokens / CrashRate。
5. tests/ — 为 1–4 写最小单测。

【硬约束】
- key 只在运行时从 .env 读；不写进代码、日志、commit、文档，也不要打印。
- 系统产物只允许 .md / .txt；不做 UI，不解析 PDF/DOCX/PPT。
- 每个 subprocess / HTTP 调用必须带 timeout；工具失败返回 ok=False 而不是 raise；
   禁止裸 except / except: pass / os.system / eval / exec / 硬编码绝对路径。
   这些由 scripts/robustness_check.py 机械强制。
- 用原生 tool calls，不要写 ReAct 文本解析器（§14 已实测 HKGAI 支持）。
- 先单 agent 基线：本阶段不实现多 agent 协商、记忆、HITL、Docker。

【验收：全部要跑，贴出输出】
python scripts/robustness_check.py
python -m pytest -q
python -m bench.runner --tasks bench/tasks/ --out runs/dev/report.json   # 打印 1/1 passed
ruff check --select E4,E7,E9,F --line-length 100 mas bench scripts
并且：FakeLLM 路径下零网络请求；CI 在 push 后为绿。

【交付方式】
拆成 3–4 个小 commit 分别 push，不要一次性批量提交；message 用
`<type>(<scope>): <imperative>`。最后给出 CI run 链接和 report.json 的关键指标。
遇到与文档冲突或文档没写清的地方，先在回复里指出并给出你的建议，不要擅自改架构。
```

## 历史 Notes for the team（仅对应上方归档 prompt，不适用于当前交接）

- The prompt deliberately **excludes** Phases 2–8. Phase 2 starts only after Phase 1's gate is
  green and `TCR_base / Turns_base / Time_base` are recorded.
- To advance a phase, replace the TASK block with that phase's rows from `docs/plan.md` and keep
  the "先读 / 硬约束 / 验收 / 交付" blocks unchanged.
- Both members should use the same prompt so the code style and the definition of done match.
