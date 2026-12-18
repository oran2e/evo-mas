# Project Handbook — Evolutionary Multi-Agent Collaboration System

## 2026-12-07 19:08 Docker门禁复核与只读回归

本轮保留基点 `4641ce3` 与进入时全部工作树修改；未发现项目工作树上的独立开发进程，现存 WorkBuddy 会话及子进程工作目录不在本仓库。Docker 客户端无法连接 `~/.docker/run/docker.sock`，daemon 不可用，因此未执行隔离测试、未拉镜像，也未安装软件。

使用已有测试环境复跑 `tests/test_ui_report.py`，**539 passed / 0 skipped（0.88s）**；Ruff `E4,E7,E9,F,I`、`node --check ui/app.js`、`node --check ui/app/app.js` 与 `git diff --check` 均通过。`scripts/robustness_check.py --code-only --strict` 退出 1，仍报六条 R8 MEDIUM；hygiene 未运行，不是整体门禁通过。产品代码和测试未改；未操作凭据或发起 live/付费实验。下一步待 daemon、镜像/审批与完整门禁满足后再排真实隔离验收。

## 2026-12-07 18:08 矛盾报告浏览器失败关闭复验

对只读报告页的实际 Chromium 静态链路执行 5 个场景：有效快照、`summary.total` 冲突、`summary.passed` 冲突、任务 `passed` 判定冲突，以及恢复有效快照。共 59 组断言通过；三种矛盾均在渲染前失败关闭，恢复后重新导入成功。浏览器网络仅访问同源页面、CSS、JS 与 `report.json`，没有工作台 `/api/...` 请求；静态服务和浏览器均已关闭。

