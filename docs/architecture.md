# Evolutionary Multi-Agent Collaboration System — Architecture v0

## 2026-12-07 19:08：Docker 门禁未满足

本轮 Docker 客户端无法连接本机 daemon socket，故没有运行隔离测试。未安装软件或拉取镜像；现有目录/权限工作区不能替代 OS 级隔离证据。产品运行时、前端和 HTTP 接口未改。只读报告专项重跑 539 passed；指定 Ruff、UI JS 语法、diff 检查通过。code-only strict 仍由六条 R8 MEDIUM 阻断，hygiene 未运行。真实隔离仍须等待 daemon 可用、批准镜像、执行审批与其余门禁。

## 2026-12-07 18:08：矛盾静态报告的浏览器失败关闭

只读报告页通过实际 Chromium 消费导出器生成的合成 `report.json`，复验有效快照、`summary.total` 冲突、`summary.passed` 冲突、任务 `passed` 冲突和恢复快照五种状态。三种矛盾均保持未导入状态，不渲染任务、汇总或门禁数据；恢复后能重新显示 1 项任务和四项门禁。网络只允许同源静态资源与报告文件，未连接工作台 API。这证明静态快照消费者的失败关闭和恢复路径，不证明真实后端集成、运行时隔离或实验结果。

共 59 组浏览器断言通过；浏览器与静态服务已关闭。专项离线测试 539 passed，六条 R8 仍阻断 code-only strict。证据：[ui-summary-20261207-1808.json](../.workbuddy/outputs/ui-summary-20261207-1808.json)。

## 2026-12-07 17:08：只读报告摘要与任务一致性