专项 `tests/test_ui_report.py` **539 passed / 0 skipped（1.15s）**，指定 Ruff、两份 UI JS 语法和 diff-check 通过。`scripts/robustness_check.py --code-only --strict` 仍因六条既有 R8 MEDIUM 退出 1；hygiene 未运行，不能认定整体安全门禁通过。本轮未运行后端、Docker/live 或付费实验，也未操作凭据、安装软件、拉取镜像或提交发布。证据见 `.workbuddy/outputs/ui-summary-20261207-1808.json`，计划记录见 [执行计划](plan.md#2026-12-07-1808-矛盾报告浏览器失败关闭复验)。

## 2026-12-07 17:08 报告摘要一致性校验

旧只读报告页 `ui/app.js` 现校验 `summary.total` 与任务数、`summary.passed` 与实际通过任务数一致；字段校验完成后再比较，矛盾快照失败关闭。新增三项真实验证器的合成数据回归。当前专项 539 passed；指定 Ruff、两份 UI JS 语法与 diff-check 通过。code-only strict 仍有六条 R8 MEDIUM 并退出 1，hygiene 未运行。本轮未重跑浏览器、后端、Docker 或 live。详见 [计划与验收](plan.md#2026-12-07-1708-报告摘要一致性校验)。

## 2026-12-07 只读报告页浏览器验收

使用纯合成输入跑通报告导出器到只读报告页：摘要、任务明细/详情与四项门禁均按预期显示；缺少报告时失败关闭，未回退模拟数据。浏览器网络只访问本地静态资源和投影报告，无工作台 API 请求。键盘标签导航可用；当前自动 axe 检查 40 passes / 0 violations / 0 incomplete，不替代完整人工视觉与无障碍审阅。

专项 `tests/test_ui_report.py` **536 passed / 0 skipped（0.90s）**，指定 Ruff、两份 UI JS 语法及 diff-check 通过。code-only strict 仍因六条 R8 MEDIUM 退出 1，hygiene 未运行；不得视为整体安全门禁通过。无后端、Docker/live、凭据、安装或发布验收。细节见 [执行计划与证据](plan.md#2026-12-07-只读报告-ui-与导出器浏览器验收)。

## 2026-12-04 脱敏canary用途登记收尾

已逐项审阅并登记异常文本与返回stderr两处canary，累计六项用途绑定全部完成；原六条R8及strict阻断保留，不是豁免。新增6项绑定失效实例，并准确区分同文件/同函数内受影响与未受影响声明。异常分支固定BACKEND_ERROR，非白名单stderr固定BACKEND_FAILED；stdout仍是宿主hook数据，不宣称全面脱敏。

本轮离线集合 **817 passed / 0 skipped（1.35s）**，指定Ruff、旧UI JS及diff通过；57源码code-only普通0、strict1，完整hygiene未运行。运行时、UI与HTTP未改；浏览器视觉、可信来源和Docker/live门禁仍待满足，本轮无这些真实验收。登记切片收尾，下一步按新审阅条件或批准材料推进，不重复样本矩阵。见 [本轮证据](plan.md#2026-12-04-脱敏canary用途登记收尾)。下方为历史时点。

## 2026-12-03 MarkdownTools路径拒绝用途登记

已审阅并登记 `markdown-absolute-path-rejected`，精确绑定第247行、测试函数和整行hash；读写非法路径在父类dispatch前拒绝，fs_list单独检查。累计四项登记，六条R8保留，余两个脱敏canary待审阅。新增3项失效回归，并修正内容变异测试，使其保持顶层装饰器语法有效后再验证绑定过期。

首轮809通过/1失败，修正后 **810 passed / 0 skipped（1.16s）**；指定Ruff、旧UI JS及diff通过，code-only普通0、strict1，完整hygiene未运行。浏览器视觉、可信来源及Docker/live门禁保持，本轮没有这些真实验收。见 [本轮证据与下一步](plan.md#2026-12-03-markdowntools路径拒绝用途登记)。下方为历史时点。

## 2026-12-03 Workspace路径拒绝用途登记

已审阅并登记 `workspace-absolute-path-rejected`，绑定第58行的三个绝对路径负例、所属测试函数及整行hash。四种工具均拒绝输入，访问守卫在合成workspace初始化后启用；这不是系统级隔离证明。登记累计三项，六条R8保持，余三处待审阅；新增3项绑定失效回归，并确认同文件两个未登记canary不带用途注记。

本轮离线集合 **798 passed / 0 skipped（1.16s）**，指定Ruff、旧UI JS与diff通过；code-only普通退出0、strict退出1，完整hygiene未运行。运行时与UI未改，浏览器视觉、可信来源和Docker/live门禁未完成；本轮未探测daemon或操作凭据。见 [本轮证据与下一步](plan.md#2026-12-03-workspace路径拒绝用途登记)。下方为历史时点。

## 2026-12-03 Manifest拒绝样本用途登记

已逐项审阅并登记 `manifest-absolute-path-rejected`，绑定第124行、装饰器所属测试函数及整行hash；manifest加载仅访问指定合成清单，非法名字在字符串检查阶段拒绝。登记现有两项，原六条R8保留，余四处未登记。新增3项绑定失效回归，实际离线集合 **695 passed / 0 skipped（1.12s）**，指定Ruff、旧UI JS及diff通过；code-only普通退出0、strict退出1，完整hygiene未运行。

产品运行时与UI未变，浏览器视觉、可信来源和Docker/live门禁未完成，本轮未探测daemon或操作凭据。见 [本轮范围及下一步](plan.md#2026-12-03-manifest拒绝样本用途登记)。下方首项/空表说明保留历史时点。

## 2026-12-03 Git remote 首项用途登记

逐项核对构造器拒绝顺序和 `test_remote_allowlist` 断言后，仅登记 `git-remote-local-rejected`：绑定第78行、测试函数和整行SHA-256。原R8 MEDIUM保留，其余五处尚未登记。原空表测试替换为实际源码绑定检查，并新增内容/行号/函数变更失效回归。

本轮离线集合 **677 passed / 0 skipped（1.15s）**，Ruff E4/E7/E9/F/I、旧UI JS和diff通过；57源码仍六条R8，code-only普通退出0、strict退出1。完整hygiene、浏览器视觉、Docker/live未验收。见 [本轮记录](plan.md#2026-12-03-git-remote-首项用途登记)；以下空表说明为历史状态。

## 2026-12-03 R8声明CLI接入

`scan_code` 已接入用途审计，复用同次源码读取并在全集检查重复ID；无效声明以固定原因码产生独立 HIGH，普通/strict 均阻断。有效声明只给原R8附用途与ID，不降低严重度、不改变其他规则。新增受版本控制的 `R8_PURPOSE_REVIEWS` 空常量表；尚未批准或登记六处真实样本。

本轮新增17项回归先红后绿，两模块最终 **659 passed / 0 skipped（0.98s）**；Ruff E4/E7/E9/F/I、旧UI JS与diff通过。57源码六条R8完整保留，code-only普通退出0、strict退出1；完整hygiene未运行。基点4641ce3及既有dirty保留，检查期间93文件稳定，非排他保证。未运行浏览器/Docker/live或凭据操作。视觉、来源和真实执行门禁保持，见 [本轮记录](plan.md#2026-12-03-r8声明cli接入)。下方“CLI未实现”是历史时点。

## 2026-12-03 R8用途声明纯解析器

已实现 `audit_r8_purposes(sources, reviews)` 与独立 accepted/rejected 结果，仅处理传入源码字符串和合成审阅数据。精确 COMMENT、tests 根目录、物理行 R8、测试函数、ID 与整行 SHA-256 绑定均有回归；有效声明保留原告警。嵌套装饰器绑定被装饰函数，格式错误但可恢复 ID 的声明也参与重复检查。没有生产登记清单，CLI HIGH 接入尚未实现。

本轮两模块 **642 passed / 0 skipped（0.96s）**，较进入时新增59项；Ruff E4/E7/E9/F/I、旧 UI JS 与 diff 通过。57源码仍六条 R8，code-only strict 退出1，hygiene未运行。基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + 既有dirty；未运行浏览器、Docker/live或凭据操作。视觉、可信来源及真实执行门禁保持。详见 [本轮记录](plan.md#2026-12-03-r8用途声明纯解析器)。以下日期条目为历史时点。

## 2026-12-03 R8用途声明设计与当前边界

本轮完成 [规则专属用途声明与拒绝契约](robustness.md#2026-12-03-r8-用途声明与拒绝契约设计完成尚未实现)：精确 COMMENT、同一行 R8、唯一 ID、审阅清单及内容哈希绑定；合法声明仅作注记，不能降低严重度或豁免。设计尚未实现，当前六条 R8 和旧扫描行为保持。下一切片为纯解析器及合成拒绝矩阵，CLI 接入与六处登记另行推进。

本轮实际两模块 583 passed / 0 skipped（1.12s）；仓库 Ruff 指定规则、旧 UI JS 与 diff 通过，57 源码 code-only strict 因六条 R8 退出 1，hygiene 未运行。75 文件检查期间稳定，未观察到目标文件打开句柄，采样不代表排他锁。旧截图读取为空，视觉未完成；未运行浏览器、Docker/live、凭据或发布操作。运行时、UI/HTTP 与导出器未改，可信来源及真实执行门禁保持。见 [本轮证据](plan.md#2026-12-03-r8用途声明契约设计)。

## 2026-11-30 文档收尾与当前验收范围

补齐凌晨遗漏的文档同步与报告引用；已有 `suppression_lines` 修复只承认真实 COMMENT token 中同一行的 `noqa: robustness`，分词失败不给予豁免。此声明不证明路径用途安全。本轮重新运行扫描规则及旧只读 UI/导出测试：583 passed / 0 skipped（1.10s）；仓库 Ruff E4/E7/E9/F/I、旧 UI JS 语法和 diff 通过。75 份采样文件在验收期间指纹一致，未观察到目标文件打开句柄；采样不保证独占。

`python scripts/robustness_check.py --code-only --strict` 当前仍退出 1，57 份源码六项 R8 保留；完整 hygiene/strict 未运行。生产代码、正式测试、UI 和 HTTP 能力未改，本轮未运行浏览器、Docker/live 或凭据操作。可信来源仍 unbound，视觉/无障碍、批准镜像与执行审批、额度及轮换确认仍待满足。详见 [本轮记录](plan.md#2026-11-30-文档同步补齐与独立复验)，下方为历史结果。

## 2026-11-28 23:33 仅源码检查可直接复现

执行 `python scripts/robustness_check.py --code-only --strict` 可只检查Python源码规则；明确不运行hygiene，不等于完整仓库门禁。默认扫描与CI未改。新增13项回归，联合7模块1147 passed / 0 skipped（2.36s），仓库Ruff、旧UI JS及diff通过。当前57源码六项R8保留，实际普通模式退出0、严格模式退出1；完整hygiene/strict未运行。两张旧截图仍无可视返回，视觉未完成；本轮无浏览器、Docker/live或凭据操作。来源及真实执行门禁保留，见 [当前证据](plan.md#2026-11-28-2333-仅源码安全检查入口)。下方记录为历史结果。

## 2026-11-28 16:08 R8字面量漏报修复

扫描器新增AST解码检查，补转义/相邻拼接/bytes及f-string静态片段盲区，与原正则取并集；保留六处负例告警，不豁免tests。22项新回归先红13失败/9通过，修复后7模块1134 passed / 0 skipped（2.30s），仓库Ruff、旧UI JS及diff通过，受测指纹稳定。57源码仍6项R8 MEDIUM，完整strict/hygiene未运行；不做数据流或实际用途判定。运行时、前端与HTTP能力未改，浏览器/来源/真实执行门禁保留。下一步先设计精确用途声明或具备条件后复核旧UI视觉，不继续扩展同类字符串矩阵。见 [范围与证据](plan.md#2026-11-28-1608-r8字面量漏报修复)；下方记录为历史结果。

## 2026-11-28 路径负例访问守卫完成

补强15个manifest和9个MarkdownTools现有用例，分别限制读取合成manifest、断言拒绝发生在父类dispatch前；生产代码和扫描规则不变。指定5模块1018 passed / 0 skipped（2.15s），仓库Ruff、旧只读UI JS和diff通过，验收期间源码指纹稳定。56源码仍6项R8 MEDIUM，均已核对为拒绝样本或脱敏canary；保留告警，完整hygiene/strict未运行，不能称整体门禁通过。五主文档同步，已有dirty保留；本轮无浏览器/HTTP/Docker/live或凭据操作。下一步可做R8精确语法判定与回归，或具备条件后补旧UI视觉验收；来源及真实执行门禁保留。见 [本轮范围与证据](plan.md#2026-11-28-路径负例访问守卫)。下方日期条目为历史结果。

## 2026-11-28 14:33 人工等待显式截止完成

`HumanInbox.ask` 循环入口显式检查deadline，并保留获取锁后的截止复查与finally清理。新增4项回归覆盖重复虚假唤醒、锁获取跨截止及过期答复优先级；仍为协作式超时，不抢占回调或锁。本轮指定离线集合853 passed / 0 skipped（1.77s），仓库Ruff、旧UI JS和diff通过；56源码剩6 MEDIUM（均R8），strict代码阈值未满足，完整hygiene/strict未运行。五主文档同步，已有dirty保留；浏览器、HTTP、Docker/live与凭据操作均未运行。下一步核对R8负例的精确适用范围；来源、视觉及真实执行门禁保留。详见 [当前证据与范围](plan.md#2026-11-28-1433-人工等待显式截止)。下方日期记录为历史结果。

## 2026-11-28 09:11 导入 lint 收敛完成

21个文件的23项导入问题已修复，仓库范围Ruff E4/E7/E9/F/I全部通过；仅移除mas.web两个未使用study导入，其余变化为导入格式或顺序。经模块初始化审查及AST差异检查，指定离线集合994 passed / 0 skipped（4.17s），旧UI JS与diff通过，受测92项指纹稳定。56源码仍7 MEDIUM，完整hygiene/strict未运行，不能称整体安全门禁通过。本轮没有浏览器、HTTP、Docker/live或凭据操作，五主文档同步当前结果；下方日期条目为历史结果。下一步审查人工等待循环截止表达，见 [本轮证据](plan.md#2026-11-28-0911-导入-lint-存量收敛)。

## 2026-11-28 08:11 人工等待超时入口完成

`HumanInbox.ask` 在创建待答条目前验证内置数值类型、timeout及deadline有限性，非法值固定 `INVALID_HUMAN_TIMEOUT`，无通知或pump副作用。有限非正值仍立即超时；协作式等待不提供抢占保证。新增18项回归，修复前11失败/7通过，修复后指定离线集合755 passed / 0 skipped（1.37s）；旧UI JS和diff通过。56源码仍7 MEDIUM、仓库Ruff23项失败，完整strict/hygiene未运行。来源/视觉及Docker/live门禁不变，本轮无HTTP或浏览器运行。下一步独立收敛lint存量或审查等待循环显式截止表达，见 [当前证据](plan.md#2026-11-28-0811-人工等待超时入口校验)。下方条目保留历史时点。

## 2026-11-28 尾队列有限迭代完成

接收截止与队列数量N在同锁内确定，尾处理最多N次出队再检查一次终态；重入pump、空队列及最后一条结果的既有语义保留。内部异常补队列不能扩大尾处理预算，超限固定失败并保留未消费数量；仍不是抢占式硬超时。新增4项纯内存边界回归，本轮指定离线集合737 passed / 0 skipped（2.75s），旧UI JS与diff通过。56源码剩7 MEDIUM，仓库Ruff仍23项失败；完整strict/hygiene未运行。未启动HTTP、浏览器、Docker或live。下一步人工等待入口timeout有限值校验，详见 [当前实现和证据范围](plan.md#2026-11-28-尾队列显式迭代上界)。下方日期记录为历史结果。

## 2026-11-27 18:24 上下文压缩终止边界完成

上下文投影改为显式有限迭代，按文本长度bit_length之和计算压缩预算，现有文本上限最多143次序列化；文本清空后元数据仍超过6000字符则固定报错 `FOLLOWUP_CONTEXT_TOO_LARGE`。新增4项纯内存精确边界测试，当前联合回归737 passed / 0 skipped（1.15s），含旧只读UI/导出器536项。首次PATH缺少现成Node的失败记录保留，补路径后同集通过。56源码告警降至8 MEDIUM，Ruff存量23项仍失败；JS语法与diff通过，完整strict/hygiene未运行。未启动HTTP服务或执行Docker/live，历史浏览器和视觉未完成状态不变。下一切片优先尾队列显式迭代上界，详见 [本轮实现与证据](plan.md#2026-11-27-1824-上下文压缩有限迭代)。

## 2026-11-27 17:22 R7/R8审查完成

本轮定向离线测试197 passed / 0 skipped（0.16s），三处循环的协作式deadline、接收截止队列及压缩势函数均有代码/测试依据；六处路径告警为拒绝测试或脱敏canary，原样保留。扩大范围Ruff有23项问题（21 I001、2 F401），旧UI JS和diff通过；56源码仍9 MEDIUM，完整strict/hygiene未执行。生产/UI/正式测试/规则未改。下一轮优先显式限定上下文压缩迭代并覆盖元数据超限失败，不以审查结论替代安全门禁。证据与逐项边界见 [本轮审查](plan.md#2026-11-27-1722-r7r8适用性审查)。

## 2026-11-27 16:08 只读导出验收收敛

本轮完成有限契约验收清单并同步五主文档，生产/UI/正式测试未改。实测 **536 passed / 0 skipped（0.94s）**，限定Ruff、旧UI Node语法、diff通过；56源码仍9 MEDIUM，strict代码阈值未满足。导出器和旧UI三文件与11月26日23:08浏览器快照逐字节相同，34项浏览器流程仍标为历史证据。本轮读取既有截图仍无可视内容，视觉及完整无障碍未完成；来源仍unbound，真实Docker/live未复验。清单、限制及证据见 [当前验收入口](plan.md#2026-11-27-1608-只读导出验收收敛)。下一步转向3处R7循环终止性审查与6处R8规则适用性核对；条件不变时不重复浏览器矩阵或扩展同类故障组合。

## 2026-11-27 00:08 清理失败契约补验

新增20项回归，生产/UI未改；当前 **536 passed / 0 skipped（1.12s）**，限定Ruff、旧UI JS与diff通过。unlink不支持dir_fd或I/O失败时不回退路径删除，临时投影可能残留，但父目录fd仍关闭；目录close失败不重试，CLI固定脱敏失败，已经replace的输出保留。关闭报错不保证fd已释放。本轮为确定性故障注入，不代表真实系统故障或跨平台验收。56源码仍9 MEDIUM，strict未满足；未重复浏览器或运行Docker/live。下一步收敛只读导出验收清单，优先完成现有截图视觉复核，详见 [本轮记录](plan.md#2026-11-27-0008-清理失败契约补验)。

## 2026-11-26 23:08 当前导出器与只读 UI 联合复验

当前dirty源码独立快照完成 **516 passed / 0 skipped（0.78s）**，真实Chromium两视口完成 **34项流程检查**；限定Ruff/旧UI JS通过。另8项证据一致性核对通过，源码规则56文件仍9 MEDIUM，strict未满足。生产/UI/正式测试未改，修正README过时状态并同步五主文档。合成投影的未知值、筛选、键盘焦点、只读门禁、失败关闭与恢复均通过；两张截图已保存但未完成可视人工审阅，不称完整视觉/无障碍验收。临时服务GET日志不是全局网络隔离，来源仍unbound；Docker/live门禁不变。下一步补unlink能力缺失与close失败契约，详见 [本轮记录](plan.md#2026-11-26-2308-当前目录实现与只读-ui-联合复验)。

## 2026-11-26 22:28 创建前目录切换与输入别名补验

新增8项回归，生产/UI未改：父目录打开后或临时创建前改名，创建及替换仍定位原目录，替代目录同名文件保留；输入读取后输出变成输入硬链接，即使输入路径已被替换，也按实际读取的文件身份拒绝。**516 passed / 0 skipped（0.90s）**，限定Ruff/旧UI JS/diff通过；56源码仍9 MEDIUM，strict未满足。仅确定性交错的本机文件契约，不覆盖目录内部恶意写入者、真实并发、跨平台或持久性。浏览器联合复验优先下一轮，真实执行门禁不变。详见 [本轮记录](plan.md#2026-11-26-2228-创建前目录切换与输入别名回归)。

## 2026-11-26 19:08 输出包装失败资源释放补验

生产与UI未改，新增16项输出fdopen失败回归，覆盖OSError/ValueError/KeyboardInterrupt/SystemExit、输出存在/缺失及父目录改名。确认文件与目录fd关闭、仅清理原目录临时条目、保留替代目录同名文件及输入/旧输出；普通异常固定脱敏，中断原样传播。**508 passed / 0 skipped（0.84s）**，限定Ruff/旧UI JS/diff通过；56源码仍9 MEDIUM，strict未满足。确定性注入不代表真实信号或所有异步窗口；创建前目录切换、输入别名和浏览器联合复验仍待补，真实执行门禁不变。详见 [本轮记录](plan.md#2026-11-26-1908-输出包装失败资源释放回归)。

## 2026-11-26 18:08 碰撞与平台能力失败关闭补验

生产与UI未改，新增14项回归：16次真实临时名称碰撞后停止并保留碰撞文件；输出函数缺少3种必要flag时打开前拒绝；stat/open/replace不支持dir_fd时固定错误退出、无路径回退、输入与旧输出保留、目录fd关闭。**492 passed / 0 skipped（0.88s）**，限定Ruff/旧UI JS/diff通过；56源码仍9 MEDIUM，strict未满足。缺flag只测atomic_write调用边界；未覆盖unlink能力缺失、close失败或真实跨平台。下一步补创建前目录切换、输入别名及输出fdopen分支，再做浏览器联合复验；真实执行门禁不变。详见 [本轮记录](plan.md#2026-11-26-1808-碰撞上限与能力缺失失败关闭回归)。

## 2026-11-26 17:08 固定目录替换失败回归

进入时导出器已具备dir_fd创建/检查/替换/清理、输入fstat身份比较和16次碰撞上限；下方“待实现”属于历史状态，本轮未修改生产源码。修正旧替换故障注入不接受关键字参数导致的假通过风险，新增2实例验证父目录切换后替换失败只清理原目录、保留新目录同名文件、输入及旧输出，并关闭文件/目录描述符。**478 passed / 0 skipped（0.90s）**，限定Ruff/旧UI JS/diff通过；56源码仍9 MEDIUM，strict未满足。验收前后指纹稳定，不证明独占；目录内部写入者仍须可信，完整dir_fd分支、浏览器联合复验及真实执行门禁未完成。详见 [本轮记录](plan.md#2026-11-26-1708-固定目录替换失败回归)。

## 2026-11-25 19:24 输入包装中断回归

既有fdopen测试新增KeyboardInterrupt/SystemExit四实例，确认异常原样传播、描述符关闭及输入/输出保留；8个失败实例均禁止进入输出写入。生产源码与UI未改，本轮 **476 passed / 0 skipped（1.46s）**，限定Ruff/旧UI JS/diff通过；56源码仍9 MEDIUM，strict阈值未满足。92项验收及编辑前指纹一致，非独占证明；10:39收尾的外部UI修改意味着该旧记录不能外推到当前工作树。确定性注入不是真实信号或所有异步窗口证明，无浏览器/HTTP/Docker/live验收，dir_fd仍待实现，见 [本轮记录](plan.md#2026-11-25-1924-输入包装中断资源释放回归)。

## 2026-11-25 10:39 已有输入描述符修复独立验收

基点 `4641ce3` + 既有未提交修改。本轮审阅并验收已有 `read_report` 的 fdopen 失败关闭描述符修复，未新增产品或测试代码；4项故障注入覆盖 OSError/ValueError 与输出存在/不存在，确认描述符关闭、输入及旧输出保留、错误脱敏。整份投影回归 **472 passed / 0 skipped（1.59s）**，限定Ruff、旧UI JS语法及diff检查通过。54个Python文件代码规则扫描仍 **9 MEDIUM（R7×3/R8×6）**，未达到strict阈值；完整strict/hygiene未运行。90项文件验收前后及编辑前指纹一致，不构成排他锁。目录描述符方案仍未实现，本轮无浏览器、HTTP、Docker或live验收，见 [本轮记录](plan.md#2026-11-25-1039-已有输入描述符修复独立验收)。

## 2026-11-25 00:08 导出目录描述符设计

新基点 `33efc28`，进入时工作树干净。完成输出父目录固定、相对创建/替换/清理、输入别名保护、有限碰撞与失败所有权设计；生产实现及正式测试未改，目录竞态尚未修复。macOS私有合成目录 **7项原语探针通过**，现有投影 **468 passed / 0 skipped（1.53s）**，限定Ruff/JS/diff通过；53源码仍9 MEDIUM、strict未通过。dir_fd不能防止固定目录内的恶意名称替换，仍要求可信写入者；原目录重命名后成功写入的对象不等于原路径。下一步按设计实现并补失败/别名回归，无浏览器/HTTP/Docker/live验收，见 [设计契约](architecture.md#2026-11-25-0008-导出目录描述符设计尚未实现) 与 [本轮证据](plan.md#2026-11-25-0008-导出目录描述符设计)。

## 2026-11-24 23:08 导出目录信任契约

CLI及函数说明明确父目录/祖先须可信且稳定，I/O算法未改。新增5项契约测试，确认稳定符号链接祖先可被接受；确定性切换目录可遗留原临时投影，同名临时文件复用甚至可导致成功返回但输出错误内容。因此当前不支持不可信或并发变动目录，目录竞态尚未修复。本轮 **468 passed / 0 skipped（1.56s）**，限定Ruff/JS/diff通过；53源码仍9 MEDIUM、strict未通过。无浏览器/HTTP/Docker/live验收，下一步设计目录描述符与身份契约，见 [证据与边界](plan.md#2026-11-24-2308-导出目录信任契约)。

## 2026-11-24 22:08 导出成功后的临时路径释放

修复导出器成功replace后仍unlink原临时路径的问题：现在成功后立即解除清理责任，避免已成功写出却报错或删除原路径新建文件。新增4项确定性交错回归，修复前4失败，修复后 **463 passed / 0 skipped（1.70s）**；限定Ruff/JS/diff通过，53源码仍9 MEDIUM，strict未通过。输出目录及祖先须可信稳定；目录身份竞态、替换前清理竞态和断电持久性未解决。未运行浏览器/HTTP/Docker/live，见 [本轮证据与边界](plan.md#2026-11-24-2208-导出成功后的临时路径释放)。

## 2026-11-24 21:08 导出清理失败边界

新增6项回归覆盖部分写入/fsync/replace失败叠加临时文件删除失败、已有/缺失输出；原输出及输入保留，CLI固定脱敏错误、无重试、描述符关闭，但临时投影可能残留。生产未改，本轮 **459 passed / 0 skipped（1.60s）**，限定Ruff/JS/diff通过；53源码仍9 MEDIUM，strict未通过。合成故障非真实权限/持久性证明，未做浏览器/HTTP/Docker/live；成功替换后清理语义、目录信任、来源/完整视觉及Store恢复仍待审查，见 [证据与边界](plan.md#2026-11-24-2108-导出清理失败边界)。

## 2026-11-24 20:08 导出替换前故障契约

旧只读导出器新增4项测试，覆盖部分写入与临时文件fsync失败、输出存在/不存在；确认replace未调用、源报告不变、旧输出保留、临时文件清理和错误脱敏。产品实现未改，本轮安全投影/Node契约 **453 passed / 0 skipped（1.65s）**；限定Ruff/JS/diff通过。53源码仍9 MEDIUM，strict未通过；合成故障不是真实磁盘/断电持久性证明，本轮未跑浏览器/HTTP/Docker/live。可信来源、完整视觉、Store恢复及执行门禁仍待办，详见 [证据与边界](plan.md#2026-11-24-2008-导出替换前故障契约)。

## 2026-11-24 19:08 终态写入失败的进程内状态契约

worker终态只尝试一次写入；异常时返回固定 `STATE_PERSISTENCE_UNKNOWN`，保留消息计数并完成清理。状态视图显示failed及 `persistence_status=unknown`，另保留Store缓存 `stored_status`；拒绝故障job的新消息、回答与followup。未修复磁盘状态或调度恢复，不自动重试，stored_status不代表落盘事实。新增8实例并调整2项旧断言，最终 **37 passed**，既有inbox/pump **27 passed / 106 deselected**，均0 skipped；限定Ruff/diff通过，53源码仍9 MEDIUM，strict未通过。仅纯内存故障注入及直接状态投影，无HTTP/浏览器/Docker/live；旧记录为历史，详见 [本轮范围与证据](plan.md#2026-11-24-1908-终态写入失败的进程内状态契约)。

## 2026-11-24 18:08 已有消息计数独立复验收尾

工作树已有宿主计算的 `pending_message_count`（快照时尚未出队）及 `message_delivery_unknown_count`（调用前累加、正常返回减回、抛异常保留，支持worker内重入）。本轮保留已有实现和正式测试，独立复验 **29 passed / 0 skipped（0.10s）**、既有inbox/pump **27 passed / 106 deselected / 0 skipped（0.15s）**，限定Ruff/diff通过；53源码仍9 MEDIUM，strict未通过。会话伪造同名字段不能覆盖宿主计数，两个计数字段不含消息正文，但正常返回/unknown为零均非送达证明。计数为进程内结果，停止路径不生成新结果；连续存储失败可能留下running记录，重启恢复和真实持久化故障未验收。未运行HTTP/浏览器/Docker/live，旧UI历史联合验收不计为本轮结果；下方未完成描述保留为当时状态。证据及下一步见 [本轮记录](plan.md#2026-11-24-1808-已有消息计数独立复验收尾)。

## 2026-11-24 16:08 尾循环出队前预算兜底

接收截止后的尾循环现在在每次出队前检查原共享deadline及邮箱关闭，保留既有停止检查；未出队余项保留、不自动重放，失败仍返回固定JOB_FAILED。新增8实例，修复前4 failed/14 passed，修复后 **18 passed / 0 skipped**；既有inbox/pump **27 passed / 106 deselected / 0 skipped**，限定Ruff/diff通过。53源码仍9 MEDIUM，非strict通过。仅纯内存契约，不承诺阻塞回调硬超时；空队列不新增预算检查，余项白名单计数待下一切片。未做HTTP/浏览器/Docker/live，历史记录保持原时点，见 [本轮证据](plan.md#2026-11-24-1608-尾循环出队前预算兜底)。

## 2026-11-24 15:08 消息接收截止子切片

`_Job.receiving_messages` 与 `message()` 共用应用锁：主协作返回后关闭新接收，异常/退出同样关闭；仍为 ACTIVE 的记录收到固定 `MESSAGE_RECEIPT_CLOSED`，已终态记录沿用既有拒绝。截止前消息继续按既有 FIFO 处理，失败余项保留不重放；人工回答通道不随接收截止提前关闭。新增纯内存测试 **10 passed / 0 skipped（0.08s）**，既有 inbox/pump **27 passed / 106 deselected / 0 skipped（0.15s）**；限定 Ruff/diff 通过，53 源码仍 9 MEDIUM，非完整 strict 验收。只完成接收截止，尾循环逐项预算兜底、余项计数仍待办；早期未实现描述保留为历史。未做 HTTP/浏览器/Docker/live 验收，详见 [本轮证据](plan.md#2026-11-24-1508-消息接收截止子切片)。

## 2026-11-24 14:08 导出器与只读 UI 联合复验

独立白名单快照中安全投影/Node 契约 **449 passed / 0 skipped，1.61s**；真实 Chromium 在 1440×1000、390×844 完成 **34 项高层检查**（29 浏览器、4 导出、1 GET 日志检查）。三种重复 CLI 选项均脱敏拒绝，已有报告哈希不变；合成报告展示、筛选、键盘详情/返回及异常输入拒绝和恢复通过。限定 Ruff/JS 通过，专用浏览器/静态服务关闭，7 输入文件与5文档首尾哈希一致。没有产品代码变更；非完整视觉/无障碍、可信来源、模型或 Docker 验收，功能工作台未调用，strict 本轮未重跑。见 [证据与局限](plan.md#2026-11-24-1408-导出器与只读-ui-联合复验)。

## 2026-11-24 13:08 导出器重复参数拒绝

`export_ui_report.py` 现在拒绝重复的 `--report`、`--out`、`--commit`（包括同值重复），在报告/输出文件检查前返回统一脱敏错误。新增 12 项回归，修复前 12 failed，修复后整份安全投影及 Node 契约 **449 passed / 0 skipped**；限定 Ruff、JS 语法与 diff-check 通过。52 Python 源码仍有 9 MEDIUM，strict 代码阈值未通过；未跑完整 strict、浏览器、Docker/live 或工作台 HTTP。来源标签仍未绑定源码，UI/执行门禁不变。详见 [本轮证据](plan.md#2026-11-24-1308-导出器重复参数拒绝)。

## 2026-11-24 09:11 消息接收与终态契约

新增 **12 项纯内存契约测试通过、0 跳过**：接收只保证深拷贝入队，64 是瞬时容量，重复提交不去重；失败/关闭可能保留未投递余项，completed 不等于 passed 或全部消息投递成功。最新结果仅保留 SAFE_RESULT 白名单。queued 用例人为预置了内存 job，关闭用例使用内存 Store，不证明普通排队接收、持久化失败或重启恢复。限定 Ruff/diff 通过，52 源码仍 9 MEDIUM，strict 代码阈值未通过，未运行完整 strict。生产实现未改，旧 UI/browser/Docker/live 未重验；接收截止及截止前余项预算设计已记录但尚未实现，见 [本轮契约与证据](plan.md#2026-11-24-0911-消息接收与终态契约收尾)。

## 2026-11-24 08:11 完成后排空审查与 UI 复验

本轮未改生产实现，新增 8 项纯内存排空特征测试全部通过：队列容量不限制累计处理数，失败/异常可能留下已接收未投递消息，停止不能取消已出队回调。默认 session 仍检查共享 deadline，Web 不接受 human-only；合成替身不足以证明默认循环无限或旧结果快照缺陷。旧只读 UI 因检查 PATH 缺 Node 首轮失败，补入已有 Node 后 **437 passed / 0 skipped**；既有 inbox/pump **27 passed**，限定 lint/diff 通过，源码仍 9 MEDIUM。未新增浏览器、Docker/live 或完整 strict 验收。先定义接收截止与剩余消息语义，再考虑尾循环改动，见 [本轮证据与下一步](plan.md#2026-11-24-0811-完成后排空边界与只读-ui-复验)。

## 2026-11-24 06:08 消息 pump 有限批次

`_work.pump` 委托 `_pump_messages`，每次最多处理 16 条 FIFO 消息，逐项出队前检查停机、邮箱关闭及共享时间预算；未处理消息保留，回调在邮箱/应用锁外。新增 16 项纯内存测试，与既有 11 项共 **27 passed / 106 deselected / 0 skipped**；限定 Ruff/diff 通过，52 个 Python 源文件扫描仍 9 MEDIUM，非完整 strict/hygiene 验收。持续入队不再单独阻止本批返回，但已到达答案最多仍等本批结束，单次阻塞不能抢占；完成后的独立排空循环未改。未启动工作台或调用 HTTP/模型/后端，详见 [plan 06:08](plan.md#2026-11-24-0608-消息-pump-有限批次)。

## 2026-11-24 05:08 HumanInbox 状态检查修复（当时状态）

`ask()` 在每次 pump 前检查关闭、超时和已有答案，唤醒后也先检查；保留锁外回调及回调后的检查与清理。新增 11 项纯内存回归，修复前 6 failed / 5 passed，修复后 11 passed / 106 deselected / 0 skipped；限定 Ruff/diff 通过。52 个 Python 源文件 scan_code 仍有 9 MEDIUM，strict 代码阈值未通过，未运行完整 CLI/hygiene。此次只修复已可观察终态下的多余回调，检查与调用间竞态、阻塞回调和消息批量上限未解决；未启动工作台、调用 HTTP 或执行 Docker/live。详见 [plan 05:08](plan.md#2026-11-24-0508-humaninbox-回调前终态检查)。

## 2026-11-24 03:08 消息等待边界审查（修复前历史）

基点 `91686ad` + dirty。独立纯内存测试 5 passed / 0 skipped：HumanInbox 在过期或已有答案时仍先调用 pump，阻塞 pump 不被超时/close 抢占；异常清理正常。默认 session 每条消息前后检查共享预算，但 64 条队列容量不是单批处理上限，锁/fsync 也不受硬中断保证。此为现状特征证据，未修复生产实现、未开启工作台或真实执行。扩展 Ruff 有 bus.py 的 9 项遗留问题；历史 strict 未复测。具体边界及下一修复见 [plan 03:08](plan.md#2026-11-24-0308-humaninbox-与消息循环边界审查)。

## 使用者入口与产品方向（2026-11-24）

首次启动、现场演示和排错请从 [操作手册](OPERATOR_GUIDE.md) 开始；课程要求覆盖、非官方估分和下一阶段完成门槛见 [课程交付审计](COURSE_READINESS.md)。本手册继续保存工程决策与历史证据，避免把首次使用流程埋在开发日志中。

当前方向是可验证、可追溯、受控执行的多 Agent 协作平台。主 Demo 从用户目标出发，经 coordinator → coder → reviewer → coordinator 完成源码交接与静态审阅；界面预填模板是更短的双角色消息演示。文档 smoke、真实代码执行、远端发布和性能收益分别留证。

前端本次增加常驻入门入口、使用指南、按真实服务模式切换的演示模板、任务/automation 独立草稿和新任务同步提示。模板仅预填，用户提交后才创建任务。界面保持原生 HTML/CSS/JavaScript，无额外前端框架。当前完成度和限制以课程审计为准，后续优先补真实链路和效果证据。

## 2026-11-23 协作 MVP 当前实现与证据

操作入口见 [MVP.md](MVP.md)，运行时契约见 [architecture.md §19](architecture.md#19-协作-mvpplatform-运行时2026-11-23)。
新 `mas.chat` / `mas.web` → `CollaborationSession` 与旧 `bench.runner` → `mas/orchestrator.py`
分别记录；下文旧阶段中的“memory 未实现”、默认关闭的 multi-agent 和 SQLite 规划不描述新 platform。

新 MVP 为同步、有界的四角色 coordinator / researcher / coder / reviewer。宿主限制各自工具权限，
每个角色有独立 transcript、workspace 和 JSON 记忆，通过递归 `delegate` 与 `finish.files`
显式交接，所有角色共享 `Budget`。会话默认关闭自动调度，显式 `auto_dispatch=True` 或
`run_group(goal, recipients)` 可开启 FIFO 有界消息调度；`queued` 仅证明入队。
CLI 群消息仍不自动调度，网页使用 `run_group`。同一会话须在创建线程串行调用；Web 的多个 job
可并发，不代表角色在同一 session 中并行。HITL 仅同进程同实例恢复，不支持重启恢复。

- **功能工作台**：`ui/app` 已接入 `mas.web`，支持任务、角色消息、人工问答/逐次审批、候选产物
  和 automation。旧 `ui/` 根目录是只读实验控制台，其历史“无执行 API”和浏览器证据不覆盖新页面。
- **独立验收**：平台提供 `subtask_verifier(agent, goal, workspace, candidate)`，在每个完成 frame
  （含顶层）调用，并保留独立最终 `verifier()`。网页 `POST /api/jobs` 已支持可选 `checks`，
  每项包含 `agent/path/contains`；宿主按角色检查完成 frame 明确提交的 `finish.artifact/files`，
  最终取指定角色最后已完成 frame 的提交清单，安全读取后做大小写敏感 UTF-8 字面子串检查。
  未提交文件或其他角色同名文件不算交付。省略或空 checks 仍为候选完成、
  `passed=false / verification=unverified`；配置后属于 `verification_scope=smoke`，
  即使通过也不写任务成功记忆。先前网页尚未接入两类 verifier 的说明仅描述接入前状态。
- **私有记忆**：同 root/agent 的初始化、读取及完整读改写由稳定独立锁文件跨线程/进程串行化；
  JSON 原子替换并 fsync，依赖受信目录树。独立通过的 frame 可按 task 范围规则记成功经验，
  smoke 和未验收候选不能记成功；锁和检索实现不证明性能提升。
- **automation**：真实间隔调度，可启停及手动运行一次；暂停不取消已排队任务。每 tick 最多触发
  一次，忙碌/队列满跳过、不补跑遗漏周期；重启恢复配置与历史，将活跃 job 标为 `interrupted`，
  重算下一次时间，不恢复会话/审批或重放旧任务。创建支持可选 `checks`，默认 `[]`；旧 version-1
  automation/job 缺失时补 `[]`。创建及手动/tick 触发均深拷贝 checks，避免配置与各 job 共享引用。
  `POST /api/automations/{id}` 启停仍只接受 `enabled`，不提供 checks 编辑；前端创建可配置 checks。
- **后续任务**：前端依据 `can_followup` 显示“创建后续任务”，调用 `POST /api/jobs/{id}/followup`，
  成功后选择新 job 并保留源记录。服务未停止、源状态为 `completed/failed`、同进程源上下文可用且
  源 ID 已退出 `running` 时才允许；payload 仅含 `text`（最多 4096 字符）与 `recipients`。
  历史仅取所选角色最后已完成 frame 明确提交的安全文本摘录，序列化 JSON 最多 6000 字符，
  源目标最多 1000、每文件最多 2000、最多 12 个文件，均作为不可信参考。
  这是使用新预算、新工作区的独立任务，不恢复原 session，不继承旧 checks 或审批。
  进程内源上下文重启丢失，持久化历史不能恢复该能力；详见 [MVP §9](MVP.md#9-本地功能工作台与-automation)。
- **开发评测**：`bench.platform_eval` 的 `single/multi/memory` 每任务共享相同预算上限，训练成本
  单列。fake 根据 checks 直接构造答案，标为 `synthetic`；大小写敏感 `contains` 仅检查最终 `.md`
  子串。每个 memory eval 独立复制训练记忆，不污染训练库或累计其他 eval 经验。该 harness 已实现，
  不表示官方评测、同预算收益或记忆消融结论已完成，操作说明见 [MVP §10](MVP.md#10-三模式同预算-development-harness)。

从项目根使用已安装项目依赖的 Python 3.11+ 环境运行
`python -m mas.web --root runs/web-local --port 8873`；本机 managed Python 为
`/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`。当前真实实例记录为
`runs/web-live-20261123-b`、端口 `8873`，本轮未重新验证；完整启动说明见 [MVP §9](MVP.md#9-本地功能工作台与-automation)。

已有真实网页消息调度与独立检查实测：**2/2，5 calls、14418 tokens、17.002 秒**。
本次按用户提供的已有记录补记，未重新运行；为非官方 smoke，不证明语义质量或多 Agent 增益。

以下 smoke 与 Python 后端记录适用于较早 CLI/宿主验收，不作为新网页或评测 harness 的本轮证据。

已有 HKGAI 复验摘要位于会话根 `outputs/mvp-live-retest-summary.json`：**19 calls、85789 tokens、
162.59 秒、3 个专家 candidate，文本 smoke 通过**。首轮 **`TURN_LIMIT` 失败**保留。
复验的 `verification_scope=smoke`，不是课程官方评测、任务级正确率或多 Agent 效果对照；
该次 Python/Git 均为 `unavailable`，没有执行 Python/Git。本文只引用已有摘要，不重新发起调用。

JSON 记忆已经实现，但没有性能提升证据；未独立验收的候选（包括专家 candidate）和 smoke 不写为任务成功。
Python 后端已有独立宿主获批验收：同目录导入、两断言通过、退出码 0，详见 [MVP §6](MVP.md#6-python宿主预拉-digest-镜像逐次人审)。
2026-11-23 13:08 轮次仅核对既有 `outputs/mvp-python-verification.json` 安全摘要并同步文档，
未重新执行；这不是模型自主审批或完整协作执行链证明，也不修改上文文本 smoke 的 unavailable 历史。
Git backend 已存在但未真实 push；既有单次审批不构成后续容器或 live 执行授权。
automation 已实现，S-tier 未配置。旧路线同预算对照、记忆消融和正式评测仍待完成，不因 MVP 文本 smoke 解锁。
此前六份文档同步轮次未新增测试数量或 live 指标；历史测试数字仅属于各自记录轮次。
此前 checks 补记轮次仅修订指定五份文档并记录上述已有网页实测，未重新运行 live 或修改代码，不 commit/push。
本轮依据 automation、Web 与前端实现同步六份指定文档；未新增 live 结果，以上数字仍为历史证据。

### 2026-11-24 01:08 自动化增量：上下文压缩终止性

新增 9 项纯内存投影测试，**9 passed, 97 deselected in 0.17s / 0 skipped**，限定 Ruff/diff 通过。在现有角色/提交/路径校验前提下，证明历史上下文压缩最多减半 142 次、序列化 143 次，空文本元数据低于 6000 字符；不包含文件 I/O 耗时或其他两个循环。未构造工作台、创建 job 或调用 HTTP/审批，生产与规则未改；50 源文件扫描仍 8 MEDIUM，strict 未通过，完整 CLI/全套/浏览器/Docker/live 未执行。详见 [本轮证明与证据](plan.md#2026-11-24-0108-web-历史上下文压缩上界)。

### 2026-11-24 00:08 自动化增量：路径负例拒绝边界

两份测试补强绝对路径/Git remote 拒绝前的零文件打开、零后端调用断言，并覆盖 `/Users`、`/home` 下合成 `.py` 路径；定向 **210 passed in 0.34s / 0 skipped**，限定 Ruff/diff-check 通过。生产代码和 R8 规则未改，50 源文件扫描仍有 8 MEDIUM（R8×5/R7×3）；strict 代码阈值未通过，完整 hygiene/strict CLI 未运行。不能以排除整个测试目录消除告警；这是离线契约证据，不覆盖真实执行，见 [plan 本轮记录](plan.md#2026-11-24-0008-r8-负例拒绝边界补强)。

### 23:08 自动化增量：移除离线测试的宿主脚本执行

`tests/test_platform_tools.py` 将固定 bootstrap 的宿主执行改为快照字节、精确 argv 和完整 AST 契约断言；普通文件名与含空格文件名均覆盖，脚本内容不执行。定向 **187 passed in 0.25s / 0 skipped**；仓库限定 Ruff、diff-check 通过。50 个 Python 源文件扫描剩 **8 MEDIUM（R8×5、R7×3）**，R3 HIGH 已消除，普通/strict 代码阈值阻断 0/8；未运行完整 hygiene/strict CLI。实际同目录 import、`__main__`、argv 和 `-B` 行为仍需单独获批容器验收，不以合成成功结果替代。产品与安全规则不变，见 [plan 23:08](plan.md#2026-11-23-2308-bootstrap-离线契约收紧)。

### 22:08 自动化增量：strict 测试契约静态审查

产品/测试/规则不变；当前 50 个 Python 源文件 `scan_code` 得到 **9 项（1 HIGH / 8 MEDIUM）**，普通模式代码阈值阻断 1 项、strict 阈值阻断 9 项。未运行完整 hygiene/strict CLI，也未执行宿主 bootstrap。R3 固定测试 exec、五项路径/脱敏负例 R8 和三项带退出逻辑的 Web 循环 R7 已逐项定位；不把规则命中直接等同生产漏洞，不豁免或规避检查。限定 Ruff、旧 UI JS 语法、diff-check 通过；无 pytest/浏览器/Docker/live 新结果。见 [plan 22:08 审查与下一步](plan.md#2026-11-23-2208-strict-测试契约静态审查)。

### 21:08 自动化增量：旧只读 UI 联合验收

产品/测试不变；独立快照安全投影 **437 passed / 0 skipped**，真实 Chromium 两视口完成筛选、键盘详情与返回、异常报告拒绝及恢复。脚本 31 项断言通过（29 项浏览器、1 项导出、1 项仅 GET 日志检查）；最后一项不证明全局网络隔离。定向 Ruff/JS 通过，源码及文档测试期间稳定，浏览器/临时服务关闭。基点 `3633878` + dirty；完整视觉/无障碍、来源绑定、全套/strict 及 Docker/live 不在本轮验收范围，见 [plan 21:08 记录](plan.md#2026-11-23-2108-只读-ui-浏览器联合验收)。

### 20:08 自动化增量：旧只读 UI 定向复验

仅修复投影测试导入分组 I001，UI/导出器行为不变；独立快照 **437 passed / 0 skipped**，定向 Ruff 与 Node 语法通过，7 个输入哈希稳定。基点 `3633878` + dirty，未提交。详细实测及证据见 [plan 20:08 记录](plan.md#2026-11-23-2008-只读-ui-测试-lint-收尾)。该结果仅覆盖合成安全投影契约；浏览器联合验收、全套/strict、Docker/live 未在本轮执行，既有运行授权不继承。

## 2026-11-23 旧 orchestrator 分解修复与真实协同复验（历史）

用户授权修复并真实复验。旧分解请求单次重放复现 `unsupported_predicate`：schema 的 kind 原无枚举，运行时仅支持三种固定谓词；历史失败报告未保留模型回复，不能断言历史返回的具体内容。

- 修复 `mas/orchestrator.py` 的 schema/prompt 契约，保持谓词校验严格；添加白名单诊断码，不回显模型未知谓词。竞标前强制存在精确匹配顶层 artifact 的子任务，阻止旧产物误验收。
- 第一次修复后 live：**1/1 passed，9 calls，7273 tokens，23.020 s**。最终代码复验：**1/1 passed，9 calls，7210 tokens，18.418 s**；分解 1、竞标 4、worker 4。两次预算分别为 12 calls / 24000 tokens / 210 s 总运行上限，未循环重试。
- 最终链路：分解 → notes.md 竞标并分给 worker_a → 读取/写入/子任务验收 → report.md 竞标并分给 worker_b → 读取/写入/子任务验收 → 白名单发布 → 顶层三项验收。实际最终文件为 `items: 2`。
- 原始报告：`runs/collaboration-final-20261123/live.json`（含转录，保持本地）；可分享证据为会话 outputs 下 `collaboration-verified-summary.json`，含白名单轨迹及源码 SHA256，不含转录、密钥或环境。
- 当前全套 **1395 passed / 4 skipped，30.80 s**；跳过的是 opt-in Docker，不能计为本轮 Docker 通过。修改文件 Ruff、仓库 strict robustness 通过；独立代码审查无剩余 blocker。
- 这证明真实服务上的串行 Contract-Net 文件任务控制链，不证明并行加速、异构专家、Agent shell、语义完整性或多 Agent 胜过单 Agent。尚未提交、推送、合并；下一步是同预算多 Agent 对照，再做记忆消融。

## 2026-11-23 较早状态（历史保留，已被上节覆盖）

本节按用户提供的已完成实测与主代理复验事实同步；本次仅维护三份文档，不重新运行验收。
下文旧 Status、§0.1、§3、§7、§9 及 D47 等历史记录全部保留；其中 Docker 未执行/BLOCKED、
未做协同 live、优先继续 UI 边界检查等说法不再作为当前指引。详细证据边界见 `plan.md`
同日当前状态与 `decisions.md` D48；未被本节覆盖的门禁仍有效。

- **真实 Docker 已复验，但仅限 host-only 固定脚本边界。** 官方 Alpine 3.22 固定 digest 为
  `sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f`。
  初测 **3 passed / 1 failed**：旧 probe 将处于 DOWN 的 fallback tunnels 误报。
  已改为精确名称与类型白名单、DOWN 且无地址、全路由表拒绝外部路由，并有 **60 项纯解析回归**。
  主代理复验 **1393 passed，45.97 s**，其中包含 **4 项真实 Docker 测试**；Ruff、strict 检查通过。
  这些不等于 Agent 已接入 shell、已证明逃逸安全或 PR2 已合并。
- **协同 live 已调用一次，但顺序未验收通过。** HKGAI endpoint/model 匹配现有受保护配置；
  新任务 `bench/tasks/collaboration_demo/01_count.md` 单次结果为 **calls=1、tokens=920、
  time=4.131 s、crashed=false、decomposeerror、bid=0、worker=0**。
  `crashed=false` 不等于任务或协同成功；不能自动再跑。原报告
  `runs/collaboration-20261123/live.json` 保持私有，不暴露转录。
- **真实历史 UI 与独立模拟分开。** `outputs/console/preview.html` 展示真实历史 **19/45**，
  不是本次协同成绩；用户已确认 EvoMath 就是 EVO-MAS。
  `outputs/collaboration-mock.html` 是独立的 **Planner → Solver → Reviewer → Finalizer** 模拟，
  含一次回退，交互参考 AutoGen Studio 与 CrewAI sequential，不代表当前 orchestrator 实现或框架迁移。
  浏览器实测 UI 筛选/详情、mock 三情景通过；**视觉审阅未完成**。
- **当前下一步：** 优先补分解失败的脱敏可观测性，修复后先做离线回归，再经确认进行一次受控 live；
  不自动重试，不继续循环堆 UI 边界测试。未提交、push 或 merge。
- **本次维护范围：** 仅更新 `docs/HANDBOOK.md`、`docs/plan.md`、`docs/decisions.md`；
  不读 `.env` 或原始日志、不写密钥、不改其他文件，不把提供的实测数字称为本次新跑的结果。

### 历史状态快照（2026-11-21，原文保留）

> **Status:** living document · v0.2 · 更新于 2026-11-21 · P2 文本基线已有历史证据；PR2 Docker BLOCKED（历史 daemon 可用，完整执行门禁待确认）；只读 UI 保留D40/D41限制；D42生产来源绑定仍为设计；D47文本间距专项浏览器89项通过（产品源码不变），最新实测见 plan D47；可信绑定与完整视觉/无障碍未收尾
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
| run the current four-role collaboration MVP | [MVP.md](MVP.md)；架构 §19；本页顶部当前状态 |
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

### 0.1 旧路线实现 vs 目标（2026-11-19 历史快照）

本节及下文 §3、§7 的未实现/阶段 gate 描述保留旧路线背景；新 platform 已实现的 JSON 记忆、
角色工具和同进程 HITL 以顶部 MVP 状态及 [MVP.md](MVP.md) 为准。旧 Docker 阻塞状态的后续变化
见上方 2026-11-23 host-only 记录；它不代替当前 MVP Python 宿主获批验收。

**最新授权优先**：推进下一步，同时开展 UI 前端设计，主要设计手册同步开发。
旧“不做前端 / CLI only”限制不再有效；不更换现有 Python / 原生 tool-call 框架。
下文原始 proposal、路线图和历史决策保留其背景；如与本节及架构最新修订冲突，按最新修订执行。
`SETTLED` 表示设计已决定，不代表功能已实现或验收已通过。

| 能力 | 当前实现/证据 | 目标与未通过的门禁 |
|---|---|---|
| P1 / P2 文本执行 | harness、FakeLLM、原生工具循环、受限 fs 与独立文本谓词已实现 | 路径/cwd/预算不是 OS 隔离；完整 P2 尚未通过 |
| 单 agent baseline | 历史 `edf2508`：19/45，231 calls，485,621 tokens，636.43 s；15 个公开开发任务 × 3 | 后续反馈对比须同预算；不是当前 HEAD 验收、独立 holdout 或增益 |
| 隔离与审批 / PR2 | 宿主侧一次性审批、受限 Docker 及四项 opt-in 测试已有代码；2026-11-20 探测 daemon 可用，真实验收仍 **BLOCKED** | 获批准的本地 digest 镜像及完整执行门禁未确认；未执行容器，不接 Agent shell |
| multi-agent | 路由与有界 Contract-Net，opt-in、默认关闭、串行 | 同预算 live gate：TCR 不降且时间降低；尚未通过，不预设加速 |
| memory / evolution | 未实现，仍被前置 gate 阻挡 | 前序门禁后再做消融与防泄漏验证 |
| 评测划分 | schema v2 族内分层，task-ID-disjoint；family 不互斥，template 未验证 | 公开开发池重新划分不是独立 holdout；需另建未参与开发的任务与冻结流程 |
| 只读 UI | 四视图、schema 2 → UI schema 1 白名单导出、token 来源及指定数值未知语义已实现；D35/D36/D37 分别修复动效、指定文本配色与详情焦点；D38反向路径304项为历史；D39横滚两端58项为历史；D40拒绝导入门禁passed并固定未核验绑定警告；D41要求四项门禁各一次、允许重排，真实浏览器40项通过，实际范围见 plan D41 | D31 已补 repetition/crashed 未知语义；D32 补预算配置，D33 补评测协议八字段声明快照；可信绑定及完整视觉/无障碍审计待补；不宣称全量契约通过 |
| 文档与 CI | 本手册和五份主要文档同步；历史测试数保留日期/commit | 每次核对具体 HEAD；历史 CI 或新增测试不能当作当前通过证据 |

基线历史来源：`runs/review-20261119/baseline-live-main-configured.json`（本地私有证据，
不直接发布）。本轮未重新运行baseline、Docker或远程CI；最新实际结果见plan D47。
D47（11-21 13:08轮次）不改产品源码/测试；合成Chromium同时覆盖行高1.5/段后2em/字距.12em/
词距.16em，320/701/1440四视图及详情15组合，审阅修订后89项通过。指定HTML文本裁剪、按钮/标签
框内几何、搜索/筛选/Enter详情往返通过；原生控件字形、SVG、遮挡/clip-path和视觉审阅未覆盖。
首轮83项证据保留，探针改进不称产品修复。UI437/排除Docker离线1329 passed，CI指定Ruff/JS/
strict/diff通过，七项指纹与D46一致，浏览器/服务关闭。不代表完整WCAG/缩放或可信来源。
下一步优先原生控件/图表独立可读性审阅；缺少可靠验证条件时停止，不重复间距矩阵或未审阅截图。
以下D46及更早记录为历史。
D46（11-21 12:08轮次）不改产品源码/测试；真实Chromium以纯合成报告检查320/390/1440四视图，
46项断言通过，12组合无整页横向溢出。指定文本计算样式161样本最低对比度4.8237:1；另测详情
Enter激活/焦点几何、3项路径拒绝与源码稳定。UI437/排除Docker离线1329 passed，CI指定Ruff、
JS/strict/diff通过。浏览器与服务关闭，七项源码/测试指纹与D45一致。截图读取未返回可视内容，
视觉审阅未完成；不代表完整WCAG/缩放/屏幕阅读器/跨引擎/真机或可信绑定。
以下D45及更早记录为历史。
D45（11-21 11:08轮次）仅补test_local_consistency.py中13个真实FD指定退出路径回归，首次通过，
不修改CLI/UI/exporter/执行器。所有权计数与真实EBADF确认释放，覆盖中断传播与普通诊断脱敏；
没有发现需修复的生产泄漏，不声称覆盖所有close/EINTR平台语义。完整实测见plan D45；
本轮不启动浏览器，不将D44的40项计入本轮验收。永久unbound及运行门禁不变。
以下D44及更早结果为历史。
D44（11-21 10:11）收紧合成一致性CLI：root/run/commit参数各一次，同值/异值重复均在打开
目录之前拒绝，空格/等号语法均覆盖；固定invalid JSON，不回显参数或路径。新增12回归先红后绿，
含真实子进程；一致性81/UI437/排除Docker离线1316 passed，真实Chromium既有UI矩阵40项通过，
浏览器/服务关闭、七项源码指纹稳定；CI指定Ruff/JS/strict/diff通过。UI/exporter/schema/执行器
不变，永久unbound、非可信绑定；3633878 + dirty未提交。详见plan D44，完整视觉/无障碍仍待补。
以下D43及更早结果为历史。
D43（11-21 09:11）保留08:20–08:22已有verify_local_bundle.py及test_local_consistency.py，
独立审阅/实测并同步六文档；不把既有源码归为本轮新实现。CLI仅检查固定合成目录中三个payload
与sidecar字节摘要、外部run/commit声明一致性，始终trusted_origin=false/source_binding=unbound。
不解析payload语义、不验证源码/实际执行、不是原子快照或完整防重放，不集成UI、不解锁gate。
生产sidecar、受信启动器及签名渠道仍未实现；本轮一致性69、UI专项437、排除Docker离线1304
passed，真实Chromium既有矩阵40项通过，浏览器/服务关闭；CI指定Ruff/JS/strict/diff通过。
七项源码指纹稳定，3633878 + dirty未提交；完整明细及局限见plan D43。
以下D42及更早结果为历史。
D42（11-21 07:08）仅新增来源绑定分层设计，详见architecture §18.3.1：本地字节一致性不是
可信来源，受信启动器必须实际执行固定快照，不能给任意报告补签。sidecar默认私有；签名渠道
未选定，新验证器未实现，dirty工作树仍unbound。六份文档同步，产品源码及运行门禁不变。
D41（11-21 06:08）要求baseline/docker/multi-agent/memory四项门禁各一次，拒绝空、遗漏、
重复、未知及额外项；允许完整清单重排，不补造缺失项。新增8实例先红后绿；专项437、
排除真实Docker离线1235 passed，真实Chromium两视口合成报告40项通过，浏览器/服务关闭。
基点3633878 + dirty；仅改app.js和投影测试，不改exporter/schema/HTML/CSS/执行器。
清单完整性不证明title/detail真实、签名或报告—commit可信绑定；截图视觉审阅仍未完成。
以下D40及更早结果为历史。
D40（11-21 05:08）拒绝浏览器直接输入的门禁passed，保留任务passed语义；Commit标为操作者
声明，未核验绑定警告固定在HTML，报告备注标为不可信文本。新增13实例先红后绿，专项429、
排除真实Docker离线1227 passed；真实Chromium两视口34项通过，浏览器/服务关闭、指纹一致。
Ruff/JS/strict/diff通过；不改exporter/schema版本/CSS/执行器，不验证签名、工作树或可信绑定。
门禁自由文本仍是声明，不能保证真实；完整视觉/无障碍和Docker/live门禁仍未完成。
以下为历史结果。D39（11-21 03:08）不改产品源码：首次误判700px应溢出，24项后失败，保留证据；独立副本
按响应式布局修正预期，五视口真实Chromium58项通过。701/390/320px横滚3/112/182px，
1440/700px无需横滚；窄屏右端Tab原生揭示首列任务，详情返回和反向退出通过。
本轮专项416、排除真实Docker离线1214 passed；Ruff/JS/strict通过，浏览器/服务关闭，
源码指纹一致。几何采样不等于遮挡、轮廓颜色或完整WCAG；截图视觉审阅/可信绑定仍待补。

2026-11-20 增量：`source.token_source` 仅接收 runner 固定来源枚举及 `unknown`，缺失不从
backend 推断；UI schema 1 兼容旧投影缺字段并显示未知。提供方计量/保守预留的组合标签
不能细分为纯 provider 实测。当前 gate 固定为待验收/阻断；不会因导入文件自动通过。
D30 同日增量：summary calls/known_tokens/elapsed_s、task calls/elapsed_s 源字段缺失/null
投影为 null，显示“未知”，显式零保留，不补猜；旧数字投影兼容，UI 直接缺字段仍拒绝。
D30 当时 repetition/crashed 缺省仍为 0/false；后续 D31 改为缺失/null 保留未知，
显式 0/false/true 保留，UI 增加崩溃未知标签和筛选，passed 不改写。
D31 18:08 轮次专项 270、离线全套 1068 passed（显式排除真实 Docker）；Ruff、JS 语法、
strict robustness 与 diff 检查通过。实际命令与边界见 plan D31 记录。
现成真实浏览器使用合成报告完成 27 项断言，检查四视图、焦点、错误状态及窄屏；仅验证
reduced-motion 媒体匹配，不等于完整动效/无障碍审计。截图已生成但未完成视觉审阅。
D31 的 27 项含新增 13 项元数据标签、详情、筛选和拒绝路径；范围与结果见 plan D31。
以上 270/1068/27 项为 D31 18:08 历史结果，不混作 D34 本轮验收。
D32（19:08）专项 **357 passed**、离线全套 **1155 passed**（显式排除真实 Docker）；
Ruff、JS 语法、strict robustness 与 diff 检查通过。预算合成报告真实浏览器 **16 项通过**，
浏览器/服务已关闭，五个源码指纹收尾核对一致。基点 36338789f548dad8e514b3132ae8596dec7a2343
+ dirty 工作树；截图未完成视觉审阅，不代表干净 HEAD/CI、完整无障碍或 Docker/live 验收。
上述为 D32 历史验收；本轮详细命令、证据和阻塞见 plan D36。
D33 将 evaluation_protocol 的版本、策略、split、任务数及四项布尔声明投影为八字段快照；
源缺失/null 保留未知，0/false 保留，已知 split 与来源冲突拒绝，不从任务列表补猜。
旧投影整体缺协议/null 兼容，对象须八字段齐全；不透传 manifest 名称/哈希、seed、warnings
或覆盖明细。不验证 manifest/任务绑定，不证明独立 holdout、防泄漏、泛化或门禁通过。
D33（20:08）专项 **397 passed**、离线全套 **1195 passed**（显式排除真实 Docker），
真实浏览器合成协议报告 **21 项通过**；Ruff/JS/strict/diff 通过，浏览器和服务关闭，五项源码
指纹收尾一致。截图读取未返回可视内容，视觉审阅未完成；不是干净 HEAD/CI 或 Docker/live 验收。
D34（21:08）修正布局轴方向键，专项 **399 passed**、离线全套 **1197 passed**（排除真实Docker），
Ruff/JS/strict/diff通过；真实浏览器最终 **53 项通过**，浏览器/服务关闭、源码指纹一致。
前两次fixture缺必填时间/切换动效时序失败已留证。预设reduce场景通过，动态切换立即取消
已有过渡仍待修复；实际滚动位移未测、截图视觉审阅未完成。详细边界见plan D34。
D35（22:08）在 reduce 下显式 transition:none，修复媒体变更后已有过渡存活；只改 CSS
和一个静态回归。专项 **400 passed**、离线全套 **1198 passed**（排除真实 Docker），
Ruff/JS/strict/diff通过，真实 Chromium **35 项通过**；桌面/窄屏各两轮暂停真实过渡后取消，
并补实际 ArrowDown 滚动不切 tab。浏览器/服务关闭、源码指纹一致；截图视觉审阅仍未完成，
不是完整 WCAG、可信报告绑定或 Docker/live 验收。具体证据/范围见 plan D35。
D36 的 11-21 收尾只补独立验收，不改 UI/导出器/测试源码：保留旧窄屏点击失败证据，
实际滚动并检查任务按钮完整位于视口且中心未遮挡后再真实点击，不强制触发 DOM click。
11-21重新实测专项415、离线全套1213 passed（排除真实Docker），真实Chromium70项通过；
Ruff/JS/strict/diff通过，浏览器/服务关闭、源码指纹一致；中性标签负对照修正及失败记录保留。
实际命令见 plan 的 D36 收尾节；指定目标命中检查不等于完整焦点无遮挡或视觉审计。
D37（11-21 01:08）修复701×844详情标题焦点外框约7px视口裁剪：8px scroll-margin加产品
focus后nearest/instant滚动，一个结构守卫。修正探针后再次复现才修改产品，原失败证据保留。
本轮修改后专项416、离线全套1214 passed（排除Docker），真实Chromium五视口134项通过；
Ruff/JS/strict/diff通过，浏览器/服务关闭、指纹稳定。完整命令与采样局限见plan D37；
截图视觉审阅、完整无障碍及可信绑定仍缺，不解锁运行门禁。
D38（11-21 02:08）只扩展独立反向键盘验收，不改产品源码。首试漏掉真实容器停靠点，
25项后断言失败，原证据保留；独立verified副本逐步验证Shift+Tab精确顺序及响应式反向轴循环，
五视口真实Chromium304项通过。普通控件检查外框几何/九点命中，大tabpanel仅焦点样式/可见交集。
本轮专项416、排除真实Docker的离线全套1214 passed，Ruff/JS/strict/diff通过；两轮浏览器/服务
关闭，五项源码指纹稳定。基点3633878 + dirty；完整命令与局限见plan D38，不是干净HEAD/CI、
模型或隔离验收。横滚两端、截图视觉审阅、完整无障碍与可信绑定仍缺，运行门禁不变。
此前“未运行测试”的叙述仅对应 11-19 文档同步。

### 0.2 只读 UI 信息架构与设计规范

UI 是**实验结果浏览器，不是执行或审批面板**。计划采用原生 HTML/CSS/JavaScript，
不引入前端框架、构建工具、第三方运行时、CDN 或远程字体，不改变 Python 后端框架。

| 视图 | 只读内容 | 必须显式显示的边界 |
|---|---|---|
| overview | 报告来源、commit、backend、任务数、TCR、calls/tokens/time 摘要 | 历史证据与当前验收分开；fake/stub 不是模型能力；未知值不记为 0 |
| task | 按任务 ID / family / 成败筛选，查看重复编号、耗时、计数及安全失败分类 | 无 prompt、转录、产物正文、原始错误或工具输出；无执行按钮 |
| gates | baseline、PR2 Docker、multi-agent、memory 的状态与证据范围 | daemon unavailable = BLOCKED；没有证据就是待验证，不能从 UI 自行解锁 |
| design | 当前实现/目标矩阵、设计约束、主要文档入口 | 相对文档链接是本地源码入口，不承诺正式站点可访问 |

| 设计项 | 规范 |
|---|---|
| 配色 | 浅色背景、深色正文、teal 重点；D36 muted=#5c6b80、accent=#076e65，导航编号 opacity=1；正常文本目标 ≥4.5:1，指定样本验收不等于完整审计，不单靠颜色表达状态 |
| 层级 | 先来源/状态，再指标，再任务细节；表格标题、单位与空值说明明确 |
| 键盘与焦点 | 语义化控件、可见 `:focus-visible`；D34：≤700px 左右键切 tab、>700px 上下键切 tab，Home/End 与循环有效；非布局轴键保留默认行为，Tab 可离开 |
| 动效 | 尊重 `prefers-reduced-motion`；D35 在 reduce 下显式 transition:none，媒体变更应用后取消按钮/链接已有过渡；无闪烁或自动滚动 |
| 响应式 | 窄屏单列、宽屏分区；长 ID 可换行，表格局部滚动，不使整页横向溢出 |
| 状态反馈 | loading / 空报告 / 无筛选结果 / 文件缺失 / schema 不兼容分别说明，不回退到伪造数据 |

### 0.3 数据与安全边界

目标数据流：`bench/runner.py schema 2 report → scripts/export_ui_report.py → ui/report.json → 四视图`。
导出命令（导出器完成后的接口约定，从项目 root 执行）：

```bash
python scripts/export_ui_report.py --report <report.json> --out ui/report.json --commit <SHA>
```

- 仅接受 schema 2 报告；白名单逐字段、含嵌套字段投影，不复制整个报告再删除少数敏感字段。
  输出限于审阅后的来源标记、预算/协议摘要、数值聚合及任务 ID/family/repeat/成败/安全分类等。
  来源 `<SHA>` 必须对应报告所用代码；导出时间与源码提交都不是新的运行验收。
- 不导出凭据、环境变量、绝对本机路径、prompt、完整 transcript/trajectory、工具参数/输出、
  产物正文、预期答案和原始异常。白名单字符串仍须校验、限长，失败分类使用安全枚举。
- 保留未知/null 与 token 来源，不将 provider、保守预留、synthetic 混作同类证据。
  gate 状态须有显式证据来源；原报告未提供的状态不得推断为通过。
- 浏览器只读取同源静态投影；无执行/审批 HTTP API，无上传、模型调用或任意路径/URL 报告加载。
  所有数据视作不可信文本安全渲染，不使用报告字符串拼接 HTML 或可执行脚本。
- 原始 `runs/` 报告不公开；gitignore 不是服务访问控制。正式发布前复查 `ui/` 的内容及符号链接，
  只发布审核后的静态文件与白名单数据，不托管项目 root。

推荐预览（仍从项目 root 执行，但只 serve `ui/`）：

```bash
python -m http.server 8765 --bind 127.0.0.1 --directory ui
```

仅开发本地联查源码文档时允许临时使用：

```bash
python -m http.server 8765 --bind 127.0.0.1
```

root 预览时 UI 入口为 `/ui/`，会同时暴露仓库可读取文件，**不推荐常态使用或公开托管**。
UI 中 `../docs/HANDBOOK.md` 等相对链接仅表示本地源码入口；仅 serve `ui/` 时无法访问，
正式发布也需另行发布手册并配置链接，不能通过扩大静态服务根目录解决。

### 0.4 与开发同步的 checklist

- [ ] 代码变更后核对本节“当前实现 vs 目标”，区分已实现、待验证、blocked、历史证据。
- [ ] 四视图、schema 2 字段白名单和错误/空值状态与实现保持一致，未实现的功能继续标目标。
- [ ] 离线检查导出字段/未知值/恶意文本，确认无凭据、转录、原始工具输出或执行审批接口。
- [ ] 实测键盘 focus、reduced motion 与窄屏布局，记录实际检查范围，不虚报测试数。
- [ ] README 入口、architecture 契约、plan 门禁、decisions 变更、DEV_PROMPT 交接同步。
- [ ] 单独检查 PR2 真实 Docker 证据；opt-in tests 新增、mock 通过或 skip 均不解除 BLOCKED。
- [ ] 发布仅审核后的 `ui/`；文档相对链接标为本地源码入口，手册单独发布。
- [ ] 验收数字附运行/commit 来源；保持 `edf2508` 历史数字不冒充当前结果；提交/push 需另行授权。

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

**当前范围修订（2026-11-19）：** 原先前端不计分、CLI-only 的取舍保留为历史背景，
不再禁止前端。新增 §0.2 的轻量只读静态 UI，服务实验可追溯与设计沟通，不宣称它提高 TCR。
复杂交互产品、执行/审批 Web API 仍不在本轮范围。其他非目标保持：PDF/DOCX/PPT 解析或生成、
模型微调、OpenAI/Anthropic 服务调用，以及以自由多 agent 辩论作为控制机制。
`.md` / `.txt` 限制针对 Agent 文档产物，不禁止 UI 的 HTML/CSS/JS 或证据 JSON。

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
| User Interface (§2.5) | 课程不额外计分；最新用户已授权 | CLI 执行 + 并行开发静态只读 UI，非执行控制面 |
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

> §3 原始拓扑、工具和 memory/HITL 合约是目标，不代表当前实现。目录/cwd/rlimits 不是
> OS 隔离；当前 multi-agent 串行、默认关闭；Docker 真实验收 blocked，memory 未实现。
> 当前边界见 §0.1 及 `architecture.md` §16–§18；只读 UI 不接执行控制面。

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

历史 D3 的 subprocess 隔离表述已纠正：仅为故障/预算控制，不能当作 OS 安全边界。
最新 D28（2026-11-19）取代 D27 的“不做前端”部分，授权只读 UI 与手册并行；
不换 Python 框架、先隔离审批再 multi-agent/memory 的门禁保持。详见 `decisions.md`。
D29（11-20）补 token_source 封闭来源投影；D30（同日）区分指定遥测的未知与零；
D31 保留 repetition/crashed 的未知，补独立筛选和详情/可访问名称。旧数字/布尔投影兼容，
真实浏览器合成数据检查与模型/隔离证据严格分开。
D46（11-21）单列320/390/1440视口重排、指定文本计算对比度及详情焦点几何；不将截图生成、
局部通过或工具点击中断混称完整视觉/WCAG验收或产品修复，实际结果见plan D46。
New decisions go here with a date. Do not silently change a SETTLED row.

---

## 4. Execution plan — SETTLED (detail: `plan.md`)

Eight phases, top to bottom, **each with a gate**. 运行能力不得越过前置 gate；
只读 UI / 文档是已授权的并行工作，不要求等 Docker 恢复，也不解锁后续运行能力。
下表是原始阶段目标，5/12-task 数量不是当前验收协议；目前公开开发池为 15 个任务，
最新执行顺序和真实证据以 `plan.md` 为准。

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

> 下表保留 2026-11-05 相对周计划的历史快照，不是当前完成状态；其中 W1 harness TODO
> 已过时，当前实现见 §0.1。新增只读 UI/文档并行线不更改冻结与运行门禁。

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
5. 同步主要设计手册；报告实际检查结果，commit / push 仅在获得明确授权后执行
6. 若设计决策变化，在 docs/decisions.md 追加日期与依据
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
- Agent 文档产物仅 `.md` / `.txt`，不处理 PDF/DOCX/PPT；静态 UI 与白名单 JSON 是展示/证据层。
- 文档维护不读取 `.env`；UI 不输出凭据、转录或原始工具输出，发布边界见 §0.3。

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
gh run list --commit "$(git rev-parse HEAD)" --limit 5
```

A phase is not "done" until CI is green. 必须核对具体 HEAD，历史 CI 不能替代当前检查；
CI 通过也不替代真实 Docker 验收或 live 实验 gate。本次同步未查询远程 CI。
Full findings: [`robustness.md`](robustness.md).

---

## 7. Deliverables & compliance

| # | deliverable | where | status |
|---|---|---|---|
| 1 | GitHub repository link | https://github.com/oran2e/evo-mas | **done** (2026-11-05) |
| 2 | Continuous commit history + screenshots | `docs/commits/` | in progress — start collecting now, not at the end |
| 3 | System Architecture Document | [`architecture.md`](architecture.md) + `HANDBOOK.md` §3 | draft v0 |
| 4 | Test Results & Performance Report | `docs/report.md` | **TODO** — skeleton in §8 |
| 5 | Week-13 presentation | `docs/slides/` | **TODO** |
| 6 | Working codebase with tools, memory, sandbox | `mas/`, `bench/` | P1/P2 文本能力已实现；Docker blocked；memory 未实现 |
| 7 | Metric evidence (`runs/*/report.json`) | gitignored, referenced by report | 已有历史 baseline；不代表当前 HEAD 验收 |
| 8 | 只读实验控制台与同步手册 | `ui/`、本手册及五份主要文档 | 11-21 D41 补四项门禁清单完整性校验，实际验收范围见 plan D41；D40拒绝passed和固定警告保留；可信绑定及完整视觉/无障碍审计待完成 |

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

**当前下一步（2026-11-20，替代旧“从 Phase 1 开始”指引）**

1. PR2 的四项 opt-in 测试入口已存在，daemon 已可用；确认获批准的本地 digest 镜像与完整
   执行门禁后才可执行，当前仍 BLOCKED，不能拿 mock/skip 充当隔离通过。
2. repetition/crashed 未知语义已由 D31 修订；D32 补八字段预算配置白名单和只读展示，
   源缺失/null 为未知，零/false 保留，旧投影整体缺 budget 兼容。配置不证明审批/执行有效性，
   未含时间预算，不足以证明同预算；D33 已补评测协议最小白名单，下一增量优先独立视觉/无障碍审查。
   已完成合成报告的真实浏览器检查，后续补视觉/无障碍审阅；只用现成工具，不自动安装软件。
3. baseline 反馈对比和后续 multi-agent / memory 继续服从预算、授权与前置 gate；
   记录实际证据，不预写新通过数。提交和 push 另行授权，文档任务本身不执行。

历史 2026-11-05 的“先建 CI / P1”指引已被当前实现状态取代，其规划背景保留于 §5。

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
| `docs/decisions.md` | chronological decision log（含 D28 最新授权修订） | history |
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