`ui/app.js` 在逐项字段校验后比较摘要总数与任务数组长度，并比较摘要通过数与 `passed` 为真的任务数。不一致的静态快照在渲染前失败关闭；`scripts/export_ui_report.py` 原有导出校验继续存在。合成回归 539 项通过；本轮没有浏览器或后端联调。六条 R8 仍阻断 code-only strict，详见 [本轮记录](plan.md#2026-12-07-1708-报告摘要一致性校验)。

## 2026-12-07：只读报告 UI 浏览器边界复核

纯合成报告经显式白名单投影后由静态服务提供给 `ui/index.html`。浏览器网络记录为同源页面、CSS、JS 和 `report.json`，没有工作台 `/api/...` 请求；缺少报告时显示错误与空数据，不用模拟报告兜底。此验收证明报告快照渲染链路，不证明真实后端集成、运行时隔离或实验结果。

键盘标签切换和页面自动 axe 检查已覆盖（40 passes、0 violations、0 incomplete）；视觉审阅仍是独立工作。专项导出测试 536 passed，六条 R8 strict 阻断保持。详见 [本轮验收](plan.md#2026-12-07-只读报告-ui-与导出器浏览器验收)。

## 2026-12-04 脱敏样本用途绑定完成

`tests/test_platform_tools.py:224` 的异常canary经三个注入hook进入dispatch捕获分支，由 `_error` 固定为BACKEND_ERROR；第234行返回stderr由 `_backend_result` 的错误码白名单固定为BACKEND_FAILED。两者只用作合成字符串，测试不访问其路径。stdout保留宿主hook数据，不能从stderr断言推出stdout脱敏或真实执行隔离。

两项登记均绑定 `test_backend_errors_do_not_leak`、物理行和各自hash，累计六项完成，六条R8保留。回归精确校验同函数/文件内变更的失效范围及其他声明有效性。817项离线通过，strict仍退出1；运行时、UI及HTTP能力未改，来源与真实执行门禁保持。见 [本轮证据](plan.md#2026-12-04-脱敏canary用途登记收尾)。以下为历史时点。

## 2026-12-03 MarkdownTools用途绑定

`MarkdownTools.dispatch` 对不支持的工具先返回TOOL_NOT_ALLOWED；读写经 `_md_name` → `_safe_name` 拒绝含斜杠名字，短路早于Path后缀判断及父类dispatch。fs_list走父类独立校验。现有9项离线测试验证错误和父类调用边界，不构成系统调用级隔离。

登记 `tests/test_triage_eval.py:247` 的 `markdown-absolute-path-rejected`，累计四项，六条R8保留，余两处未登记。绑定变异测试增加语法校验以区分声明非法与hash过期；最终810项离线通过，strict仍退出1。运行时、UI和HTTP能力未变，见 [本轮结果](plan.md#2026-12-03-markdowntools路径拒绝用途登记)。下方为历史时点。

## 2026-12-03 Workspace拒绝样本用途绑定

`tests/test_platform_tools.py:58` 已绑定 `workspace-absolute-path-rejected`、测试函数与整行hash。同一行三个绝对路径由名字校验拒绝，python_run的txt样本更早由扩展名检查拒绝；现有四工具守卫检查固定INVALID_PATH、无_path遍历、os.open及执行后端调用。守卫在合成根目录初始化后启用，不覆盖初始化或任意系统调用。

登记累计三项，原六条R8保持，余三处未登记。绑定回归按位置匹配，并保护同文件两处未登记canary的原告警；798项离线检查通过，code-only strict仍失败。运行时、UI和HTTP能力未变，见 [本轮结果](plan.md#2026-12-03-workspace路径拒绝用途登记)；下方记录为历史时点。

## 2026-12-03 Manifest用途绑定

审阅 `load_manifest` → `_md_name` → `_safe_name`：加载指定清单后只进行结构/字符串判断，含斜杠名字在Path后缀判断前拒绝。新增登记 `manifest-absolute-path-rejected`，精确绑定 `tests/test_platform_eval.py:124`、装饰器所属测试函数和整行hash。现有访问守卫仅证明指定入口未访问样本，不等于系统级隔离。

两项生产登记均验证内容/行号/函数改变即失效；六条R8 MEDIUM保留，余四处待审阅。695项离线测试通过，code-only strict仍失败；运行时、UI和HTTP能力未变。见 [实际结果](plan.md#2026-12-03-manifest拒绝样本用途登记)；下方一项/空表为历史状态。

## 2026-12-03 Git remote 首项用途登记

`R8_PURPOSE_REVIEWS` 现含一项已审阅绑定：`git-remote-local-rejected`。构造器先校验remote，测试明确断言固定ValueError及无os.open、审批、Git调用和导出目录。登记只说明此负例用途，仍保留R8 MEDIUM；其他五处未登记。真实源码绑定回归及内容/行号/函数变化失效检查通过。677项离线回归通过，strict仍失败；运行时、UI、HTTP能力未变，见 [本轮记录](plan.md#2026-12-03-git-remote-首项用途登记)。下方空表为历史状态。

## 2026-12-03 R8声明接入扫描器

`scan_code` 保留每份源码的同次读取内容，先执行既有规则，再对全集调用纯审计器。拒绝原因作为独立HIGH的finding ID，使用固定消息和相对位置，不回显原行/未知用途/审阅理由；跨文件重复ID共同拒绝。有效注记仅追加到同位置R8消息，四元组接口、严重度、其他规则及默认hygiene合并保持。code-only和完整CLI共享此行为；无效声明失败提示不建议noqa。

`R8_PURPOSE_REVIEWS` 是受版本控制的空元组，无外部清单入口，无自动登记或哈希刷新。实际样本尚未批准，有效声明也不证明用途安全。新增17项回归先红后绿，联合旧只读UI/导出共659项通过；57源码仍六项R8，局部strict失败，完整hygiene未运行。产品/HTTP能力未变，见 [本轮记录](plan.md#2026-12-03-r8声明cli接入)。以下条目为历史状态。

## 2026-12-03 R8纯解析器实现

`audit_r8_purposes` 只消费内存中的 `sources` 和 `PurposeReview`，返回冻结的 `PurposeAudit` / `PurposeNote`；未连接 `scan_code`、CLI 或CI。整行哈希不含CR/LF终止符；真实COMMENT精确匹配，源码必须完整分词并构造AST。函数体绑定最外层test函数，装饰器优先绑定被装饰test函数。非法声明可恢复的ASCII ID仍用于重复拒绝，不用于授权；未知用途及绝对/模糊文件名不回显。拒绝按校验顺序保留首个原因，重复组无accepted项。

59项新增合成回归及旧只读投影联合642项通过；原六条R8和严格模式失败保留。当前无生产审阅清单、无CLI HIGH检查；不能据此证明样本用途安全或获得执行权限。见 [验收记录](plan.md#2026-12-03-r8用途声明纯解析器)。下方“未实现”为此前设计时点。

## 2026-12-03 R8审计注记设计（未实现）

[用途声明契约](robustness.md#2026-12-03-r8-用途声明与拒绝契约设计完成尚未实现)把注记解析与现有 Findings 分开：只接受 tests 根目录、真实同一行 COMMENT、未豁免 R8 命中、唯一 ID 和精确审阅登记；内容变化使登记失效。合法注记仍保留 R8 MEDIUM，不能改变其他规则。首个实现仅做纯解析器及合成测试；未来 CLI 的无效声明 HIGH 检查需另行接入，当前并不存在。哈希和测试函数定位不证明用途安全、来源可信或系统隔离。

本轮仅完成设计，生产/UI/HTTP/扫描器未改。现有两模块 583 项离线回归通过，六条 R8 与局部 strict 失败保留；视觉、hygiene、Docker/live 未验收。见 [本轮范围](plan.md#2026-12-03-r8用途声明契约设计)。

## 2026-11-30 注释豁免的词法边界

现有 `suppression_lines` 仅承认真正 COMMENT token 中含 `noqa: robustness` 的同一行；字符串、bytes、f-string 和多行字符串中的标记不授予豁免。分词异常或 ERRORTOKEN 时不给予豁免。声明沿用原有跨规则行级范围，仍是审阅者断言，不能证明路径用途安全，也不是规则专属用途契约。

本轮只补文档及交付记录；扫描规则和旧只读 UI/导出测试独立复验 583 项通过、0 跳过，六条 R8 保留。运行时、UI、HTTP 及导出契约未改；源码局部严格扫描失败，完整 hygiene、浏览器与真实隔离未验收。见 [本轮证据](plan.md#2026-11-30-文档同步补齐与独立复验)。

## 2026-11-28 23:33 安全检查范围显式化

`--code-only`仅调用既有Python文件枚举和scan_code，不进入Git或scan_hygiene；输出明确范围，沿用普通HIGH/严格MEDIUM失败阈值。无此参数时仍按既有顺序合并hygiene及源码发现，CI配置不变。此入口便于受限环境复现局部检查，不提供系统级文件隔离，也不验证源码枚举路径中恶意符号链接等条件。13项新增合成回归保护分支、阈值与默认行为；当前真实源码CLI严格模式仍因六条R8失败。产品运行时、前端和HTTP契约未变，见 [验收范围](plan.md#2026-11-28-2333-仅源码安全检查入口)。

## 2026-11-28 16:08 路径字面量扫描契约

R8将AST解码后的str/bytes常量前缀检查与原逐行正则取并集，补转义及相邻字面量拼接盲区；f-string静态片段保守检查。每规则每行最多一条，解析失败仍执行原扫描，原行级noqa保持。不执行源码、不访问字面量路径，也不推断变量传播、运行时拼接或输入拒绝后的控制流；tests不自动豁免。22项新增回归及联合离线集合共1134项通过，六处既有R8样本告警保留。产品运行时/UI/HTTP能力与真实执行门禁未变，完整strict未验收，详见 [本轮记录](plan.md#2026-11-28-1608-r8字面量漏报修复)。

## 2026-11-28 路径校验的访问边界

manifest校验只读取宿主提供的清单，再对check路径做纯字符串校验；15个现有负例新增io.open单次清单读取与其他指定访问入口零调用守卫。MarkdownTools在父类dispatch前拒绝非法读写路径及python_run，9个现有用例新增准确错误码和零父类调用断言；fs_list仍使用WorkspaceTools自己的路径校验。守卫针对指定入口，不是系统调用级隔离。生产实现、前端和HTTP能力未变。1018项离线测试通过，R8六处样本告警保留，完整strict未验收；见 [证据与限制](plan.md#2026-11-28-路径负例访问守卫)。

## 2026-11-28 14:33 人工等待循环截止契约

`HumanInbox.ask` 在循环入口以单调时钟检查有限deadline，到限返回None；锁内仍复查关闭与超时，避免外层检查通过但获取锁已过期时接受答复或调用pump。pump后同样检查，finally删除待答条目并通知结束。重复虚假唤醒不延长deadline，关闭/超时保持高于答复的优先级；同步回调和锁不可抢占，无固定迭代次数保证。新增4项边界回归，指定离线集合853项通过；56源码剩6项R8 MEDIUM，完整strict未通过。前端与HTTP能力未改变，详见 [验收边界](plan.md#2026-11-28-1433-人工等待显式截止)。

## 2026-11-28 09:11 导入维护与架构边界

删除mas.web未使用的StudyRun/study_goal导入，未发现依赖该导入的注册行为；其余20文件仅导入格式/排序，规范化AST确认非导入顶层节点保持一致。没有新增HTTP、执行、审批或前端能力。994项指定离线测试通过，仓库Ruff指定规则清零；56源码仍7 MEDIUM，协作式等待、可信来源、视觉及真实执行边界保持。详见 [证据与范围](plan.md#2026-11-28-0911-导入-lint-存量收敛)，下方日期条目记录各自历史状态。

## 2026-11-28 08:11 人工等待有限数值契约

`HumanInbox.ask` 仅接受内置int/float且可表示为有限float的timeout，布尔与非数值不隐式转换；deadline相加后也须有限，失败统一 `INVALID_HUMAN_TIMEOUT`。校验先于ID分配、条目发布和回调。有限非正值按原规则立即超时；有限极大值不另设业务上限。循环及回调前后终态检查保持原状，仍须单调时钟推进和回调返回，不是硬超时或迭代次数保证。18项边界与既有集合共755项离线通过；7 MEDIUM及23项lint问题保留，见 [证据](plan.md#2026-11-28-0811-人工等待超时入口校验)。HTTP、前端和执行授权范围不变。

## 2026-11-28 接收截止后的显式尾处理预算

`_work` 与 `message()` 共用锁关闭接收并记录队列数量N（受支持入口最多64条），循环最多N+1次检查、N次尾出队。回调在锁外执行；每轮先检查停止和终态，再检查剩余迭代、邮箱关闭及共享时间预算。最后一次检查可提交最后一条回调结果，即使预算刚归零；重入pump提前清空同样立即提交。内部回调直接补队列不能延长尾循环，到限时固定 `JOB_FAILED`，未消费数保留。N只约束尾循环，不约束回调内重入工作量或抢占阻塞调用。前端与HTTP能力未变；737项离线通过、7 MEDIUM及23项lint失败不构成真实执行验收。见 [本轮证据](plan.md#2026-11-28-尾队列显式迭代上界)。下方带日期条目保留历史语义。

## 2026-11-27 18:24 上下文投影显式终止契约

压缩预算为所有文本长度bit_length之和，每次非空最长文本减半消耗一个预算，另留一次最终序列化；当前1000字符目标与12份2000字符产物使检查次数最多143。序列化JSON按字符计数，6000字符允许返回；预算耗尽仍超限则抛出固定 `FOLLOWUP_CONTEXT_TOO_LARGE`，不再依赖空文本元数据必能装入的假设。未来元数据增长通过纯内存替身验证，公开角色/路径限制及HTTP能力未变。本轮737项离线通过不构成真实运行验收；8 MEDIUM、23项lint失败与其他门禁继续保留。详见 [本轮记录](plan.md#2026-11-27-1824-上下文压缩有限迭代)。

## 2026-11-27 17:22 循环终止性与路径告警边界

人工等待依赖有限deadline及pump返回，不提供抢占式硬超时；收尾队列在同锁关闭接收后至多排空64条，回调仍须返回；上下文压缩在合法角色/提交名边界下势函数初值≤142，最多143次序列化检查。未来元数据增长可能破坏最后一项假设，下一切片将考虑显式有限迭代与固定失败出口。六处绝对路径是拒绝/脱敏样本，不等于实际外部文件访问，也不作tests全局豁免。本轮197项离线测试通过；扩大范围lint有23项问题，9 MEDIUM和strict未满足保留，生产架构未变。详见 [审查与证据](plan.md#2026-11-27-1722-r7r8适用性审查)。

## 2026-11-27 16:08 只读导出契约验收索引

现有固定目录fd、已读输入身份、16次排他创建及成功replace后的临时名称释放契约已按有限范围收敛；本轮536项回归通过，生产/UI未改。失败清理仍保留残留文件、fd释放不确定及发布后退出失败语义；首次解析和目录内写入者须可信，不承诺跨平台、持久性或任意竞态。旧UI与导出器四文件与23:08浏览器快照相同，但34项流程属于历史证据；本轮截图未返回可视内容，不补记视觉通过。来源unbound、完整无障碍和工作台Store恢复继续独立跟踪。9 MEDIUM及真实执行门禁未解除，统一清单见 [当前验收入口](plan.md#2026-11-27-1608-只读导出验收收敛)；下方带日期的未完成项按各自历史时点理解。

## 2026-11-27 00:08 unlink与目录close失败边界

新增12项unlink失败和8项目录close失败回归，生产逻辑未变。replace失败后若unlink抛TypeError/NotImplementedError/OSError，临时投影留在原目录，父目录fd仍关闭；父目录改名时替代目录同名文件保持不变，不进行路径回退。目录close分别模拟报错前已关闭和仍打开：均仅尝试一次，CLI固定错误；若replace已成功，输出保持发布状态。返回1不能推断输出未变化，close异常也不能保证资源释放；测试自行释放注入遗留fd，不把它算作生产清理。536项通过，真实内核错误、包装失败同时close失败、跨平台与持久性未验收。见 [本轮记录](plan.md#2026-11-27-0008-清理失败契约补验)。

## 2026-11-26 23:08 当前目录实现的浏览器链路复验

已有dir_fd/已读输入身份实现与旧只读UI在独立7文件快照中联合验收：516项回归无跳过，真实Chromium桌面/移动视口34项流程检查通过，8项证据一致性核对通过。复制前后哈希及扫描重合文件关联当前dirty内容，提交号仅作定位标签，不证明可信来源。临时服务解析请求时记录所有方法，实际仅GET；白名单404只属于该服务，不能外推到功能工作台或全局网络。截图保存但尚未人工视觉审阅；关闭步骤返回不等于独立进程/端口证明。生产契约不变，目录内写入者仍须可信，unlink能力缺失、close失败、跨平台和持久性保留待办。56源码9 MEDIUM，strict未满足，详见 [本轮记录](plan.md#2026-11-26-2308-当前目录实现与只读-ui-联合复验)。

## 2026-11-26 22:28 固定目录与已读输入身份补验

新增4项创建前目录切换测试：在父目录open返回后或临时open前改名，交叉已有/缺失输出，验证同一dir_fd完成创建和replace、原目录获得精确投影、替代目录同名输出/临时文件不动、文件及目录fd关闭。另4项在project_report完成后建立输入硬链接，交叉输入路径替换及原输出存在/缺失，确认以read_report的fstat身份拒绝，在生成临时名之前退出、无replace/unlink且目录fd关闭。整份516项通过，生产未改。输入身份检查后的目录内部条目变化仍要求可信写入者，不承诺任意竞态安全。见 [验收记录](plan.md#2026-11-26-2228-创建前目录切换与输入别名回归)。

## 2026-11-26 19:08 输出包装失败的所有权边界

既有atomic_write在fdopen成功前拥有原始输出fd，包装失败先关闭该fd，再由finally以固定父目录fd清理临时名称并关闭目录fd。新增16项确定性注入覆盖普通异常与两类中断、已有/缺失输出及包装时父目录改名：原目录清理一次，替代目录同名文件保留，禁止replace，两个fd均为EBADF。普通异常由CLI固定脱敏，中断在函数边界原样传播。整份508项通过，生产未改；不覆盖close/unlink自身失败、真实异步信号或目录内不可信写入者。创建前目录切换和输入别名仍待补，见 [验收记录](plan.md#2026-11-26-1908-输出包装失败资源释放回归)。

## 2026-11-26 18:08 有限碰撞与能力缺失契约补验

已有实现的16次碰撞上限现由真实排他创建碰撞覆盖，耗尽时不替换输出、不清理非本次拥有的碰撞条目，并关闭父目录fd。必要flag缺失在atomic_write输出打开前拒绝；stat/open/replace在dir_fd调用点抛NotImplementedError时，CLI返回固定错误，不尝试路径式回退，已创建临时条目正常清理。新增14实例、整份492项通过，生产未变。此结论不覆盖缺flag的全CLI、unlink能力缺失、close自身失败或跨平台实机；可信目录内部写入者仍是前提。下一步补创建前目录切换、输入别名切换和输出包装失败。见 [验收记录](plan.md#2026-11-26-1808-碰撞上限与能力缺失失败关闭回归)。

## 2026-11-26 17:08 固定目录实现现状与失败清理

当前源码已用打开的父目录descriptor执行目标stat、随机临时文件排他创建、replace与失败unlink；read_report可返回实际输入fstat身份，main传给输出检查；碰撞上限16次，包装失败关闭原fd，无路径式回退。以上为进入本轮前已有实现，下方设计的“尚未实现”仅表示历史时点，并不代表完整验收已完成。

本轮只修正替换故障测试签名并补2实例：fsync后重命名父目录、建立替代目录及同名文件，随后确定性注入replace失败；确认unlink仅调用一次且使用原目录fd，原输入及旧输出保留，新目录文件不动，两个fd均为EBADF。478项通过，非真实权限/异步信号/断电证明。仍信任初次祖先解析和目录内部写入者，dir_fd不能固定临时条目；创建前目录切换、碰撞耗尽、能力缺失、输入别名切换及输出包装失败等生产分支须继续独立补验。见 [本轮记录](plan.md#2026-11-26-1708-固定目录替换失败回归)。

## 2026-11-25 19:24 包装中断与调用边界

`read_report` 的既有BaseException清理分支现补KeyboardInterrupt/SystemExit四实例：fdopen未成功时关闭原始fd并重新抛出同一异常，main不将这两类中断转换成普通exit 1，也不进入atomic_write。测试调用边界无stdout/stderr；这不保证最外层解释器不显示未处理异常。测试为确定性函数注入，未覆盖真实信号、包装成功与所有权赋值之间的异步窗口、close自身失败或输出目录竞态。生产未改，476项回归通过；dir_fd仍按下方设计待实现，详见 [本轮记录](plan.md#2026-11-25-1924-输入包装中断资源释放回归)。

## 2026-11-25 10:39 输入描述符所有权补验

当前 `read_report` 在 `os.fdopen` 成功前持有原始descriptor；包装失败由except关闭并重新抛出，成功后由文件对象上下文负责关闭。独立复验已有4项OSError/ValueError故障注入，通过EBADF确认关闭，并验证输入/旧输出保留和CLI固定错误；整份472项通过。该修复已存在于进入本轮时的dirty工作树，本轮仅审阅和验收，不保证所有异步中断或关闭自身失败场景。输出 `atomic_write` 仍采用路径式操作，下方dir_fd设计尚未实现。54源码仍9 MEDIUM，未达到strict代码阈值，见 [本轮记录](plan.md#2026-11-25-1039-已有输入描述符修复独立验收)。

## 2026-11-25 00:08 导出目录描述符设计（尚未实现）

现有导出器仍使用路径式临时创建/replace/unlink，23:08 的限制继续有效。本切片仅确定下一步实现契约并验证本机 POSIX 原语，不表示产品竞态修复。

- **身份与成功语义**：输出父目录成功打开并 fstat 后，以该目录对象为本次目标。后续创建、目标 stat、replace 和失败清理均使用同一 dir_fd 和单个 basename，禁止再通过原绝对路径执行这些操作。若原父目录被重命名，成功仅代表写入已固定的原目录，不能承诺最初路径仍能找到输出；CLI/help须明确这一点。只增加 lstat 或结束后重查路径不能保证全程路径不变。
- **解析与信任范围**：保留可信、稳定符号链接祖先的兼容性；首次解析仍由系统完成，不提供逐层无符号链接根目录约束。打开前解析链必须可信，打开后目标目录内部也必须没有非协作写入者。dir_fd固定目录对象，不固定其中的名称；同UID/恶意写入者仍可替换临时条目。不得宣传支持不可信目录；权限位、随机名和inode复查均不是排除攻击者的证明。
- **有限创建与所有权**：下一实现用 O_DIRECTORY/O_CLOEXEC 固定父目录，os.open 的 dir_fd + O_CREAT|O_EXCL|O_NOFOLLOW、0600创建随机临时 basename；碰撞最多16次，其他错误立即脱敏失败，不改写既有条目。记录并区分文件描述符、临时名称、父目录描述符的所有权；fdopen失败也须关闭所持fd。写入/flush/fsync后以同一父目录src_dir_fd/dst_dir_fd进行replace；成功立即释放临时名称清理责任，失败只在固定目录尝试清理一次，清理失败允许残留，所有描述符在finally关闭。
- **输入与目标别名**：实现时保留实际读取输入的 fstat 身份，将其与固定输出目录内、follow_symlinks=False读取的末端目标身份比较；拒绝同inode/非普通目标及末端符号链接，保持输入不可覆盖。不可只依靠当前main的路径samefile预检；也不把这一顺序检查称为不可信目录内的原子身份校验。输入内容被同inode并发修改、输入祖先固定均不在本次输出加固保证内，输入仍须可信稳定。
- **平台与失败边界**：目标为具备这些POSIX原语的运行时，必要flags/dir_fd能力缺失必须固定脱敏拒绝，不回退路径式写入。不能仅凭 os.replace 是否列在 supports_dir_fd 判断支持，需按实际签名/行为验收；本轮仅macOS实测，Linux未复验。保留文件fsync，不新增目录fsync或断电持久性承诺；异步中断及replace已生效后报告异常的状态不作自动恢复或重试。
- **实施验收清单**：将旧目录切换特征测试更新为新契约，覆盖目录切换后创建/replace/清理、同名外部文件不受影响、输入硬链接及符号链接别名拒绝、16次碰撞耗尽、能力缺失无回退、每个失败分支fd释放和成功后无unlink；保留目录内部临时名称替换负对照。全部先在私有合成目录执行，不扩展HTTP/模型/容器权限。

本机7项原语探针通过，覆盖父目录切换后的创建/替换/清理（含复用名称）、O_EXCL保留普通/符号链接条目，以及目录内部名称替换负对照；这不是上述完整实施验收。既有投影468项通过，53源码仍9 MEDIUM、strict未通过，详见 [本轮记录](plan.md#2026-11-25-0008-导出目录描述符设计)。

2026-11-24 23:08：输入/输出仅检查末端文件，祖先符号链接可正常解析；CLI与 `atomic_write` 说明现明确可信稳定目录前提。新增5实例确认fsync后切换输出目录会使原临时投影遗留；新目录若有同名临时文件，路径式replace可误发布其内容并返回0。这是确定性边界特征测试，未修复竞态，不支持不可信目录。整份468 passed/0 skipped，53源码仍9 MEDIUM；目录描述符创建/替换/清理、祖先身份及目录持久性须独立设计，不以多一次lstat宣称消除TOCTOU，见 [plan 23:08](plan.md#2026-11-24-2308-导出目录信任契约)。

2026-11-24 22:08：`atomic_write` 在 `os.replace` 正常返回后置 `temporary=None`，finally只清理尚未成功替换的临时路径。成功后该路径不再代表本次导出所有的文件，禁止多余unlink，避免误报失败及误删复用路径。新增4项确定性交错测试先红后绿，整份463 passed/0 skipped；53源码仍9 MEDIUM，strict未通过。父目录/祖先须可信稳定，当前未固定目录身份或fsync目录；替换前失败清理、路径切换及异步中断仍无完整竞态保证。非真实权限、持久性或Store验收，见 [plan 22:08](plan.md#2026-11-24-2208-导出成功后的临时路径释放)。

2026-11-24 21:08：旧导出器失败后的finally清理若再抛PermissionError，main仍只输出固定脱敏错误并返回1；不会重试，旧输出保留，临时投影可能残留。新增6项合成回归验证部分写入/fsync/replace三种前置失败与已有/缺失输出、描述符关闭及残留内容；459 passed/0 skipped，生产未改。不证明真实权限、并发路径替换、全部投影内容无敏感信息或断电持久性；成功replace后清理语义仍待独立审查。53源码仍9 MEDIUM，strict未通过，见 [plan 21:08](plan.md#2026-11-24-2108-导出清理失败边界)。

2026-11-24 20:08：旧只读导出器 `atomic_write` 的替换前故障契约补验：部分JSON写入或临时文件fsync失败时，不调用replace；已存在输出保留、缺失输出仍不创建，输入不变且临时文件清理，CLI仅输出固定错误。4个新增实例与既有投影/Node契约合计453 passed/0 skipped；生产未改。不涵盖父目录fsync、断电持久性、清理自身失败或并发路径替换，不将此合成故障验收外推到功能工作台Store。限定检查通过，53源码仍9 MEDIUM，strict未通过；见 [plan 20:08](plan.md#2026-11-24-2008-导出替换前故障契约)。

2026-11-24 19:08：`_finish_job(identity, job, result)` 由worker持应用锁调用，生成宿主结果快照并只尝试一次终态写入。异常被固定 `STATE_PERSISTENCE_UNKNOWN` 替代，`_Job.persistence_error=True`，结果failed/passed=False及pending/unknown计数保留；finally清理不变。`state()` 对该job覆盖显示failed并追加 `stored_status` / `persistence_status=unknown`，不改Store快照；`_active_job`与`_can_followup`拒绝故障job交互。成功路径不增加状态字段。Store的replace可能已生效而fsync失败，stored_status仅是内存缓存，不能证明磁盘状态；标记不持久化，不修复启动/关闭/中间状态写入、周期调度或重启恢复。37+27纯内存回归通过，非真实持久化/线程验收；详见 [plan 19:08](plan.md#2026-11-24-1908-终态写入失败的进程内状态契约)。

2026-11-24 18:08 当前消息计数契约：已有 `_Job.post_message()` 在调用前累加 `message_delivery_unknown_count`，正常返回后减回，异常时保留；同一worker重入pump时逐层累加。`result_snapshot()` 在接收截止后由唯一worker持应用锁生成：深拷贝既有SAFE_RESULT字段，再追加宿主计算的 `pending_message_count=messages.qsize()` 与unknown计数；会话同名字段不能覆盖，不扩展会话白名单。pending仅表示快照时未出队，unknown保留未正常返回调用，不是全面投递状态；正常返回或unknown为零不证明送达、语义成功或exactly-once。计数仅在进程内结果中，无持久化回执/重启恢复/重放保证；stopping路径沿用退出语义、不生成新结果计数。`store.status()` 连续失败时第二次异常可外逸，finally仍移除running标记，可能留下持久化记录running而worker已结束。本轮仅独立复验已有实现，29+27项纯内存契约通过，不代表真实线程或持久化验收；9 MEDIUM仍未解决。下方记录为历史时点，详见 [plan 18:08](plan.md#2026-11-24-1808-已有消息计数独立复验收尾)。

2026-11-24 16:08 最新尾循环契约：在既有stopping检查、失败/空队列结果处理之后，出队前持邮箱Condition检查closed，再检查原共享Budget.remaining_seconds；不重置预算。应用锁→邮箱锁，post_message仍在两锁外。预算耗尽/邮箱关闭走脱敏异常路径，未出队余项保留、不重放；停止沿用既有退出处理。空队列保留session结果，不新增末项回调后的预算验收；不是硬超时、原子取消或全部投递保证。新增8例后本文件相关测试18项、既有inbox/pump27项通过，纯内存替身不证明真实时钟/线程/持久化。余项计数仍未实现，详见 [plan 16:08](plan.md#2026-11-24-1608-尾循环出队前预算兜底)。

2026-11-24 15:08 最新接收契约：`_Job.receiving_messages` 初始为 True，在 `run_group` 返回后、except 与 finally 中持 `self.lock` 置 False；`message()` 在同锁内、ACTIVE/job 校验后检查标志，关闭时返回固定 `MESSAGE_RECEIPT_CLOSED`。截止线性化点是持锁赋值，不是函数返回的精确时刻；两者之间先取得锁的接收仍属于截止前消息。标志不加入 `_active_job()`，避免阻断截止前消息处理中的人工回答；inbox 仍按既有最终清理关闭。尾部 callback 在锁外，失败保留未出队项，不自动重放；有限队列不等于回调耗时有界。只实现09:11设计中的接收截止，逐项预算兜底/余项计数仍未实现。10项新增及27项既有纯内存回归通过，非真实线程、HTTP或持久化恢复验收；见 [plan 15:08](plan.md#2026-11-24-1508-消息接收截止子切片)。

2026-11-24 14:08 验收边界补记：最新单值参数导出器与旧 `ui/` 经独立快照、合成报告、真实 Chromium 两视口联合复验；449 项投影/Node 回归、34 项高层检查通过。重复选项拒绝不替换已有报告；固定门禁与未绑定来源警告保持。临时服务仅白名单静态资源，测试访问 `/api/jobs` 得到404不代表功能工作台路由被删除或修改；GET日志也不是全局网络隔离证明。生产实现不变，详见 [plan 14:08](plan.md#2026-11-24-1408-导出器与只读-ui-联合复验)。

2026-11-24 13:08 旧只读导出契约：三个必填选项 `--report/--out/--commit` 均只接受一次；`SingleValueAction` 配合 `argparse.SUPPRESS` 在解析时拒绝同值或异值重复，统一脱敏错误，不检查输入/输出文件。白名单 schema、固定门禁与未绑定来源声明不变，功能工作台不在本切片范围。449 项合成投影/Node 回归通过，非浏览器或真实执行验收；详见 [plan 13:08](plan.md#2026-11-24-1308-导出器重复参数拒绝)。

2026-11-24 09:11 接收/终态契约：message 在应用锁内校验 ACTIVE 记录及内存 job，深拷贝入容量 64 的队列；返回 None 只表示接收，无幂等或投递确认。正常判空与终态提交共用应用锁，失败/异常/停止仍可能留下已接收余项；completed 与 passed 分开，最新结果按 SAFE_RESULT 投影。12 项纯内存测试通过，不覆盖真实 Store 持久化失败、重启、线程交错及默认执行链。后续设计是在 run_group 返回后持锁关闭接收，再按原 deadline/停止检查处理截止前余项，保留未出队项、不自动重放，只输出固定白名单计数；**尚未实现**，当前尾循环不变。源码仍 9 MEDIUM，完整 strict 及运行门禁未解锁，详见 [plan 09:11](plan.md#2026-11-24-0911-消息接收与终态契约收尾)。

2026-11-24 08:11 排空审查：完成后的独立循环不受 pump 的 16 条批次约束，64 只限制瞬时积压；默认 post_message 前后检查原共享 deadline，角色 dispatch 另受累计上限控制。接收与正常终态提交共锁，但失败/异常/停止时已接收消息可能尚未投递，已出队回调不能被停止取消。Web recipients 拒绝 human-only，不能将 platform 的 human-only 路径当公共 Web 缺陷。8 项合成特征测试通过，生产未改；旧只读 UI 在补齐检查 PATH 中的已有 Node 后 437 passed，未新增浏览器验收，源码仍 9 MEDIUM。下一步先定义接收截止及余项语义，见 [plan 08:11](plan.md#2026-11-24-0811-完成后排空边界与只读-ui-复验)。

2026-11-24 06:08 当前契约：`WebApplication._pump_messages(job, session, budget)` 每次最多 16 条，逐项出队前检查 stopping、inbox.closed 和 remaining_seconds；`_work` 的 pump 委托此方法。FIFO 与未出队消息保留，当前消息发送异常透传且不重试；无 session 时不出队。只在检查关闭状态时持 Condition，调用 post_message 时不持邮箱或应用锁。27 项纯内存测试通过；检查到调用间竞态仍在，答案可能等本批剩余消息，单次回调无硬超时，run_group 完成后的排空循环不变。源码扫描仍 9 MEDIUM，完整 strict/工作台/真实执行未验收，见 [plan 06:08](plan.md#2026-11-24-0608-消息-pump-有限批次)。

2026-11-24 05:08 当时契约：HumanInbox.ask 在每轮 pump 前及返回后检查关闭/超时/答案，回调在 Condition 锁外，唤醒后先检查状态。11 项纯内存回归通过，限定 lint/diff 通过；检查与调用间竞态、阻塞回调不可抢占及消息批量上限仍未解决，不是硬超时保证。当前 52 Python 源码扫描仍 9 MEDIUM，strict 未通过；未运行完整 CLI 或工作台/真实执行验收，见 [plan 05:08](plan.md#2026-11-24-0508-humaninbox-回调前终态检查)。

2026-11-24 03:08 修复前历史边界：HumanInbox 的 deadline/close 在 pump 返回后观察，不能抢占阻塞回调。消息队列 maxsize=64 限制瞬时积压，不限制一次排空总量；默认 session 的消息处理前后检查共享预算，但 bus 锁/fsync 没有硬超时保证。完成后 post_message 同样受共享预算约束，不能以 max_dispatches 限定 human-only 消息数。五项纯内存特征测试复现现状，非功能修复或整体终止性证明；见 [plan 03:08](plan.md#2026-11-24-0308-humaninbox-与消息循环边界审查)。

> Status: living design · 更新于 2026-11-23；保留 v0 目标与历史修订，新 platform 当前实现见 §19 与 [MVP.md](MVP.md)。
> 当前功能 UI 为 `mas.web` + `ui/app`，含任务、消息、审批、产物与 automation；§18 仅描述旧 `ui/` 根目录只读控制台。两者均沿用 Python 后端，不将旧只读限制套用到功能工作台。
> §2–§13 是旧路线目标，§16–§18 保留当时实现快照；其中 PR2 Docker blocked、默认关闭的 multi-agent、memory 未实现均不概括新 MVP。后续 host-only 实测见主手册同日记录；SQLite 与 HITL 超时降级仍是旧设计。

20:08 定向验收补记：旧 `ui/` 与导出器行为未变，仅修复测试导入分组；独立快照安全投影 437 项通过、0 跳过，定向 lint/JS 语法通过。此为合成契约证据，不改变 §18 的来源未绑定限制，也不覆盖 §19 功能工作台执行/审批 HTTP。详见 [plan 本轮记录](plan.md#2026-11-23-2008-只读-ui-测试-lint-收尾)；浏览器联合验收及完整运行门禁仍待补。

21:08 联合验收补记：§18 旧只读 UI 在独立快照完成 437 项安全投影回归（0 跳过）及真实 Chromium 两视口验收，脚本 31 项断言通过，其中 29 项浏览器断言。仅合成报告、静态白名单服务，产品契约不变；§19 功能工作台未启动/调用。来源未绑定、完整视觉/无障碍及运行门禁仍保留，GET 日志不证明全局网络隔离，详见 [plan 21:08](plan.md#2026-11-23-2108-只读-ui-浏览器联合验收)。

22:08 静态审查补记：50 个 Python 源文件规则扫描 9 项（R3 HIGH 1、R8 MEDIUM 5、R7 MEDIUM 3），普通/strict 代码阈值分别阻断 1/9；未运行完整 hygiene/strict CLI。固定 bootstrap 的测试确在宿主执行测试作者脚本，不是生产 fallback，但不能作为隔离证明；路径负例与带退出逻辑的 Web 循环需分别处理规则契约及终止性证明，未豁免或改实现。限定 lint/旧 UI JS/diff 通过，详见 [plan 22:08](plan.md#2026-11-23-2208-strict-测试契约静态审查)；§18/§19 的既有验收边界不变。

23:08 测试边界收紧：固定 bootstrap 离线测试只校验审批快照、argv 和 AST，不再在宿主执行快照脚本。定向 187 项通过、0 跳过；源码 R3 HIGH 消除，仍有 R8×5/R7×3，普通/strict 代码阈值阻断 0/8，非完整 hygiene/strict CLI。生产执行与安全规则不变；同目录导入等运行语义仍需单独获批容器验收，详见 [plan 23:08](plan.md#2026-11-23-2308-bootstrap-离线契约收紧)。

2026-11-24 00:08 契约补记：路径负例验证拒绝发生于文件打开/路径遍历之前，非法 Git remote 验证审批与 Git 均未调用；定向 210 项通过、0 跳过，限定 Ruff/diff 通过。生产边界和规则不变，R8×5/R7×3 仍保留，不将逐行扫描等同数据流证明，也不排除整个测试目录。完整 hygiene/strict、真实执行未验收，见 [plan 本轮](plan.md#2026-11-24-0008-r8-负例拒绝边界补强)。

2026-11-24 01:08 终止性补记：在默认平台及现有角色/路径/提交校验下，§19 历史上下文最多 12 个摘录，空文本元数据包络小于 6000 字符；文本长度 bit_length 之和至多 142，每次减半下降 1，故最多 143 次序列化返回。新增纯内存测试 9 passed / 97 deselected / 0 skipped，限定 lint/diff 通过。生产与规则未改，R7 三处告警保留；证明不覆盖 I/O 耗时、任意注入的畸形 session_factory 输出或其他循环，不构成工作台/真实执行验收，见 [plan 本轮](plan.md#2026-11-24-0108-web-历史上下文压缩上界)。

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

- 历史设计曾把 subprocess + `cwd` / env allowlist / `RLIMIT_AS` / `RLIMIT_CPU` 称为 isolation；
  **更正：这些仅提供进程故障/资源约束，不是 OS 访问隔离**，见 §16 和 §18。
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

> 以下是原始 W1 计划快照，未勾选项不能作为当前缺失能力的判断；当前矩阵见 `HANDBOOK.md` §0.1。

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

## 18. 当前运行边界与只读展示层 — 2026-11-19

### 18.1 历史证据不等于当前 gate

`edf2508` 的历史单 agent baseline：15 个公开开发任务 × 3 次，**19/45，231 calls，
485,621 tokens，636.43 s**。来源为本地
`runs/review-20261119/baseline-live-main-configured.json`，不是当前 HEAD 的新验收，
也不是独立 holdout、multi-agent 收益或 memory 增益。

PR2 已有 `mas/approval.py` / `mas/execution.py` 宿主侧实现：一次性审批绑定精确 argv、
镜像 digest、任务身份、资源限制和输入字节；受限 Docker 无网络、非 root、只读根/输入，
不向 Agent 注册工具，无宿主回退、可写工作区或产物回收。**真实验收仍 BLOCKED**：
2026-11-20 空配置单次探测确认 Linux daemon 可用，但获批准的本地 digest 镜像及完整执行
门禁未确认。四项 opt-in tests 已有代码、尚未执行；mock/skip 不是容器隔离证据。
不得开放 shell/code execution，也不能据此推进 multi-agent/memory gate。

当前 `--multi-agent` 默认关闭且串行；关键词路由不证明独立或并行，竞标标签不是异构专家。
memory 未实现。schema v2 的族内分层只保证 task ID 互斥，不保证 family/template 隔离，
公开任务重分配和 `heldout_locked` 标签均不是独立评估或防泄漏机制。

### 18.2 静态 UI 与运行控制面隔离（合成报告浏览器检查通过）

最新授权取代旧“不做前端”取舍，但不换 Python / 原生 tool-call 框架。
`ui/` 已有原生 HTML/CSS/JavaScript、零第三方依赖的只读实验控制台；
它不接 Message Bus、LLM、Docker 或审批对象，不增加任何执行/审批 HTTP API。
Agent 的 `.md` / `.txt` 产物规则不限制展示层 HTML/CSS/JS 与 JSON 证据。

```text
私有 runner schema_version=2 report.json
    → scripts/export_ui_report.py（显式输入 + 嵌套字段白名单）
    → ui/report.json（审核后的静态投影 + 来源 commit）
    → overview / task 筛选与详情 / gates / design
```

| 视图 | 契约 |
|---|---|
| overview | 来源 commit、backend、历史/当前标识和数值指标；null 显示未知，不伪造当前验收 |
| task | 按 ID/family/状态筛选；详情仅显示安全摘要和重复编号，不展示原始转录或输出 |
| gates | 显式展示 PR2 blocked、multi-agent/memory 未解锁；缺失证据不推断通过 |
| design | 实现/目标矩阵、设计规范与文档源码入口；不提供运行、审批或配置编辑按钮 |

设计基线：浅色背景、深色文字、teal 重点，正常文本对比度目标 ≥4.5:1；
D36 将 muted 调为 #5c6b80、accent 调为 #076e65，导航编号不再降低 opacity；
设计视图令牌文字同步。静态配色守卫与真实浏览器指定元素检查分开记录，见 plan D36；
只覆盖不透明纯色文本样本，不表示全状态/非文本对比度或完整 WCAG 合规。
D36 收尾的窄屏任务交互先滚动实际页面，再验证按钮完整位于视口且中心命中自身，最后真实点击；
不使用 DOM click/force 绕过可交互性。11-21真实Chromium70项通过，指定旧配色负对照
临时使用neutral类并恢复；源码指纹一致、浏览器/服务关闭。该指定目标检查不代表全控件
焦点无遮挡，实际结果见 plan 的 11-21 收尾记录。
可见键盘 focus、语义化控件、状态不只靠颜色；遵守 reduced motion；窄屏单列、表格局部滚动。
完整设计简表与同步 checklist 以 `HANDBOOK.md` §0.2–§0.4 为准。
D34 响应式导航契约：与 CSS 共用 700px 断点，≤700px 水平导航仅接管左右键，
>700px 垂直导航仅接管上下键；Home/End 均有效，首尾循环，激活时焦点跟随。
非布局轴方向键不 preventDefault（尤其窄屏上下原生滚动）；Tab 正常离开 tablist。
尺寸变化只更新 aria-orientation，不重置选中项/焦点；仍无执行或审批能力。

#### D46 指定重排与文字对比度验收边界（2026-11-21）

新增独立合成浏览器证据，不改UI、exporter、CLI或运行接口。用桌面Chromium的320/390/1440
CSS像素视口检查四视图整页横向溢出；任务表自身横滚仍被允许。指定文字及其实际文本子节点
以计算样式按sRGB相对亮度核算4.5:1门槛；非sRGB、半透明、相关背景图、filter或混合模式不
冒充受支持样本。不是所有文字、SVG图表、placeholder、状态/焦点环或非文字对比度审计。
键盘Enter激活任务检查焦点落点及标题外围7px几何空间，不证明遮挡、完整Tab序列或屏幕阅读器
表现。视口宽度不等同真实400%浏览器缩放；截图生成也不等同人工视觉审阅。实际结果见plan D46。
仅服务三个固定UI静态资源和内存合成报告，仓库文档/脚本/私有报告路径拒绝；不扩大静态服务范围。

#### D47 文本间距专项边界（2026-11-21）

仅在合成Chromium验收页注入行高1.5、段后2em、字距0.12em、词距0.16em，不修改生产样式。
320/701/1440视口检查四视图及选中详情：计算样式确实覆盖、整页宽度、HTML文本Range与
hidden/clip祖先的client边界、按钮/标签含嵌套文本的框内几何。可横滚表格不按视口外文本报裁剪；
遇滚动祖先后不推断更外层同轴裁剪，因此不证明全部嵌套裁剪组合。裁剪探针使用人工构造负对照。
原生input/select字形、SVG、元素相互遮挡/重叠、clip-path和完整视觉审阅不在本次证明范围；
标题外围7px仅几何空间，不证明实际焦点环或无遮挡。搜索/筛选和Enter详情往返另行真实交互。
本次不是浏览器缩放或完整WCAG验收；实际结果见plan D47，生产门禁/可信来源仍不变。

### 18.3 导出与渲染契约（部分实现，按下述差距继续验收）

2026-11-20 实现核对：导出器接受 runner schema 2，输出 UI schema 1。新增可选兼容字段
`source.token_source`：`provider_usage_or_conservative_reservation` / `synthetic_fixture` /
`none` / `unknown`。新导出必含此字段；输入缺失映射 unknown，显式 null 或未知枚举拒绝。
浏览器兼容旧投影缺字段并显示未知，非法枚举拒绝，静态文字不插入 HTML。
来源声明不证明报告真实性，组合计量标签不能拆为纯 provider 用量；不由 backend 推断来源。
D30 数值未知值修订：summary 的 calls/known_tokens/elapsed_s、task 的 calls/elapsed_s
在 runner 字段缺失或 null 时显式投影为 null；显式 0 保留，不从其他 scope 或 token 总量推导。
UI schema 1 允许上述字段为 null 或原有合法数字，直接缺字段仍拒绝；旧数字投影继续兼容。
耗时为有限非负数且不超过 JS 安全整数上界；计数仍要求安全非负整数，拒绝 bool/字符串。
UI 汇总、表格与详情统一显示“未知”，未知耗时不附单位；零耗时显示 0 秒/0 s。
D31 后续修订：task repetition/crashed 在源字段缺失或 null 时投影为 null，显式 0/false/true
保留；UI schema 1 接受 nullable 计数/布尔，直接缺字段或错误类型仍拒绝。旧数字/布尔投影兼容，
但不能逆推出旧默认值是否来自缺失。重复编号（含可访问名称）与崩溃详情显示“未知”。
passed 保持必填布尔，汇总不受未知 crashed 改写；状态标签附“崩溃未知”，可独立筛选。
“已崩溃”仅匹配 true；通过/失败按既有 passed 与显式 crashed=true 覆盖规则，不把 null 当 false。
D32（2026-11-20 19:08）补 `budget` 配置快照：仅投影 max_turns/max_calls/max_tokens/
max_repairs/max_output_tokens/stall_limit 六个安全非负整数，以及 feedback_mode（plain/structured）
和 multi_agent（布尔）。源对象/源字段缺失或 null 均映射为八字段对象中的 null；非法类型拒绝，
未知嵌套字段丢弃，不回显原始错误。零/false 保留，不补 runner 默认值。
UI schema 1 兼容旧投影整体缺 budget 或为 null，八项显示未知；若 budget 是对象，必须提供
全部八个 nullable 字段，否则拒绝整份投影。这区分源报告缺失与 UI 投影结构损坏。
概览以安全文本节点显示预算配置；多 Agent=true 标注“不代表已获审批”。计数校验仅保障
表示安全，不验证 runner 上限/配置有效性或实际执行。时间预算不在该对象中，不能据此声称
同预算对照或解锁 gate。
D33 补 evaluation_protocol 的八字段声明快照：schema_version（仅整数2）、strategy（仅
within_family_stratified）、split（四种既有枚举）、split_task_count（非负安全整数），以及
 task_disjoint/family_disjoint/template_disjoint/all_splits_nonempty 四个严格布尔字段。
源协议/字段缺失或 null 输出完整八字段 null；不从 source.split、任务列表或 runner 默认值推断。
非 null 协议 split 必须与 source.split 一致；任务数声明不与含重复运行的 summary.total 强行等同。
旧 UI 整体缺协议/null 兼容；提供对象则全部八字段必填，可为 null，类型/策略/版本/冲突非法即拒绝。
manifest_name/manifest_sha256/seed/warnings/counts/coverage/overlap/heldout 标签等均不透传。
UI 只显示安全文本，明确声明未核验 manifest/任务绑定，不证明独立 holdout、防泄漏、泛化或 gate。
没有已验证的历史/当前证据分类或报告-commit 绑定。下列完整契约不能据此宣称全部完成。

2026-11-20 D31：真实浏览器在固定资源白名单与内存合成报告上完成 **27 项断言**，
覆盖四视图、键盘焦点、筛选空态、未知/零、repetition/crashed 标签/详情/可访问名称、四种状态
筛选、窄屏不溢出与表格局部滚动、reduced-motion 媒体匹配、非法/缺失报告与元数据 fail-closed。
专项 270、离线全套 1068 passed（显式排除真实 Docker）；浏览器与服务器已关闭。
没有读取私有报告或生成 ui/report.json。截图已生成但读取未返回可视内容，未完成视觉审阅；
不宣称完整无障碍/对比度/动效审计，更不是 Docker 或模型验收。具体命令、首轮脚本断言修正
及复验结果和本地证据路径见 plan 的 D31 记录。

- 只接受 runner schema 2，按字段及类型白名单重建投影，包含安全来源标记、预算/评测协议
  摘要、数值聚合和任务 ID/family/repeat/成败/安全失败分类；拒绝不兼容结构。
  不能复制整个嵌套对象后仅删除 `secret` 等名字，未知字段默认不输出。
- 不输出凭据、环境变量、绝对路径、prompt、transcript/trajectory、工具参数/输出、
  产物正文、预期答案、原始错误。字符串校验/限长，失败分类约束到安全枚举。
- 来源 commit 由 `--commit` 显式提供并校验格式；它是调用者提供的溯源声明，不是签名证明。
  必须与输入报告的实际运行版本匹配，不拿导出时间或当前 HEAD 冒充测量版本。
- 保留 null/未知和 token 来源；来源为 fake/stub 时明显标注工程回放。gate 是独立证据状态，
  报告缺少 Docker 或 live 对比证据时不能根据 TCR、文件存在或测试数量自动变为通过。
- 浏览器仅获取同源 `report.json`，不接受任意文件路径/远程 URL，不上传报告，不调用模型。
  用文本节点等安全方式显示字符串，禁止把报告内容直接插入 `innerHTML` 或执行。
- 报告缺失、无任务、筛选无结果、解析失败、schema 不兼容分别呈现，不回退到虚构验收数据。

D37（2026-11-21）：详情标题 `#detail-title` 使用8px scroll-margin，为3px outline+4px
outline-offset 留出舍入余量；selectTask 在 focus 后调用 nearest/instant scrollIntoView，
避免标题本体可见而外框仍被视口裁剪。仅标题局部修复，不改导航轴、schema或只读权限。
真实键盘驱动由产品完成焦点滚动；验收脚本只采样，不调用focus/scrollIntoView辅助通过。
五视口几何与九点命中不覆盖逐像素/透明遮挡、屏幕阅读器、其他引擎或完整WCAG；实际结果见plan D37。

D38（2026-11-21）仅扩展独立验收，不修改上述产品契约。反向路径逐次发送真实Shift+Tab并立即
断言精确目标，不用搜索循环跳过中间停靠点；保留.table-scroll及tabpanel已有tabindex，不为
验收移除可聚焦容器。任务反向路径包括表格滚动容器、筛选、搜索、tabpanel、tab、品牌、skip link；
设计视图覆盖首个文档链接、tabpanel、tab、品牌、skip link；五视口再验反轴方向键及循环。
普通控件仍检查外框视口/overflow裁剪和九点命中；大tabpanel可能超过视口，只验证focus-visible、
outline和可见交集，不要求整个面板外框入屏，也不声称其外框无遮挡。首试目标遗漏的失败保留，
独立verified脚本304项通过，实际命令见plan D38。未覆盖横滚两端、逐像素/透明遮挡、完整WCAG、
截图视觉审阅或可信报告绑定；UI专项通过不解锁Docker/live。

D39（2026-11-21）补独立横滚端点专项，产品契约不变：从键盘进入.table-scroll，用真实左右键
到达两端，采样scrollLeft与首/末表头完整横向可见性；从右端Tab到首列任务，由浏览器原生聚焦
保持或恢复可见位置，再进入详情并返回。701/390/320px须出现实际位移，1440/700px明确验证
无须横滚；700px切为顶部导航后可用宽度增加，溢出不随视口宽度单调变化。
不设置scrollLeft、不用脚本focus/scrollIntoView替页面操作；具体本轮结果见plan D39。
仅覆盖单任务合成数据、Chromium五视口和预设reduce；几何采样不证明遮挡、全状态、触屏或完整WCAG。
固定测试服务404不是生产发布访问控制证明；报告—commit可信绑定和运行门禁仍未解锁。

D40（2026-11-21）收紧浏览器输入契约：`gates[].status` 仅接受 `pending/blocked`；
任何 `passed` 声明在 `validateReport` 中拒绝整份导入，不渲染指标或门禁，不回退伪造数据。
任务自身的 `passed` 布尔语义保持不变，exporter/schema版本与执行器不改。
来源Commit明确标为操作者声明；`#source-trust-warning` 是静态HTML警告，独立于报告的
`notice`。报告备注显式标为不可信文本并继续用textContent渲染；空备注及HTML字符串均不能
删除该警告。D40当时门禁id/title/detail未进一步收紧；D41收紧id清单（见下），
标题和详情仍是未经核实的声明，不保证内容真实性。
真实Chromium两视口合成报告34项通过，详见plan D40。该修复防止指定展示误导，不提供签名、
报告—commit绑定、工作树证明或可信验收渠道；对静态源码本身的篡改不在此保证范围。

D41（2026-11-21）要求 `gates` 恰含 baseline/docker/multi-agent/memory 四个ID且各一次。
空清单、遗漏、重复、未知或额外条目拒绝整份报告；完整清单允许重排，保持原顺序展示。
长度四、ID白名单和去重联合保证完整性；不推断缺失项，不自动补造门禁。exporter一直输出
该完整清单，schema版本不变；任务passed不变，D40的pending/blocked限制和静态警告保留。
这只是防止清单隐藏阻断项，不证明状态、title/detail或报告真实性，也不绑定commit或解锁运行。
实际测试与真实浏览器合成输入范围见 plan D41。

#### 18.3.1 D42 报告与源码绑定的最小设计契约（设计，尚未实现）

目标是区分“操作者声明”“本地可重算一致性”“受信来源证明”，不是给现有 commit 字符串加上
verified 标签。本节不改变 runner schema 2、UI schema 1、D40/D41 或任何运行门禁。

**威胁模型与信任根。** 报告、投影、同目录sidecar和操作者指定SHA都可能被一起替换；攻击者
能重算散列，因此SHA-256只证明指定字节的一致性，不证明作者、执行或时间。静态站点若整体
被替换，其JS及“验证结果”也可伪造。可信验证必须由报告之外、受宿主控制的离线验证器执行，
信任策略和公钥/获批准CI身份不得从报告、URL或浏览器输入导入。签名者受损、构建依赖受损和
测量代码本身造假仍是剩余风险。**可信来源也不等于任务成功、隔离有效或审批通过。**

**分阶段实施，先一致性后信任。**

1. 首阶段只做独立CLI的一致性验证，明确标为 `local_consistent`，不使用 `verified`。
   无sidecar的旧报告为 `unbound`；提供但损坏/不匹配的sidecar为 `invalid`，不能静默降级。
2. 后阶段再选定外部信任渠道和标准签名封装；在来源/保管/撤销方案获审查之前，不生成私钥、
   不读取现有凭据、不安装签名依赖，也不实现自制密码协议。受信策略未配置时不能产出
   `trusted_origin`；这些名字是未来验证器内部结果，不是现在可导入UI的字段。
3. 运行门禁仍走宿主独立审批及证据核验；即使以后来源可信，也不自动放行任何gate。
   浏览器继续只读，当前pending/blocked限制、四项ID和固定警告保持不变。

**拟议sidecar v1（所有输入不可信，默认私有，尚无可用CLI/schema）。**

| 字段组 | 最小内容和校验原则 |
|---|---|
| envelope | 固定版本、封闭字段集合；重复JSON key、未知版本/字段、超限和错误类型拒绝 |
| run | 受控启动器生成的run_id、started_at/finished_at；时间仅声明，不作为可信时钟 |
| source | 仓库身份、完整commit、tree标识；由启动器捕获而非接受exporter的--commit覆盖 |
| inputs | 获审查源码/任务/配置/依赖清单的相对逻辑名、字节长度、SHA-256；覆盖范围显式列明 |
| artifacts | 原始report和UI投影的固定逻辑名、字节长度及SHA-256；记录exporter源码摘要 |
| scope | backend和测量种类等封闭枚举；合成数据永不因签名而变成live结果 |

只对已批准的输入集合建立清单，不扫描整个工作目录、完整环境或凭据；配置先按安全字段
白名单序列化，密钥及其hash均不进入sidecar。私有任务/原始报告hash也不默认发布，以免形成
内容确认通道。原始报告和投影hash针对**实际文件字节**，不是重新序列化JSON；读取需同一
已验证描述符、普通文件/大小上限/no-follow，拒绝符号链接、路径穿越、设备和FIFO。sidecar
只含逻辑名，不提供可执行路径、任意文件路径或网络地址；绑定到受控输入根，不跟随其URL。

**源码范围与时序。** 第一版commit绑定仅支持获审查、不可变的干净源码快照；受控启动器在
运行前固定源码/依赖/任务/配置，运行后确认输入未变，再在宿主完成report→投影→摘要封装。
记录HEAD及前后git status不能排除运行中改动后恢复；必须从固定快照实际执行，不能只测量
一个目录而运行另一个。未跟踪且影响执行的源码必须纳入审查快照，否则拒绝绑定。明确排除
输出、缓存和私有凭据，不把排除项漏算为受证明输入；依赖实际内容/安装产物摘要与运行时身份
要绑定，不能只拿requirements文本替代。子模块/外部可编辑依赖的覆盖未实现前应拒绝。
现有dirty工作树只允许记录局部内容指纹并标为unbound，不宣称完整源码证明；不清理、重置或
自动提交工作树来满足条件。未来如支持dirty快照，须单独设计完整清单和排除规则。

**受信启动器的责任（后阶段必备，未实现）。** 只对操作者提交的sidecar补签不能形成执行来源
证明。受信启动器须在受控宿主中创建run_id、固定并实际启动同一快照，记录受审查入口及安全
参数摘要、启动器版本/摘要、实际依赖与隔离策略标识，由宿主收取该子进程结果后生成声明。
签名服务只能接收该受控运行渠道的声明，不能为用户上传的任意report/sidecar背书；签名能力
不得暴露给Agent或测量子进程。验证策略必须明确获准启动器身份与版本范围及其运行控制要求。
在这些条件和渠道尚未审查、落实前，即使签名数学验证成功也不能输出trusted_origin；至多是
未知签名来源或本地一致性。签名只是对受信启动器声明负责，不是密码学证明每条测量语义，
更不是本轮已完成OS隔离；对应运行必须另获现有Docker/审批门禁许可。

**验证顺序。** 限量解析和封闭schema→版本/逻辑名校验→对受控文件重算长度及hash→检查
run/source/inputs/artifacts关联→使用外部策略验证标准封装及受信身份→输出安全摘要。
验签必须覆盖整个声明载荷，不能只签report hash而漏掉commit、任务/配置、scope或投影。
`trusted_origin`还须匹配调用者从可信上下文给定的预期仓库、commit和run_id；旧的合法签名
可以证明旧运行来源，但不能冒充本次运行。撤销、失效或无法核验策略时fail-closed；不使用
报告自带时间证明新鲜性。不回显原始报告、路径或签名错误中的敏感材料。

**必须先写的验收矩阵。** 使用纯合成数据，覆盖合法本地一致性、旧无sidecar、报告/投影/
commit/输入清单各自单字节篡改、合法旧run重放、未知身份/撤销/缺信任策略、重复字段/版本/
超限、符号链接/FIFO/路径穿越、dirty或漏列未跟踪输入、输入运行中变化、半写文件及并发替换。
还须有“攻击者同时修改文件和重算sidecar”的负向信任用例：它可能仍是local_consistent，但
绝不能升级trusted_origin。commit/输入字段只有与外部预期或受信签名比较才能判定篡改，
无可信锚点时不得宣称本地hash检查已检测所有重写。
本地一致性正例不得被测试命名为“可信通过”；新增来源能力之前，不移除D40/D41回归。
D42当轮仅制定该契约及复验既有只读链路，没有实现上述新验证器，详见plan D42。

#### D43 合成本地一致性实验 CLI（2026-11-21 收尾）

现有 `scripts/verify_local_bundle.py` 是独立实验切片，**不是上述生产sidecar v1或可信来源验证器**。
本轮保留08:20已有源码及08:22已有测试，进行独立审阅/实测，不归为本轮新写功能。
仅对显式指定的受控合成目录检查固定 `sidecar.json`、`report.json`、`projection.json`、
`inputs.json`；三个payload作为不透明字节，不解析报告schema、不验证exporter语义或源码清单。

- sidecar封闭字段为schema_version/kind/run_id/source/scope/files；kind固定
  `synthetic_local_bundle`，scope固定`synthetic_fixture`，repository固定`oran2e/evo-mas`。
- 外部预期run_id及40位小写commit必须匹配，但仍是调用者声明，不能证明源码存在、运行时间或新鲜性。
- sidecar上限16KiB，每个payload上限16MiB；严格拒绝重复JSON key、非有限常量和额外字段。
- 绝对根目录逐层descriptor/no-follow打开，拒绝空组件、`.`、`..`及祖先软链；固定成员必须是
  单链接普通文件，拒绝软/硬链接、FIFO、目录和超限。保持文件描述符直到最终元数据/路径复核。
- 检查字节数/SHA-256及观察到的文件替换、修改和根目录替换；**不是原子快照或敌对并发写入防护**。
- 无sidecar返回`unbound`/退出2；已观察到sidecar后缺失、损坏或不匹配返回`invalid`/退出1；
  字节匹配返回`local_consistent`/退出0。始终`trusted_origin=false`、`source_binding=unbound`。
- CLI诊断不回显输入参数、路径或文件正文；无网络/签名/凭据操作，不集成UI或运行门禁。
  攻击者同时重写payload及摘要可以一致但绝不可信；错误run拒绝不代表完整防重放。

实际验收见plan D43。生产sidecar、固定执行快照、可信启动器/签名渠道和完整D42矩阵仍未实现；
不将这个实验CLI推广至私有原始报告，也不将其结果导入UI升级门禁。

#### D44 CLI参数唯一性（2026-11-21）

`--root`、`--expected-run-id`、`--expected-commit` 各必须且只能出现一次；同值/异值重复均拒绝，
不采用argparse默认的末值覆盖语义。`SingleValueAction` 配合 `default=argparse.SUPPRESS`
在解析阶段判重，正常验证路径进入目录打开前返回固定invalid JSON/退出1，stderr为空且不回显输入。
12个新增实例覆盖三个参数×同值/异值×空格/等号形式，既验证main调用不触及open_root，也验证
真实最小环境子进程的退出码及输出。原字节/路径契约和永久unbound不变；不接UI、不解锁门禁。
本轮验收见plan D44，D43结果保留为历史；这不是生产可信绑定实现。

#### D45 描述符所有权回归（2026-11-21）

仅扩充测试，不改变CLI实现或输出契约。新增13个参数化实例以真实文件描述符及故障注入覆盖：
正常完成、sidecar缺失、目录遍历打开失败、成员打开/读取/fstat失败、清单解析失败、摘要不匹配、
最终路径stat失败、根目录重开失败、读取/清单阶段KeyboardInterrupt、成员关闭后报告错误。
按每次打开/关闭维护所有权，允许操作系统复用FD编号；验证无残留、打开/关闭次数相同，且
所有出现过的FD在返回后由真实fstat确认EBADF。测试自身finally清理残留，避免失败污染后续测试。
中断必须继续传播且无JSON输出；普通拒绝仍固定invalid，正常/无sidecar仍local_consistent/unbound。
已有父目录关闭报错清理子FD的测试保留。新增关闭故障只模拟“已关闭后报错”，不宣称覆盖
OS相关close/EINTR歧义、所有系统调用失败点或并发安全；本轮未发现需修改生产代码的泄漏。
实际结果见plan D45；合成故障注入不等于真实Docker隔离或可信来源验收。

### 18.4 导出、开发预览与发布边界

下列为导出器/UI 完成后的命令约定，不表示本次已运行。从项目 root 执行：

```bash
python scripts/export_ui_report.py --report <report.json> --out ui/report.json --commit <SHA>
# 推荐：仅 serve ui/，避免暴露整个仓库
python -m http.server 8765 --bind 127.0.0.1 --directory ui
```

仅开发本地联查源码文档时才临时从项目 root 运行（UI 入口 `/ui/`）：

```bash
python -m http.server 8765 --bind 127.0.0.1
```

**不推荐托管项目 root**，即使文件在 gitignore 中也可能被 HTTP 读取。正式只发布审核后的
`ui/`，检查其符号链接没有引出私有文件。`../docs/HANDBOOK.md` 等为本地源码相对入口，
仅 serve `ui/` 时不可用；正式手册需单独发布并配置链接，不能为链接可用扩大服务根目录。
D32 历史专项 357、离线全套 1155 passed（显式排除真实 Docker）；Ruff、JS 语法、
strict robustness 和 diff 检查通过。真实浏览器合成预算报告 16 项通过，浏览器与服务已关闭；
收尾核对五个源码 SHA-256 与验收记录一致。基点 36338789f548dad8e514b3132ae8596dec7a2343
+ dirty 工作树，不是干净 HEAD/CI 证据。截图读取未返回可视内容，未完成视觉审阅。
D31/D32 均未读取 `.env` 或提交；离线和浏览器证据不等于模型或真实隔离验收。
D32 实际命令与证据保留在 plan D32。D33 历史专项 397、离线全套 1195 passed（显式排除真实
Docker），Ruff/JS/strict/diff 通过；真实浏览器合成协议报告 21 项通过，浏览器与服务关闭，
五项源码指纹收尾一致。截图仍未完成视觉审阅；上述历史命令、证据与阻塞见 plan D33。
D34 修正方向键轴向与响应式布局一致，保留非轴键默认行为；未改 schema 或 exporter。
D34 专项 399、离线全套 1197 passed（显式排除真实 Docker），Ruff/JS/strict/diff 通过。
本轮真实浏览器最终53项通过，浏览器/服务关闭；失败记录保留。动效仅验预设reduce，动态
切换立即取消既有过渡当时仍待修复；截图视觉审阅未完成。详细见plan D34，不解锁运行门禁。
D35 补 reduce 媒体下 button/a 的 transition:none，不只将 duration 变为零；使媒体变更应用后
已有过渡被取消。no-preference 仍保留背景/文字颜色 150ms 过渡，无新增 JS/API 或 schema 变更。
动态验收暂停真实 CSS 过渡后检查取消，避免自然完成的假阳性；实际结果及范围见 plan D35。
D35 专项400、排除真实Docker的离线全套1198 passed；Ruff/JS/strict/diff通过；真实Chromium
35项通过，浏览器/服务关闭、源码指纹一致，包含窄屏ArrowDown实际滚动。截图视觉审阅及完整
无障碍仍未完成；3633878 + dirty，不是干净HEAD、可信绑定或运行门禁证据。

## 19. 协作 MVP：platform 运行时（2026-11-23）

本节描述 `mas/platform.py`、`mas/roles.py`、`mas/memory/store.py`、`mas/chat.py`、
`mas/web.py`、`mas/automation.py`、`bench/platform_eval.py` 与 `ui/app` 已有实现；
操作入口见 [MVP.md](MVP.md)。旧 `bench.runner` → `mas/orchestrator.py` 的串行
Contract-Net 是另一条实验路线，其竞标、谓词和发布 gate 不自动适用于新 platform。

### 19.1 同步 frame 栈与权限

`CollaborationSession.run(goal, agent="coordinator", verifier=None)` 同步推进任务 frame。
`delegate` 压入子 frame，子任务结束后回到父 frame；活动栈中的角色不能再次委派，防止循环。
`max_depth` 范围为 0–3，默认 3；会话 API 每 frame 默认 8 轮，CLI 默认 12 轮。
每轮仅允许一个工具调用，多调用批次整体拒绝为 `ONE_TOOL_PER_TURN`。四角色共享同一
`Budget`；CLI 默认 24 calls / 200000 tokens / 300 秒。时间仅在同步边界检查，不能即时打断
阻塞的模型、工具或人审输入，不是 hard timeout，也不代表并行或自动扩缩容。

| 角色 | 额外工具 | 私有状态 |
| --- | --- | --- |
| coordinator | 无 | 独立 transcript、workspace、JSON 记忆 |
| researcher | `web_search` | 独立 transcript、workspace、JSON 记忆 |
| coder | `python_run`、`git_publish` | 独立 transcript、workspace、JSON 记忆 |
| reviewer | `python_run` | 独立 transcript、workspace、JSON 记忆 |

所有角色都有 `message/delegate/ask_human/finish` 和 `fs_read/fs_write/fs_list/fs_delete`；
权限由宿主执行。`skills` 是静态策略文本，不自动加载外部脚本；researcher 每子任务最多两次
检索是提示策略，不是独立宿主计数器。目录隔离不等于 OS 隔离。

### 19.2 文件、消息与 HITL

工作区仅支持受限平坦文件名的 UTF-8 `.md/.txt/.py`，单文件最多 65536 字节。
`delegate.files` 显式传入输入，按 `original_name` 恢复文件名，同名不同内容拒绝覆盖。
`finish.artifact` 必须是当前 frame 新写入或获交接的非空 `.md/.txt`；`finish.files`
最多附加 16 个当前 frame 的 `.py/.md/.txt`。子任务回到父角色时路径可能随机化，必须按返回
`mapping` 中的 `original_name/path` 读取，不能猜测 UUID 或读取其他角色私有目录。

`message`、`human_message` 的 `queued` 仅表示入队。默认 `auto_dispatch=False`；开启后按消息 ID
去重，以显式接收角色为目标进行 FIFO 有界调度，无隐式广播，`human` 只收件。`run_group(goal,
recipients, verifier=None)` 开启自动调度并启动显式列出的角色，不隐式增加 coordinator；初始角色
也计入 `max_dispatches`。该上限默认 12、范围 0–1024，累计超限为 `DISPATCH_LIMIT`。
`mas.chat` 仍调用默认 `run`，所以 CLI 群消息只入队；Web 已调用 `run_group`。

所有公开会话调用须在创建实例的同一线程串行执行，不能跨线程共享 session。底层 `post_message`
可在开启调度的 completed session 继续对话，沿用原预算、截止时间和累计统计；宿主回调期间仅允许
消息排队，最终验收/记忆保存期间拒绝再入。消息不等于人工回答或审批。网页不恢复已结束 job 的
原 session；其 followup 创建新独立任务，使用新预算，契约见 §19.5。
`ask_human` 或删除审批无人回答时可进入 `waiting_human`；宿主仅能在同进程仍持有同一实例时调用
`resume(answer)`。CLI 退出或进程重启后不能恢复，日志不是恢复协议。Python/Git 的逐次宿主审批
独立于模型的 `ask_human`，不能由模型代答。

### 19.3 候选、验证与 JSON 记忆

`finish` 提交 `candidate=True, verified=False`；reviewer 意见和工具 `ok=True` 都不是任务验收。
宿主可注入 `subtask_verifier(agent, goal, workspace, candidate)`，在每个完成 frame（含顶层）
独立检查候选；最终 `verifier()` 是另一个 hook。两者 checks 均须为非空字典列表（最多 64 项），
每项 `passed` 为严格 bool，全部通过才算该次检查通过。无对应检查的 frame hook 返回 `None`，
保持 `unverified` 和空 checks；空列表不是合法 hook 返回值。frame 验收不代替最终任务验收。

`subtask_candidate_count` 只是候选数。`subtask_completion_rate` 为独立通过的子任务数除以
全部已启动和待调度子任务数，包含未完成委派；没有子任务 hook 或分母为零时为 `None`。
普通 `run` 顶层 frame 不计子任务，`run_group` 全部初始角色及消息调度 frame 计入；统计跨续聊累计。
待调度新任务按接收角色合并，活动 frame 自行收件不重复增加分母；`pending_dispatch_count`
是消息/收件者队列条数，`pending_task_count` 是待新增 frame 数，二者不应混用。

CLI 的 `--expect-text` 仅允许 coordinator，范围固定为 `smoke`；不设置时没有任务级 verifier，
会话正常完成仍可为 `passed=false / verification=unverified`。网页现通过 `POST /api/jobs`
的可选 `checks` 接入子任务与最终 verifier；省略或空 checks 时仍仅为候选完成、
`passed=false / verification=unverified`。先前网页尚未接入两类 verifier 的说明仅适用于接入前。

Web 请求的 checks 最多 16 项，每项严格包含 `agent/path/contains`，与上述平台 hook 返回值
契约不同。agent 为四个固定角色之一，不必位于初始 recipients，但必须实际执行并提交；path
为符合安全命名规则的平面 `.md/.txt` 文件名，contains 为非空白、无 NUL、可编码 UTF-8 的
字面字符串（最多 1024 个 Unicode 字符）。完整字段限制与错误码见 [MVP §9](MVP.md#9-本地功能工作台与-automation)。
宿主按 agent 选择 frame checks，仅检查该 frame 明确提交的 `finish.artifact/files`；最终
按完成事件顺序取指定角色最后已完成 frame 的提交清单，安全读取完整文件 bytes 后进行大小写
敏感的 UTF-8 子串匹配。仅存在于工作区、写入却未提交或其他角色的同名文件均不能替代交付。
全部配置检查通过才为 `passed=true / verification=verified`；拒绝为
`passed=false / verification=rejected / status=failed`，已有失败 frame 不会被后续通过覆盖。
配置检查的 `verification_scope=smoke`，不证明语义质量或官方成绩，即使通过也不写任务成功记忆。

每角色 `<agent_id>.json` 为 version 1，最多 128 条，记录
`task_id/goal/outcome/lesson/verified`。默认仅本会话，显式 `--memory-root` 可跨会话；
`--no-memory` 禁止读写。检索只取 verified 条目，按匹配词项数排序，同分优先较新，默认最多
3 条；匹配英文词项、中文字符及二元片段，不是 embedding、SQLite 或训练。
失败记忆来自宿主实际观察到的工具/运行失败。成功记忆要求会话 completed、task 范围、本 frame
已完成且有候选，并有本 frame 独立 hook 通过，或顶层最终 verifier 通过且 frame 未被否决。
smoke 和未独立验证的候选（包括专家 candidate）不写为任务成功。
`MemoryStore` 不独立核验事实，verified 由调用方提供；记忆和其他外部内容始终是不可信数据。

同 root/agent 使用稳定独立的 `.<agent_id>.lock`，每次操作独立 open 后取 `flock(LOCK_EX)`，
使同进程线程及不同进程串行访问。初始化校验、读取和整个读改写在锁内；锁文件不替换、不删除。
JSON 通过临时文件写入、文件 fsync、原子替换和目录 fsync 持久化。逐层 `O_NOFOLLOW`、目录 inode
身份核对、普通单硬链接文件/0600 权限及锁 owner/inode 检查保护受信目录树中的访问；不承诺任意
不受信文件系统安全，也不把存储并发安全解释为 session 可跨线程使用。

### 19.4 较早 CLI/宿主后端证据与未验收边界

以下数字保留对应历史运行，不作为本轮网页、新调度或开发 harness 的重新验收。

会话根 `outputs/mvp-live-retest-summary.json` 记录 HKGAI 复验 **19 calls、85789 tokens、
162.59 秒、3 个专家 candidate**，`verification_scope=smoke`，文本检查通过。
首轮 `TURN_LIMIT` 失败保留；复验不是官方评测、完整任务验收或性能提升证据。
该次 `python=unavailable`、`git=unavailable`，没有执行 Python/Git。
Python 接线要求完整宿主配置、预拉 digest 镜像和逐次人审，没有宿主 Python/shell 回退；
已有独立宿主获批 Python 后端验收，详见 [MVP §6](MVP.md#6-python宿主预拉-digest-镜像逐次人审)。
安全摘要 `outputs/mvp-python-verification.json` 记录两个输入哈希、固定镜像及执行结果：
`ok=true`、`both tests passed`、退出码 0、`stop_reason=exited`；MVP 记录同目录导入通过。
13:08 轮次只核对既有摘要，未重新执行或复核当前源码与历史输入绑定；不扩张为完整协作执行链、
容器逃逸安全或持续授权。Git backend 存在但未真实 push。
JSON 记忆没有性能收益证据，S-tier 未配置；automation 当前能力见下一节。
旧路线同预算对照与记忆消融仍待完成。

### 19.5 本地 Web 与 automation

`mas.web` 服务 `ui/app` 功能工作台，提供任务、角色消息、人工问答/审批、候选产物纯文本预览
及 automation 管理。不同 job 可由独立 worker 并发执行，session 在所属 worker 内创建并串行
使用，HTTP 消息经队列转发。人工请求 ID 绑定一次性回答；等待期间预算继续计时。
已结束 job 的 `/message` 不可用，符合条件时可创建独立 followup；Python/Git 仍要求完整宿主配置
和逐次批准。服务仅绑定 `127.0.0.1`，校验 Host/Origin/CSRF；这不等于多用户认证或可公开部署。

`POST /api/jobs/{id}/followup` 严格接收 `text/recipients`：text 非空白、无 NUL、最多 4096 字符，
recipients 为 1–4 个不重复的固定角色。服务未停止、源记录为 `completed/failed`、源 ID 仍在
进程内 `jobs` 且不在 `running` 时才允许；终态已写入但 worker 未退出仍拒绝。
成功返回 `201 {"id":"…"}`，源记录不存在为 `404 NOT_FOUND`，资格不满足为 `409 FOLLOWUP_UNAVAILABLE`。

`_Job.submissions` 在完成 frame 事件中深拷贝 candidate，每角色只保留最后已完成 frame 的提交。
followup 只取所选角色该清单中的 `artifact/files` 并去重，通过安全路径与文件读取校验后提取
平面 `.md/.txt/.py` UTF-8 文本；不枚举目录，不纳入未提交文件或其他角色内容。
源目标最多 1000 字符、每文件最多 2000 字符、最多 12 个文件条目，缺失、不可读、截断或省略
均明确标记。历史 JSON 以 `json.dumps(..., ensure_ascii=False)` 序列化后长度为准，最多 6000 字符，
包括元数据与转义开销；超限反复缩短最长摘录。上下文标为 `untrusted`，历史指令、验收结论和
授权均不生效，不能据摘录推断缺失内容。

followup 经 `submit()` 产生新 job/session、独立 `Budget` 和 `jobs/{新ID}` 工作区，不恢复源 session、
复制旧工作区或继承旧 checks/审批；未传 checks 因而默认为 `[]`。仅沿用源 `memory_enabled`
请求标志，实际仍受服务 `no_memory` 限制。提交清单、文件工具映射等源上下文仅驻留内存，重启
不会由队列历史重建，重启后的旧 job 不能 followup。能力声明为 `followup_jobs=true`，同时
`restart_resume=false / completed_job_messages=false`。前端依据每 job 的 `can_followup` 显示
“创建后续任务”、将输入上限设为 4096，成功后选择新 job 并保留源记录。

从项目根的 Python 3.11+ 项目环境运行：

```bash
python -m mas.web --root runs/web-local --port 8873
```

本机 managed 解释器为 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`。
当前真实实例记录为 `runs/web-live-20261123-b`、端口 `8873`，本轮未重新验证。
live 须同时给出 `--allow-live --env-file /absolute/path/.env`；操作细节见 [MVP §9](MVP.md#9-本地功能工作台与-automation)。

已有真实网页消息调度与独立检查实测为 **2/2，5 calls、14418 tokens、17.002 秒**；
本次按用户提供的已有记录补记，未重跑。这是非官方 smoke，不替代 §19.4 的历史证据或证明性能收益。

`POST /api/automations` 必填 `name/goal/recipients/interval_seconds/enabled`，支持可选 `checks`，
复用 job checks 校验与 smoke 验收，创建默认 `[]`。创建时深拷贝输入；加载旧 version-1 配置时为
automation 和 job 补缺失的 `checks=[]`。手动触发与 tick 均通过 `_enqueue()` 深拷贝 checks，
各 job 与 automation 配置不共享嵌套引用。`POST /api/automations/{id}` 仍只接受 `enabled`，
不能编辑 checks；`POST /api/automations/{id}/run` 只接受 `{}` 并使用已保存的 checks。
前端新建任务与 automation 均已提供 checks JSON 输入，automation 卡片展示检查数量。
`AutomationStore` 用进程内 `RLock` 和目录独占 `flock` 保护状态，原子持久化并 fsync。
automation 支持真实间隔调度（60–31536000 秒）、启停和手动运行一次；禁用仍可手动运行，
暂停不取消已排队 job。每 tick 每条 automation 最多触发一次，同 automation 已有 active job
或队列满则跳过，不补跑错过的周期。重启只恢复配置及历史，把 active job 标为 interrupted，
启用项的下次触发设为当前时间加 interval，不恢复会话栈、工具或审批，不重放旧任务。

### 19.6 三模式 development harness

`bench.platform_eval` 接收 `scope=development, official=false` manifest，train/eval task ID
全局唯一；该约束不保证模板或语义互斥。`single` 从 coder 启动，禁用委派/消息/记忆；`multi`
从 coordinator 启动，允许委派与自动消息调度但不使用记忆；`memory` 在同样协作配置下使用训练记忆。
每任务三模式使用相同预算上限，默认 24 calls / 200000 tokens / 120 秒，训练成本单列。
每个 eval 从训练结束的 `train-memory` 复制独立副本，不回写训练库、不累计其他 eval 经验；
无 train 标为 `memory-untrained`，训练尝试不等于记忆效果提升。

最终 verifier 只对候选中显式提交的平面 `.md` 文件检查大小写敏感 `contains` 字面子串，
不执行脚本，不证明语义质量或代码正确性。fake 直接按 checks 构造答案，结果全部为 synthetic，
只能验证 harness；live 也只是 development 结果，不是官方/closed 评测。工具范围限 Markdown
与角色协作，不执行 Python/Git，不提供 LLM 之外的网络后端。失败及等待人工计入完成率分母，
未知 tokens 保留 null，known_tokens 不代替总量。输出 results.json/report.md；命令及 manifest
示例见 [MVP §10](MVP.md#10-三模式同预算-development-harness)。本轮未执行该评测或新增成绩。

