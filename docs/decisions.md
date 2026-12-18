# Decision Log

## 2026-12-07 19:08：Docker daemon 不可用时停止真实隔离验收

本轮只检查 Docker daemon 并复跑本地只读报告专项。daemon socket 不存在，门禁不满足，故不启动 Docker、不安装软件、不拉取镜像，也不尝试宿主执行回退。539 项 UI 专项及指定 Ruff、JS 语法、diff 检查通过；六条 R8 仍使 code-only strict 退出 1，hygiene 未运行。真实单 Agent 基线及后续隔离/多 Agent/记忆实验继续等待各自审批和资源条件；没有额外模型额度许可时不发起付费 live 实验。

## 2026-12-07 18:08：用真实 Chromium 复验矛盾快照的失败关闭

保留只读报告页的摘要—任务一致性拒绝契约，并用实际 Chromium 对合成静态快照执行有效、三种矛盾、恢复五个场景。矛盾快照不进入渲染，恢复快照重新显示；网络范围仍限于同源静态资源和 `report.json`，不启动工作台后端。59 组断言通过，结果仅证明快照消费者边界，不扩大为真实后端、Docker/live 或模型实验验收。`tests/test_ui_report.py` 539 passed；R8 strict 阻断保持。详见 [计划记录](plan.md#2026-12-07-1808-矛盾报告浏览器失败关闭复验)。

## 2026-12-07 17:08：浏览器独立核对报告摘要

已导出的静态 JSON 可能与任务数组矛盾，因此只读页在消费时核对 `total` 和 `passed`；发现冲突就显示报告错误，不把摘要当作独立可信的任务结果。使用实际 UI 验证器和合成投影加三种变异做回归，专项 539 项通过。此次决定不改变四项门禁、HTTP 能力或真实执行授权；code-only strict 六条 R8 仍阻断。验收范围见 [计划](plan.md#2026-12-07-1708-报告摘要一致性校验)。

## 2026-12-07：用合成快照完成只读 UI 联调，不启动工作台后端

选择只服务 `ui/` 副本及导出器投影 `report.json` 的静态链路，避免把含 `/api/...` 请求的另一套工作台 UI 或真实运行转录带入浏览器验收。验证到概览、任务详情、门禁与键盘导航正常，缺报告 fail-closed；自动 axe 为 0 violations。项目测试环境专项 536 项通过；R8 strict 仍退出 1。此浏览器链路不等同服务端联合验收，也不改变 Docker/live/凭据门禁。

## 2026-12-04：完成用途登记并保留strict阻断

逐项审阅异常与返回stderr两处canary后登记redaction-canary，六处用途审阅全部完成；不改变R8严重度或阈值、不刷新此前四项hash。登记仅记录合成样本用途，不能作为stdout脱敏、Docker隔离或执行授权证明。

新声明与已有声明共用文件/测试函数，绑定变异断言因此改为按实际影响范围检查接受及拒绝集合；新增6实例，不修改生产解析器。817 passed / 0 skipped（1.35s），指定Ruff、旧UI JS与diff通过；code-only普通0、strict1，完整hygiene未运行。后续不重复扩展同类登记矩阵，优先在条件具备后补只读UI视觉或按批准材料推进真实隔离。见 [证据与门禁](plan.md#2026-12-04-脱敏canary用途登记收尾)。下方为历史时点。

## 2026-12-03：MarkdownTools独立登记与有效源码变异

仅新增MarkdownTools绝对路径拒绝样本用途，按物理行、函数和hash绑定；六条R8及strict阻断保持。首轮内容变异给顶层装饰器加缩进，产生INVALID而非STALE；修改测试为注释前空白变异并先ast.parse，不放宽错误断言、不修改解析器。其余三项hash未刷新，两个脱敏canary未连带登记。

最终810 passed / 0 skipped（1.16s），指定Ruff、旧UI JS与diff通过；code-only普通0、strict1，完整hygiene未运行。没有浏览器、Docker/live、凭据或发布操作；下一步逐项审阅余两处，见 [实际证据与门禁](plan.md#2026-12-03-markdowntools路径拒绝用途登记)。下方为历史时点。

## 2026-12-03：同文件逐行登记，保留未审阅告警

逐项审阅WorkspaceTools三种绝对路径在四工具分支中的拒绝顺序后，只登记对应物理行，不连带标注同文件两个脱敏canary。实际绑定回归改为按位置匹配，明确检查未登记告警无用途注记；新增3项内容/行号/函数变更失效实例。六条R8及strict阻断保持，用途登记不提供执行授权或系统隔离保证。

本轮798 passed / 0 skipped（1.16s），指定Ruff、旧UI JS与diff通过；code-only普通退出0、strict退出1，完整hygiene未运行。未进行浏览器、Docker/live、凭据或发布操作。下一步余三处逐项审阅，见 [证据与门禁](plan.md#2026-12-03-workspace路径拒绝用途登记)。

## 2026-12-03：Manifest负例独立登记

逐项核对加载及名字校验短路顺序后，仅新增manifest绝对路径拒绝样本登记；原R8和strict阻断保持，不将15项访问守卫解释为系统级隔离。实际源码绑定与三类变更失效检查扩展到两项登记，新增3实例；余四处继续逐项审阅。695 passed / 0 skipped（1.12s），指定Ruff/旧UI JS/diff通过；code-only普通退出0、strict退出1，完整hygiene未运行。未重跑浏览器、探测Docker或发起live/凭据操作。见 [证据与后续门禁](plan.md#2026-12-03-manifest拒绝样本用途登记)。

## 2026-12-03：逐项登记负例，保留阻断

只为已核对调用顺序与拒绝断言的Git remote负例登记用途，不批量批准另外五处，也不自动刷新哈希。旧空表断言改为真实绑定与原R8保留检查，另加三项变更失效回归。首次673通过/1失败源自旧空表断言；最终677通过/0跳过（1.15s）。指定Ruff、旧UI JS和diff通过；六条R8与code-only strict退出1保持，完整hygiene未运行。没有浏览器、Docker/live、凭据或发布操作；见 [证据与下一步](plan.md#2026-12-03-git-remote-首项用途登记)。

## 2026-12-03：无效用途声明阻断CLI，实际登记另行审阅

将纯审计接入scan_code以保证普通、strict及默认完整分支共享行为，复用同次源码读取避免二次读取之间绑定内容变化；该措施不保证整个仓库原子快照。拒绝声明产生独立HIGH，不受行级noqa豁免。有效声明仅附R8用途/ID，原告警及其他规则保留。增加空审阅常量表而不自动登记六处样本，后续必须逐项核对测试、位置与内容。

17项新增回归先红后绿，最终两模块659 passed / 0 skipped（0.98s），指定Ruff/旧UI JS/diff通过；57源码六条R8，普通code-only退出0、strict退出1，完整hygiene未运行。合成hygiene替身只验证默认分支合并，不能作为真实完整门禁证据。本轮无浏览器/Docker/live/凭据或发布操作，见 [当前证据](plan.md#2026-12-03-r8声明cli接入)。下方决策保留历史时点。

## 2026-12-03：纯解析器与扫描退出码分开交付

实现独立内存解析器及59项合成测试，现有CLI、Findings和六处样本保持。登记记录由调用者传入，本轮只有测试构造，无生产审阅批准。复核暴露格式错误声明的重复ID遗漏及嵌套装饰器归属错误，修正后增加对应拒绝/定位回归；可恢复ID仅参与拒绝，未知内容不回显。哈希明确绑定去除CR/LF终止符的整行UTF-8内容。

最终两模块642 passed / 0 skipped（0.96s），Ruff、旧UI JS、diff通过；code-only strict仍六条R8、退出1。CLI HIGH接入、真实登记、视觉和真实执行门禁留待独立增量；本轮未运行浏览器、Docker/live或凭据操作。见 [本轮记录](plan.md#2026-12-03-r8用途声明纯解析器)。以下章节为历史决策。

## 2026-12-03：先建立用途审计契约，保留告警

旧截图读取仍无可视内容，未重复历史浏览器矩阵。本轮按上轮计划完成 [R8用途声明设计](robustness.md#2026-12-03-r8-用途声明与拒绝契约设计完成尚未实现)，选择只加规则专属审计注记：合法声明也保留 R8，拒绝条件、登记失效和测试矩阵先写清。没有新增豁免、修改源码或把六处样本自动登记为已批准。纯解析器、CLI接入和实际登记分开推进，避免声明本身被当成安全证明。

583 项现有离线回归通过不代表新解析器通过；57 源码六条 R8 使 code-only strict 退出 1，完整 hygiene 未运行。浏览器视觉、可信来源、隔离审批、额度和凭据轮换门禁保持。见 [本轮验收](plan.md#2026-12-03-r8用途声明契约设计)。

## 2026-11-30：更正未完成收尾，不追认历史交付

进入时发现凌晨计划声称五主文档已同步，但其余四份仍停留在11月28日，引用的汇总文件也不存在。本轮保留凌晨原始验收 JSON，更正计划的完成范围并使用本轮新报告，不将旧代码修复归为新增，也不补称先红后绿。

重新运行两模块得到 583 passed / 0 skipped（1.10s），仓库 Ruff、旧 UI JS 语法及 diff 通过；六项 R8 和 code-only strict 退出 1 如实保留。仅同步五主文档和执行记录，真实浏览器、可信来源及 Docker/live 门禁继续等待。后续用途声明须独立设计规则专属、可审计的拒绝契约，不能靠全局豁免测试消除告警。见 [当前证据与范围](plan.md#2026-11-30-文档同步补齐与独立复验)。

## 2026-11-28 23:33：局部检查有正式入口，完整门禁保持

当前凭据限制不允许执行完整内容扫描，过去各轮通过一次性脚本直接调用scan_code。本轮增加显式 `--code-only`，把检查范围与退出状态同时呈现，保留默认完整扫描与CI；不使用该开关解锁Docker或live。13项新回归先红后绿，7模块1147项离线通过；真实局部严格检查仍退出1，六项R8不豁免。旧截图仍无法可视审阅，历史浏览器结果不计入当前验收。下一步精确用途声明需独立设计，见 [证据与边界](plan.md#2026-11-28-2333-仅源码安全检查入口)。

## 2026-11-28 16:08：增加解码检测，保留原路径告警

源码正则漏报可由13个新用例稳定复现。本轮选择加法式AST识别，不用AST替代原规则，也不凭测试目录或异常字符串上下文静默免除原告警；同一行去重，解析失败保留旧检测。其他9项回归保护直接路径、测试样本、noqa、语法错误和非路径前缀。7模块1134项离线通过、仓库Ruff/旧UI JS/diff通过；57源码仍6项R8，完整strict未通过。后续用途声明需独立设计可审计边界，不把字面量识别当作数据流或系统隔离证明。见 [证据与限制](plan.md#2026-11-28-1608-r8字面量漏报修复)。

## 2026-11-28：先补路径负例证据，保留规则告警

六处R8命中经源码核对，涉及四类拒绝样本及两处backend脱敏canary。现有manifest与MarkdownTools用例仅判断拒绝结果，本轮补充指定文件访问入口及父类dispatch零调用守卫，并验证准确错误。保留明文合成样本、扫描规则及六项告警；不以隐藏字符串或全局豁免tests清零。1018项指定离线测试、Ruff、旧UI JS与diff通过，不代表完整strict、浏览器或真实隔离验收。下一轮若调整规则，应另行验证实际绝对路径访问仍被捕获。见 [范围与证据](plan.md#2026-11-28-路径负例访问守卫)。

## 2026-11-28 14:33：循环入口表达截止，锁内检查继续保留

采用显式单调时钟截止条件，使等待循环的终止条件可直接审阅；不使用任意迭代次数限制改变正常等待时长，也不删除锁内复查。新增4项语义回归核对虚假唤醒、锁等待跨截止和已有答复竞争，未将这些用例描述为修复前必失败。853项指定离线测试、Ruff、旧UI JS及diff通过；R7告警消除不意味着获得硬超时保证，6项R8和strict门禁保留。未修改扫描规则或扩大HTTP/模型权限；下一步处理路径负例规则适用范围。见 [本轮证据](plan.md#2026-11-28-1433-人工等待显式截止)。

## 2026-11-28 09:11：独立收敛导入问题，不混入行为改写

本轮选择已复现的23项lint存量作为有限增量。先审查实际导入顺序及模块副作用，再对21个明确文件应用修复；不修改等待循环或安全扫描规则。规范化AST和逐文件候选比对约束本轮差异，独立补丁区分已有dirty内容。994项离线回归与仓库Ruff通过分别记录，7 MEDIUM和完整strict/hygiene未验收继续保留；不以lint清零解锁真实Docker或模型预算。下一轮再审查等待循环的截止表达，见 [本轮记录](plan.md#2026-11-28-0911-导入-lint-存量收敛)。

## 2026-11-28 08:11：非法等待参数在发布前拒绝

本切片只收紧HumanInbox数值入口，保留有限负值归零及已有回调顺序；不隐式解析字符串或接受bool，不让非有限deadline进入邮箱。超大整数转换溢出同样脱敏为 `INVALID_HUMAN_TIMEOUT`。新增18项测试含发布前副作用守卫、截止相加溢出、非正立即超时及正值答复；修复前11失败，改后755项离线通过。保持原while及R7告警，避免把入口校验误称抢占式超时；7 MEDIUM和23项lint失败分别记录。下一步独立处理lint或循环截止表达，真实执行门禁继续保留。见 [本轮证据](plan.md#2026-11-28-0811-人工等待超时入口校验)。

## 2026-11-28：尾处理预算固定在接收截止时

采用同锁捕获N及N+1次有限检查，不依赖队列最终必空的假设。额外一次检查用于保存最后结果，不再调用消息回调；内部违规补队列时固定失败，不继续消费或自动重放。保留停止优先级、非completed结果、空队列不额外检查预算及重入pump行为；不声称具备抢占式硬超时。新增4项边界回归，本轮指定集合737 passed / 0 skipped（2.75s），7 MEDIUM和Ruff23项失败独立保留；不通过改规则消除告警。下一切片为人工等待timeout有限值校验。见 [实现与验收](plan.md#2026-11-28-尾队列显式迭代上界)。

## 2026-11-27 18:24：压缩预算耗尽时明确失败

采用文本长度bit_length势函数作为显式循环预算，保留原有最长文本减半顺序和6000字符返回边界。元数据增长使空文本仍超限时返回固定领域错误，不删元数据或放宽限制。新增4项纯内存回归覆盖6000/6001及目标空/非空，并保留合法角色、多文件、控制字符的既有测试；无HTTP或执行能力变更。737项离线回归通过，初次隔离PATH缺Node的23失败/3跳过留档，补现成运行时后同集复验。扫描剩8 MEDIUM与lint23项失败分别报告，不清理无关既有改动或豁免R8。下一步独立处理尾队列显式上界，详见 [本轮记录](plan.md#2026-11-27-1824-上下文压缩有限迭代)。

## 2026-11-27 17:22：分别记录终止性依据与规则门禁

本轮选择完成现有9条告警的逐项审查和197项定向离线复验，不仅凭正则判断循环无界，也不因测试用途直接豁免R8。三处R7记录成立前提、阻塞边界和最小后续方案；下一切片优先为上下文压缩增加显式有限迭代和元数据超限失败。扩大源码范围lint的23项失败独立记录，不沿用导出器限定lint通过结论，不批量改动既有开发内容。生产/UI/测试/规则未变，Docker/live与可信来源门禁保留。见 [审查记录](plan.md#2026-11-27-1722-r7r8适用性审查)。

## 2026-11-27 16:08：收敛有限验收范围，保留未满足门禁

导出器现有536项回归本轮复验通过，已有浏览器产品快照与当前四文件相同，选择汇总验收清单并修正README过时计数，不增加同类故障组合或重复浏览器矩阵。历史34项浏览器流程不改称本轮实测；截图读取未返回图像，继续标记视觉未完成。五主文档统一入口，来源绑定、完整无障碍、持久性及真实运行独立待办。下一切片优先处理3处R7的终止性证据及6处R8测试负例的规则适用性，不豁免规则或继承历史审批。见 [本轮记录](plan.md#2026-11-27-1608-只读导出验收收敛)。

## 2026-11-27 00:08：记录清理失败的实际语义

本轮只补20项故障注入测试，保留既有生产实现。断言清理调用确实携带原dir_fd且只执行一次；unlink失败明确断言临时投影残留，不误称清理完成。目录close异常覆盖释放前后两种状态，禁止盲重试以避免潜在fd复用误关；不回滚已经成功发布的输出。固定CLI错误继续脱敏，文档明确失败退出不等于未发布。536项通过与9 MEDIUM/strict未满足分别报告；不以合成测试代替真实系统故障、Docker或模型实验。下一步转向只读验收清单和现有截图复核，避免无限扩展同类矩阵。见 [本轮记录](plan.md#2026-11-27-0008-清理失败契约补验)。

## 2026-11-26 23:08：以当前快照复验浏览器链路并分开报告门禁

dir_fd分支回归补齐后，本轮选择当前导出器→合成投影→旧只读UI真实Chromium联合复验，不继续重复增加同类测试。保留已有生产/UI改动；验收脚本补复制时哈希核对、所有已解析请求的方法记录及截图，独立一致性检查关联快照/源码扫描并核验34项计数及预期退出码。516项回归、34项流程和8项一致性核对通过分别报告，9 MEDIUM与strict未满足不被脚本exit 0覆盖。截图未完成可视审阅，不声称完整视觉通过；临时白名单与GET日志不证明真实后端权限或全局隔离。五主文档同步，README当前状态修正过时“尚未实现”，历史记录保留。详见 [本轮记录](plan.md#2026-11-26-2308-当前目录实现与只读-ui-联合复验)。

## 2026-11-26 22:28：用文件身份验证延迟别名拒绝

本轮只补8项回归，不改既有dir_fd生产实现。目录切换注入分别放在父目录open后与临时open前；别名注入放在输入读取与投影完成后，使CLI早期samefile检查无法代替输出阶段身份检查。输入路径替换用例保留已读文件，确保按原fstat身份拒绝；禁止临时创建、replace及unlink避免提前失败假通过。总516项通过，strict仍9 MEDIUM；下一轮优先浏览器联合复验，局部合成测试不替代真实隔离或模型实验。见 [本轮记录](plan.md#2026-11-26-2228-创建前目录切换与输入别名回归)。

## 2026-11-26 19:08：补输出包装所有权回归，保留中断语义

本轮选择输出fdopen失败作为独立小增量，不改既有生产实现。测试让输入包装正常执行，精准在输出包装注入异常；通过实际捕获fd、单次dir_fd清理及禁止replace验证分支，避免把提前失败误作覆盖。覆盖父目录改名后的同名文件保护，并保留KeyboardInterrupt/SystemExit原样传播。新增16项、整份508项通过；本机文件原语配合故障注入不替代真实信号、浏览器或Docker验收，strict仍9 MEDIUM。见 [本轮记录](plan.md#2026-11-26-1908-输出包装失败资源释放回归)。

## 2026-11-26 18:08：用真实碰撞和明确注入点验证失败关闭

本轮只补测试，保留既有dir_fd实现。碰撞用16个实际已存在文件触发O_EXCL，断言上限、内容保留和禁止替换/删除；能力缺失用显式接受dir_fd的替身并核验实际进入一次，避免错误签名产生假通过。缺flag在atomic_write层验证输出打开前拒绝，其他能力在CLI层验证固定错误与无路径回退；不将两层证据合并宣称全CLI缺flag兼容。14新增实例全部通过，总492项；strict仍9 MEDIUM，浏览器和真实执行另行验收。见 [本轮记录](plan.md#2026-11-26-1808-碰撞上限与能力缺失失败关闭回归)。

## 2026-11-26 17:08：先验证既有目录实现的替换失败路径

保留进入时已有dir_fd生产修改，本轮不重复实现。旧replace替身仅接受位置参数，生产新增关键字后可能由TypeError触发main的失败处理，掩盖未进入预期OSError注入的问题；现改为明确接受src_dir_fd/dst_dir_fd并断言调用一次。新增父目录切换后的替换失败两个实例，验证原目录清理、新目录同名文件保护和fd关闭。478项通过仅覆盖合成契约；其余dir_fd分支和新浏览器验收保留待办，strict仍9 MEDIUM。见 [本轮记录](plan.md#2026-11-26-1708-固定目录替换失败回归)。

## 2026-11-25 19:24：保留中断传播，只补资源所有权回归

输入包装处的KeyboardInterrupt/SystemExit继续原样传播，不为让CLI统一exit 1而吞掉中断；普通OSError/ValueError仍固定脱敏。新增4实例并给全部8个包装失败实例加输出写入守卫，生产无变更。476项通过仅覆盖合成契约，不声称真实信号、完整异步清理、可信绑定或目录竞态已验收；56源码仍9 MEDIUM，strict未通过。dir_fd实施维持独立增量，详见 [本轮记录](plan.md#2026-11-25-1924-输入包装中断资源释放回归)。

## 2026-11-25 10:39：独立验收已有资源释放修复，保留目录加固边界

将fdopen失败资源释放作为本轮完整验收切片：明确包装成功前原始descriptor仍由调用方负责，既有4项故障回归及整份472项通过。本轮没有新增产品/测试实现，证据绑定dirty源码指纹及HEAD，不能仅凭提交号复现。目录对象固定、输入别名保护仍按00:08设计待实现；本轮合成回归不替代浏览器、真实Docker/live或全部异步失败验收。54源码仍9 MEDIUM，strict阈值未满足，见 [本轮记录](plan.md#2026-11-25-1039-已有输入描述符修复独立验收)。

## 2026-11-25 00:08：固定目录对象，不承诺路径稳定或不可信目录安全

下一实现选同一输出父目录dir_fd完成创建/检查/替换/清理，避免父路径切换后操作另一个目录；成功语义为写入已打开目录对象，原路径可能已变化。保留可信符号链接祖先兼容性，输入身份与目标别名保护一起实现；能力缺失固定拒绝，不做路径回退。明确dir_fd不能固定目录内的临时名称，仍需可信写入者，反复inode检查不是原子防护。本轮仅设计与7项macOS原语验证，生产竞态未修复；468项现有投影测试通过，strict仍有9 MEDIUM。设计可修订，待实现验收清单见 [architecture](architecture.md#2026-11-25-0008-导出目录描述符设计尚未实现)，证据见 [plan](plan.md#2026-11-25-0008-导出目录描述符设计)。

## 2026-11-24 23:08：显式声明目录信任前提，不将路径检查误称竞态防护

补CLI/help与函数说明及5项特征测试，I/O行为未改。稳定祖先符号链接可接受，父目录切换则可能留下投影或在同名临时文件复用后返回0但发布错误内容；这些断言用于记录当前限制，将来加固时必须随新契约更新。当前只支持可信稳定目录，不据exit 0证明目录竞态安全；后续先定义目录描述符/身份语义与平台适用范围，不用重复lstat替代固定身份。468 passed/0 skipped，限定检查通过，53源码仍9 MEDIUM；不扩大真实执行门禁，见 [plan 23:08](plan.md#2026-11-24-2308-导出目录信任契约)。

## 2026-11-24 22:08：成功替换后释放临时路径清理责任

真实replace正常返回即消耗原临时文件，因此立即清空临时路径引用，finally不再unlink该名称。以最小修复消除成功后清理错误造成的失败返回，以及同名路径复用后的误删；保留替换前失败清理，不新增重试。4项确定性回归修复前全部失败，修复后整份463 passed/0 skipped；限定检查通过，53源码仍9 MEDIUM。输出目录/祖先信任、目录身份固定、替换前清理竞态与断电持久性保留独立设计；未扩大执行门禁，见 [plan 22:08](plan.md#2026-11-24-2208-导出成功后的临时路径释放)。

## 2026-11-24 21:08：清理失败不等于输出已恢复或临时文件已删除

为现有导出器补6项清理自身失败契约，保留固定脱敏错误和单次清理，不增加自动重试或清扫。前置写入/fsync/replace失败时旧输出保留，但unlink失败会留下临时投影；记录残留的实际内容与关闭描述符，不把exit 1当作无残留证明。生产无需为本组断言修改；459 passed/0 skipped，限定lint/JS/diff通过，53源码仍9 MEDIUM。成功replace后的清理异常、目录信任及真实持久性另审；不外推到工作台Store或真实执行门禁，见 [plan 21:08](plan.md#2026-11-24-2108-导出清理失败边界)。

## 2026-11-24 20:08：限定导出器替换前故障保证

在既有replace失败回归之外，补部分写入与临时文件fsync失败共4实例，分别检验已有/缺失输出、禁止replace、输入不变、临时文件清理及脱敏错误。现有实现已满足这些断言，因此只补测试、不改产品；不据此声称断电持久性、父目录同步、清理失败或竞态安全。453项投影/Node契约通过、0跳过，限定lint/JS/diff通过；53源码仍9 MEDIUM，strict未通过。浏览器及真实执行不在本轮范围，见 [plan 20:08](plan.md#2026-11-24-2008-导出替换前故障契约)。

## 2026-11-24 19:08：终态提交异常表示持久化未知

终态提交异常不触发第二次写failed，也不宣称磁盘未改变；底层replace/fsync顺序意味着异常可能发生于文件替换之后。选择进程内固定错误、宿主计数保留、状态视图failed+Store缓存状态+unknown标记，并禁止故障job后续交互。该切片不修改Store事务、不自动重试/重放、不扩大HTTP入口或执行权限。磁盘、调度与重启恢复保留独立问题。37项接收/故障契约及27项既有inbox/pump纯内存测试通过；限定Ruff/diff通过，当前源码仍9 MEDIUM，不能用下方历史strict通过替代本轮结论。证据见 [plan 19:08](plan.md#2026-11-24-1908-终态写入失败的进程内状态契约)。

## 2026-11-23 最新补充：分解契约对齐，不放宽验收

用户授权真实修复复验，覆盖下方较早“协同未通过”的状态。通过单次旧请求重放定位 schema 未枚举 predicate kind 与运行时白名单不一致；修复声明契约，而非接受未知谓词、注入隐藏答案或自动无限重试。错误码仅固定白名单，不公开模型原文。独立审查发现缺少顶层产物时旧文件可参与最终检查，因此增加竞标前精确产物匹配门禁及回归。

最终代码 live 1/1 passed：9 calls（1 分解+4竞标+4 worker），7210 tokens，18.418 s；两个 worker 子任务均通过，最终 report.md 为 items: 2。首次修复 live 同样通过（7273 tokens / 23.020 s），两个报告保留，不择优覆盖失败。完整测试 1395 passed / 4 Docker skipped；Ruff、strict 通过。只证明串行控制链可执行，不是多 Agent 性能收益证明，未提交/推送/合并。详细入口见 HANDBOOK 最新节。


> **2026-11-23 当前状态优先：** 本次新增 D48（见历史记录之后），覆盖此前 Docker 未执行/BLOCKED、
> 未做协同 live 及继续堆 UI 边界测试的指引；旧记录不删除。主代理复验 1393 passed / 45.97 s
> 含 4 项真实 Docker，Ruff、strict 通过，但仅限 host-only 固定脚本边界；不代表 Agent 接入 shell、
> 逃逸安全或 PR2 合并。一次协同 live 为 decomposeerror，bid=0、worker=0，协同顺序未通过，
> 不能自动再跑。当前优先分解失败的脱敏可观测性，修复后离线回归，再确认一次受控 live。
> UI 真实历史与独立 mock 分开，视觉未完成；未提交、push 或 merge。

> ADR-lite. One entry per judgement call. Append only — never rewrite history.
> Format: date · decision · reason · evidence · reversible?
> Mirrored as a summary table in `HANDBOOK.md` §3.6.
>
> 更正说明：D23/D24 的原始划分解释有误，以下保留决策编号并明确标注更正，由 D26 记录依据。
> 所有带日期的测试数量和运行数字均为历史记录，不代表当前 HEAD；远程 CI 应按具体 HEAD 的最新检查确认。
> D27 保留历史原文，但其中“不做前端”已被 D28 最新授权取代；不换 Python 框架及运行门禁顺序仍有效。
> D3 的 subprocess/目录隔离不构成 OS 安全边界，按 architecture §16/§18 的修订理解。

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

## 2026-11-19 最新授权与边界修订

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-19 | D28 | 取代 D27 中“不做前端”的限制：推进下一步，同时开展 UI 前端设计，主要设计手册同步开发；不换 Python / 原生 tool-call 框架 | 用户最新明确授权；只读展示可并行，不放宽运行安全和实验 gate | 用户指令；HANDBOOK §0.1–§0.4、architecture §18、plan 当前并行计划；不代表新增验收结果 | yes |

**实现目标与不变量。** 在 `ui/` 实现原生零依赖静态只读实验控制台，提供 overview、
task 筛选与详情、gates、design 四视图。浅色背景、深色文字、teal 重点，支持 accessible
focus、reduced motion 和 responsive 布局。`scripts/export_ui_report.py` 从 runner
schema 2 报告按嵌套字段白名单投影 `ui/report.json`；无执行/审批 HTTP API，无凭据、
转录或工具输出。Agent `.md` / `.txt` 产物限制不适用于静态展示文件。

导出接口约定：`python scripts/export_ui_report.py --report <report.json> --out ui/report.json --commit <SHA>`。
优先从 root 运行 `python -m http.server 8765 --bind 127.0.0.1 --directory ui`，仅 serve `ui/`。
如需联查文档源码，`python -m http.server 8765 --bind 127.0.0.1` 仅供开发本地临时预览
（入口 `/ui/`），不推荐托管项目 root。正式仅发布审核后的 `ui/`；相对文档链接是本地
源码入口，手册必须单独发布并配置链接，不扩大服务目录以求链接可用。

**证据范围。** `edf2508` 的 **19/45，231 calls，485,621 tokens，636.43 s** 仅为历史
开发基线，不标为当前 HEAD 新验收。PR2 Docker **BLOCKED：daemon unavailable**；
补 opt-in tests 不等于真实验收，mock/skip 也不解锁运行能力。multi-agent 仍默认关闭、串行，
live gate 未通过；memory 仍未实现且受前置 gate 约束。本次文档同步不读 `.env`、不提交，
不新增任何 pytest/live/Docker/CI 通过数；实现与实际验收后再同步六份主要文档。

## 2026-11-20 来源投影与验收状态

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D29 | UI schema 1 增加可选兼容的 source.token_source，新导出始终输出封闭枚举；缺失 unknown，不根据 backend 猜测；组合来源不宣称纯实测 | 导出器此前丢弃 runner 的 token_source，混淆 provider/reservation 与 synthetic 证据 | 基点 3633878 + dirty worktree；安全投影专项 238 passed，离线回归 1036 passed（显式排除真实 Docker）；详见 plan 当日记录 | yes |

本轮单次空配置查询确认 Linux Docker daemon 可用，取代 D28 当日 daemon unavailable 的
环境状态；获批准的本地 digest 镜像及完整执行门禁未确认，容器验收仍未执行/未通过。
浏览器自动化工具未就绪且不安装软件；Node 校验不是浏览器联合验收。
保留运行门禁、无额外 live 额度/凭据轮换确认不操作的约束，不自动提交或发布。

## 2026-11-20 数值未知语义与浏览器检查

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D30 | summary calls/known_tokens/elapsed_s 与 task calls/elapsed_s 源字段缺失或 null 时投影为 null；显式零保留，不跨字段补猜；UI schema 1 接受 nullable 数字并兼容旧数字 | 缺省零会把未提供遥测伪装成实际零测量；导出器、validator 与展示必须同时修改 | 基点 36338789f548dad8e514b3132ae8596dec7a2343 + dirty worktree；专项 259、排除 Docker 的离线全套 1057 passed；真实浏览器合成报告 14 项检查通过，详见 plan | yes |

本轮现成浏览器可执行，取代 D29 当时“未就绪”的环境状态；没有安装软件。
使用隔离会话、空配置、仅本机允许域名、固定静态资源及内存合成报告，未读取私有报告。
浏览器与本地服务已关闭。生成 1440×1000、390×844 截图，但未完成视觉审阅；
reduced-motion 仅验证媒体匹配。此结果不是完整视觉/无障碍审计，也不是模型或 Docker 验收。
直接缺失上述 UI schema 1 字段仍拒绝；repetition/crashed 缺省 0/false 暂不改变。
预算/协议投影与可信报告绑定未完成；所有运行 gate 保持原状，无提交、push、部署或 live。

## 2026-11-20 D31 任务元数据未知语义

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D31 | repetition/crashed 源字段缺失或 null 投影为 null；显式 0/false/true 保留；UI nullable 校验、标签、详情、可访问名称与独立崩溃未知筛选同步 | 缺失不证明首次重复或未崩溃；passed 独立且保持必填，不由未知 crashed 改写汇总 | 基点 3633878 + 未提交工作树；实际检查及边界见 plan D31 | yes |

旧数字/布尔投影继续接受，不能逆推出旧默认 0/false 是否来自缺失；直接缺少 UI 字段仍拒绝。
已崩溃筛选只匹配 true；通过/失败保留原 passed 与显式 true 覆盖语义，null 用附加标签明确呈现。
18:08 轮次补验收：保留既有 D31 源码，专项 270 passed、离线全套 1068 passed（真实 Docker
显式排除）；Ruff、JS 语法、strict robustness、diff 检查通过。合成报告真实浏览器 27 项通过，
含 D31 新增 13 项元数据断言；浏览器与服务已关闭。首轮脚本比较修正及证据见 plan D31。
预算/协议、可信绑定、完整视觉/无障碍和真实 Docker 门禁均不因本增量完成而视为通过。

## 2026-11-20 D32 预算配置快照

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D32 | budget 按八字段白名单投影，缺失/null 保留未知，UI 只读展示；不补默认预算或推断 gate | 配置声明、执行有效性与审批是不同证据，缺失不能当零/关闭 | 基点 3633878 + dirty；实际验收见 plan D32 | yes |

六个计数为 max_turns/max_calls/max_tokens/max_repairs/max_output_tokens/stall_limit；
另有 feedback_mode（plain/structured）和 multi_agent（布尔）。只校验安全表示，不校验 runner
限制或声称配置有效；未知嵌套字段不导出。源 budget/字段缺失或 null 输出完整 nullable 对象；
旧 UI 投影整体缺 budget/null 兼容，若为对象则必须齐全，缺字段拒绝，避免把投影损坏当旧格式。
显式零/false 保留；多 Agent=true 不代表已获审批。未导出时间预算，不能证明同预算比较。
评测协议、可信绑定与完整视觉/无障碍审计仍待补；运行门禁与凭据/live 授权限制不变。
本轮专项 357、离线全套 1155 passed（显式排除真实 Docker），Ruff/JS/strict/diff 通过；
真实浏览器合成预算报告 16 项通过，浏览器/服务关闭。源码指纹与验收记录一致，截图未完成
视觉审阅；上述是 dirty 工作树离线/UI 证据，不是 Docker/live 门禁通过，完整结果见 plan D32。

## 2026-11-20 D33 评测协议声明快照

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D33 | evaluation_protocol 仅投影八字段声明，未知保留，source split 冲突拒绝；只读展示不认证协议 | 避免自由文本/文件信息泄露、默认值补猜及独立 holdout/门禁误读 | 3633878 + dirty；本轮实际验收见 plan D33 | yes |

白名单为 schema_version=2、strategy=within_family_stratified、split、split_task_count 和
 task_disjoint/family_disjoint/template_disjoint/all_splits_nonempty 四布尔。类型严格，计数为安全
非负整数；缺失/null 输出未知，显式0/false保留；任务数不等同重复运行实例数。
旧 UI 整体缺协议/null 兼容，提供对象须八字段齐全。排除 manifest 名称/哈希、seed、warnings、
覆盖明细和 heldout 策略标签，不读取 manifest 或验证任务绑定；公开开发池重划不是独立 holdout。
不改 runner/执行器，不添加审批/执行接口，不解锁 Docker/live/multi-agent/memory。
本轮专项 397、离线全套 1195 passed（显式排除真实 Docker）；Ruff/JS/strict/diff 通过。
真实浏览器合成协议报告 21 项通过，浏览器/服务关闭，五项源码指纹收尾一致；截图未完成
视觉审阅。上述仅为 dirty 工作树离线/UI 证据，实际命令及边界见 plan D33。

## 2026-11-20 D34 响应式导航按布局轴处理方向键

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D34 | ≤700px 仅左右键切换 tab，>700px 仅上下键；Home/End、循环与焦点保留 | 避免水平导航吞掉上下滚动键，使键盘行为与 aria-orientation 一致 | 3633878 + dirty；实际验收见 plan D34 | yes |

原处理器同时接管四个方向键，导致窄屏上下键切换视图且阻止默认滚动。改为按响应式方向
计算目标；非布局轴键不拦截。新增持久化双方向 Node 回归，真实浏览器另验焦点和断点切换。
无 schema/导出器/执行器变更，无新依赖，不解锁运行门禁。完整视觉/WCAG 审计不在本增量结论内。
D34专项399、离线全套1197 passed（显式排除真实Docker），Ruff/JS/strict/diff通过；真实浏览器
最终53项通过，浏览器/服务关闭，源码指纹一致。首次fixture缺时间和动效时序失败均保留。
预设reduce场景通过；动态切换立即取消已有过渡仍待修复，截图视觉审阅未完成；详见plan D34。

## 2026-11-20 D35 动态 reduced-motion 取消已有过渡

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D35 | reduce 媒体下显式设置 button/a 的 transition:none | 仅移除 no-preference 时长规则可能保留已启动 CSS 过渡；需同时移除过渡属性 | 3633878 + dirty；实际结果见 plan D35 | yes |

仅改 CSS 和一个持久化静态守卫；不增加 JS 监听器、依赖或新接口，不改 exporter/schema。
真实浏览器动态验收先暂停实际 CSSTransition 并归零，再切换媒体后检查 idle；防止等待 150ms
自然结束产生假阳性。静态守卫本身不证明级联；暂停探针覆盖一个导航按钮，不声称所有动画、
真机、屏幕阅读器或完整 WCAG 已验收。D34 历史失败保留，不改写成通过。
本轮专项400、离线全套1198 passed（排除真实Docker）；Ruff/JS/strict/diff通过；真实Chromium
35项通过，浏览器/服务关闭、源码指纹一致。截图视觉审阅仍未完成；具体边界见plan D35。

## 2026-11-20 D36 小字对比度修复

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-20 | D36 | muted 改为 #5c6b80，accent 改为 #076e65；导航编号 opacity=1 | 旧中性标签 4.2302:1、窄屏提示 4.1927:1、选中导航 4.3631:1，低于正常文本 4.5:1 目标 | 3633878 + dirty；实际验收见 plan D36 | yes |

保留浅色/teal 风格，只改 CSS 配色和设计视图的令牌文字；不改 JS、schema、导出器或执行器。
14 个实际配色组合回归和一个透明度守卫先在旧样式得到 7 failed / 8 passed，再修复；
真实浏览器读取指定元素的计算样式，包含背景祖先解析和旧配色负对照。仅接受不透明纯色，
遇到透明度合成、图片/渐变或 filter 等不支持形式直接失败，不用猜测背景制造通过。
此增量不宣称全部状态、非文本对比度、完整 WCAG、截图视觉审阅或运行门禁通过。

11-21 收尾保留首次 50 项后失败记录：390px 任务按钮中心在视口外，不能算通过。
验收副本增加实际滚动、完整视口边界与中心命中检查，再由真实浏览器点击；不改产品代码、
不以强制点击或 DOM click 规避失败。首试63项后发现负对照误选warning样本；在独立副本中
临时设neutral并恢复，最终真实Chromium70项通过、服务/浏览器关闭、源码指纹一致。
专项415/离线全套1213本轮重跑通过（排除Docker）；详见plan D36收尾节，不另建产品决策。

## 2026-11-21 D37 详情焦点外框滚动留白

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D37 | 详情标题8px scroll-margin，focus后nearest/instant滚动 | 701×844真实键盘操作时标题本体可见但外框超出视口约7px；单独focus不足 | 3633878 + dirty；首试和修正探针均复现，实际复验见plan D37 | yes |

只改app.js局部聚焦逻辑、CSS和一个结构守卫，不增加执行接口或依赖，不改导出器/schema。
验收脚本修正原先两个文档链接却循环三次的目标误标，增加加载有界等待与根client尺寸检查；
旧证据保留，不把旧失败改写为通过。浏览器脚本不替页面聚焦/滚动，避免掩盖产品缺陷。
九点命中/几何只是专项检查，不宣称完整WCAG、截图视觉审阅、跨引擎或运行门禁通过。

## 2026-11-21 D38 反向键盘精确停靠点与分层焦点验收

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D38 | 反向键盘每步断言精确目标；大tabpanel单列焦点样式/可见交集检查 | 不用搜索循环掩盖遗漏的tab stop，也不以超过视口的面板整框要求制造假失败 | 3633878 + dirty；首试25项后脚本断言失败，verified真实Chromium304项通过，见plan D38 | yes |

仅改独立验收脚本与六份文档；未改UI、导出器、pytest测试或执行器。首试遗漏.table-scroll及
可聚焦tabpanel，保留失败证据，另建verified副本补齐；不删除产品tabindex来迎合测试。
普通控件维持外框几何和九点命中检查，tabpanel限定为focus-visible/outline/可见交集。
验收不调用focus/scrollIntoView代替产品；五视口真实Shift+Tab与反向布局轴导航不等于完整
无障碍、横滚两端、截图视觉审阅或模型/隔离验收，不改变运行门禁。

## 2026-11-21 D39 横向滚动端点的真实键盘验收

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D39 | 用真实方向键到达表格两端，并从右端Tab揭示首列任务；不以设置scrollLeft代替交互 | 验证实际滚动、列可见性及离开滚动容器的焦点恢复，避免仅有overflow样式即宣称通过 | 3633878 + dirty；独立复验真实Chromium58项通过，实际结果见plan D39 | yes |

不改产品源码或执行器。溢出按fixture与响应式布局逐视口明确断言，不假定随视口宽度单调变化：
1440/700px无需横滚，701/390/320px要求实际溢出；700px切换顶部导航，释放侧栏宽度。
首试错误使用width<1000分类，24项后失败；保留证据，仅在独立verified副本修正预期，不静默跳过。
有界按键与稳定采样等待只观测浏览器滚动，不调用focus/scrollIntoView/scrollLeft写入辅助通过。
焦点样式、视口外框和横向容器裁剪属于限定几何检查，不等于遮挡、完整WCAG或视觉审阅。
固定服务的404只证明验收服务路由拒绝；门禁DOM抽样只检查指定控件，不替代源码/API安全审查。

## 2026-11-21 D40 导入门禁声明拒绝与独立信任警告

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D40 | UI拒绝门禁passed声明，Commit未核验警告固定在HTML、不依赖报告备注 | 导出器固定状态不能保证直接输入的投影可信；备注可被替换，不能承载唯一安全警告 | 3633878 + dirty；新增13实例先红后绿，429/1227 passed，真实Chromium34项，见plan D40 | yes |

`gateLabels` 仅保留pending/blocked，复用现有校验和失败关闭路径；整份无效报告拒绝显示，
任务自身passed不变。固定警告指出操作者声明、未核验绑定和不能解锁门禁；备注作为不可信文本。
不新增执行/审批HTTP接口，不更换框架，不改exporter/schema版本或执行器。
此决策只防止指定展示误导：不验证签名、来源、工作树、报告真实性；门禁自由文本仍可被修改，
不将本地指纹当作可信绑定。未来需另行设计可信验收渠道，不能简单重新开放导入passed。

## 2026-11-21 D41 门禁清单完整性

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D41 | UI只接受四个固定门禁ID各一次，完整清单允许重排；不补造缺失项 | 仅拒绝passed不能阻止空清单、遗漏或重复项隐藏阻断信息 | 3633878 + dirty；新增8实例先红6失败/2通过，最终结果见plan D41 | yes |

四ID为baseline/docker/multi-agent/memory；长度四、封闭ID集合和去重共同校验。
未知/额外ID与重复项使整份报告失败关闭。exporter/schema、任务passed及执行器不变；
D40状态限制与固定警告保留。门禁标题和详情仍是不可信文本，本轮不证明真实性或可信绑定。
没有新增API、依赖、框架或运行能力；合成报告的浏览器检查不充当隔离或live验收。

## 2026-11-21 D42 来源绑定分层契约（仅设计）

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D42 | 分离操作者声明、本地字节一致性与受信来源；先独立CLI，再审查外部信任根 | 可一起替换的报告/SHA/sidecar不能建立真实性；静态UI不是信任根 | architecture §18.3.1为设计；本轮既有链路复验见plan D42，不是新绑定能力验收 | yes |

第一版拟仅接受实际执行自不可变干净快照的证据；dirty工作树保留但标unbound，局部指纹不能
替代全量输入覆盖。sidecar默认私有，绑定report、投影、源码、依赖、任务与安全配置；签名
封装和受信身份策略另行评审，当前不生成/读取密钥。来源可信不等于gate通过；D40/D41保持。
新验证器、sidecar及信任渠道均未实现；runner/exporter/UI/schema/执行器本轮不变。

## 2026-11-21 D43 合成本地一致性实验切片收尾

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D43 | 保留已有合成bundle CLI并独立验收，不升级为生产sidecar/可信绑定 | 摘要一致性可独立测试，但不能证明执行、源码或真实性 | scripts/verify_local_bundle.py、tests/test_local_consistency.py；本轮实际结果见plan D43 | yes |

固定合成根目录/四成员、外部run/commit预期、大小/hash及descriptor/no-follow检查；输出始终
trusted_origin=false/source_binding=unbound。不透明payload不验证报告/投影语义，根/文件复核
不是原子快照；联合重写可以一致但不可信，外部run不匹配拒绝不等于完整防重放。
本轮不改上述已有源码或UI/exporter/执行器，只做独立收尾验收与六文档同步；保持dirty且不提交。
生产D42矩阵、受信启动器/签名渠道、Docker/live/轮换门禁与完整视觉/无障碍仍待完成。

## 2026-11-21 D44 合成一致性CLI重复参数拒绝

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D44 | root/run/commit三个CLI参数各一次，同值重复也拒绝 | 禁止末值静默覆盖先前预期，避免命令记录与实际校验参数歧义 | 新增12回归先红后绿，包含真实子进程；实际验收见plan D44 | yes |

自定义argparse Action在打开合成目录之前拒绝重复，固定invalid JSON/退出1，不回显路径或参数；
空格和等号语法均覆盖。只修改verify_local_bundle.py及对应测试，不修改UI/exporter/schema/执行器。
永久trusted_origin=false/source_binding=unbound及D40/D41门禁不变，既有dirty改动保留且未提交。
浏览器40项为本轮重新执行既有合成UI矩阵，不是CLI/UI集成、可信绑定或运行门禁通过。

## 2026-11-21 D45 合成一致性CLI描述符所有权回归

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D45 | 用真实FD所有权与EBADF断言验证指定退出路径；只加测试，不改CLI | 既有拒绝断言不能单独证明资源释放；未发现泄漏不应虚报修复 | 新增13实例首次通过；实际结果见plan D45 | yes |

故障注入覆盖目录遍历、成员打开/读取/fstat、最终路径复核和根重开，另测解析/摘要拒绝、正常与
无sidecar退出、两处KeyboardInterrupt及成员关闭后报错。断言中断传播、普通诊断脱敏和FD释放。
关闭报错模拟明确限定为已完成关闭后抛错，不代表平台close/EINTR全部语义；保留已有父目录
关闭失败回归。只修改test_local_consistency.py及六文档，不改UI/exporter/CLI/schema/执行器。
本轮不启动浏览器，不引用D44的40项作为当前实测；永久unbound及所有运行门禁保持。

## 2026-11-21 D46 指定重排与文字对比度切片

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D46 | 用真实Chromium的320/390/1440视口做独立重排、指定文本计算对比度和详情焦点几何检查；不预设产品缺陷 | 既有大矩阵不替代窄屏与实际样式证据，截图文件不等于视觉审阅 | 本轮结果及中断记录见plan D46、runs/ui-reflow-20261121-1208/ | yes |

合成报告不代表模型效果；指定文本门槛与几何检查不构成完整WCAG、真机、跨引擎、实际浏览器
缩放或屏幕阅读器验收。初次任务点击因视口外被自动化工具拒绝，改为聚焦加Enter；不算UI修复。
保留原有工作树，不改产品源码/测试或运行gate；来源仍unbound，不启动Docker/live/凭据操作。

## 2026-11-21 D47 文本间距独立验收

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-21 | D47 | 单列1.5/2/.12/.16文本间距覆盖、HTML范围裁剪和指定交互验收；先审阅探针，不预设产品修复 | 避免重复D46矩阵或把截图生成当视觉进展 | plan D47、runs/ui-spacing-20261121-1308-verified/ | yes |

保留首轮脚本/证据，独立verified副本补嵌套文本、非空样本、client裁剪边界、详情态断言与
HTTP清理；这些属于验收工具改进，不是产品缺陷修复。明确排除SVG/native控件字形、遮挡、
clip-path、截图视觉审阅、实际缩放和完整无障碍。不增加运行接口，不改变永久unbound或门禁。

## 2026-11-23 D48 真实 Docker 复验、协同失败与下一步优先级

| date | id | decision | reason | evidence | reversible? |
|---|---|---|---|---|---|
| 2026-11-23 | D48 | 用真实 Docker 复验覆盖历史未执行阻塞，但仅承认 host-only 固定脚本边界；记录单次协同分解失败，优先脱敏可观测性与离线修复，禁止自动再跑 live 或循环堆 UI 边界测试 | 局部隔离脚本通过不等于 Agent shell/逃逸安全；独立模拟不等于 orchestrator 实现，未崩溃不等于协同成功 | 用户提供的主代理复验 1393 passed / 45.97 s（含真实 Docker 4 项）、Ruff/strict 通过；单次 live 与浏览器检查摘要见下文及 plan 同日记录 | yes，需新证据与授权 |

**Docker 证据与修正。** 官方 Alpine 3.22 固定 digest 为
`sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f`。
真实初测 **3 passed / 1 failed**，旧 probe 误报 DOWN 状态的 fallback tunnels；初测失败保留。
修正为**精确名称与类型白名单、DOWN 且无地址、全路由表拒绝外部路由**，配套 **60 项纯解析回归**。
主代理复验 **1393 passed，45.97 s**，其中包含真实 Docker **4 项**，Ruff、strict 通过。
结论仅限 **host-only 固定脚本边界**，不代表 Agent 已接 shell、已证明逃逸安全或 PR2 已合并。

**单次 live 负结果。** HKGAI endpoint/model 匹配现有受保护配置，对新任务
`bench/tasks/collaboration_demo/01_count.md` 调用一次，结果为 **calls=1、tokens=920、
time=4.131 s、crashed=false、decomposeerror、bid=0、worker=0**。
协同顺序未验收通过，不能以未崩溃或模型已响应推导协同成功；**不能自动再跑**。
原报告 `runs/collaboration-20261123/live.json` 保持私有，不暴露转录。

**展示边界与命名。** 用户确认 **EvoMath 就是 EVO-MAS**。
`outputs/console/preview.html` 展示真实历史 **19/45**，不是本次协同结果。
`outputs/collaboration-mock.html` 为独立的 **Planner → Solver → Reviewer → Finalizer** 模拟，
含一次回退；参考 AutoGen Studio 交互与 CrewAI sequential，不代表当前 orchestrator 实现或框架迁移。
浏览器实测 UI 筛选/详情、mock 三情景通过；**视觉审阅未完成**。

**优先级与授权。** 下一步先补分解失败的脱敏可观测性，修复后离线回归，通过并确认授权/预算后
再进行一次受控 live；不自动重试，不继续循环堆 UI 边界测试。未提交、push 或 merge。
本次只同步 `docs/HANDBOOK.md`、`docs/plan.md`、`docs/decisions.md`，不读 `.env` 或原始日志，
不写密钥、不改其他文件，不执行新测试或模型调用；上述实测是用户提供的已有事实，不冒充本轮重跑。
历史记录全部保留，D48 仅覆盖冲突的状态与行动优先级，不解除其他门禁。

## D49 — 新 platform MVP 与旧实验路线分开记录（2026-11-23）

> 历史范围：本条记录较早 CLI/platform 版本；“不自动调度”和尚无 automation 的状态仅适用于
> 当时实现。当前可选调度、功能工作台、automation 和评测入口由 D50 补充，不改写本条实测数字。

**实现决策。** 新 `mas.chat` → `CollaborationSession` 是同步、有界的四角色运行时：
coordinator / researcher / coder / reviewer 权限不同，各有独立 transcript、workspace、JSON
记忆；递归 `delegate`、`finish.files` 显式交接和共享 `Budget` 已实现。`message` 与人类群消息
仅 `queued`，不自动调度；HITL 仅同进程同一实例 `resume(answer)`，不支持重启恢复。
完整操作说明见 [MVP.md](MVP.md)，运行时契约见 [architecture.md §19](architecture.md#19-协作-mvpplatform-运行时2026-11-23)。

**历史范围。** 旧 `bench.runner` → `mas/orchestrator.py` 的串行 Contract-Net、默认关闭的
`--multi-agent` 和同预算收益 gate 保留。旧“memory 未实现”、SQLite 计划和 HITL 8 秒降级不能
覆盖新 MVP 当前实现；新功能可用也不代表旧发布/效果 gate 已过。D48 及更早失败不改写，后续旧
分解修复复验仍以主手册和计划中的对应记录为准。

**实证边界。** 首轮 `TURN_LIMIT` 失败保留；会话根 `outputs/mvp-live-retest-summary.json`
已有 HKGAI 复验为 **19 calls、85789 tokens、162.59 秒、3 个专家 candidate**，文本 smoke 通过。
`verification_scope=smoke`，不是官方评测、完整任务验收或多 Agent 增益；该次 Python/Git
均为 `unavailable`，没有执行 Python/Git。candidate、reviewer 意见和工具成功不能充当独立验收。

**Python 后端证据补记（13:08）。** 已有独立宿主获批执行记录见 [MVP §6](MVP.md#6-python宿主预拉-digest-镜像逐次人审)。
本轮核对既有安全摘要 `outputs/mvp-python-verification.json`：两输入哈希、固定镜像、
`both tests passed`、退出码 0、`stop_reason=exited`；MVP 记录同目录导入通过。
仅同步文档，不是本轮容器复验，不修改文本 smoke 的 unavailable 历史，不证明完整协作执行链，
也不延续单次审批到未来运行。

**尚未证明的能力。** JSON 记忆已实现，但没有性能提升证据；smoke 和未验证候选不写为任务
成功。Git backend 存在但未真实 push。
automation（原误称已纠正）/S-tier 当时未配置。该历史轮次仅同步七份文档，不执行网络、commit/push，不填写新 pytest 数量。

## D50 — 可选调度、功能工作台与开发评测的证据边界（2026-11-23）

> 本节保留当时实现及 checks 补记历史。下文“automation 暂不支持 checks”为当时状态，
> 已由 D51 的可选 checks 契约取代；已结束 job 不接受原 session 消息的限制仍在，
> 当前另有 D51 所述独立 followup，不恢复原 session。

**调度契约。** `CollaborationSession` 默认 `auto_dispatch=False`；可显式开启按消息 ID 去重的
FIFO 有界调度，`run_group(goal, recipients)` 启动显式列出的角色并开启调度，不隐式加入 coordinator
或广播，human 只收件。`queued` 不是回复或成功。CLI 群消息仍只入队；Web 已使用 `run_group`。
同一 session 只能在创建线程串行调用，多个 Web job 并发不代表会话内角色并行。底层续聊沿用预算
和截止时间；网页不支持已结束 job 发消息，消息也不能充当人工回答或工具批准。

**验收契约。** 新增独立 `subtask_verifier(agent, goal, workspace, candidate)`，每个完成 frame
（含顶层）都会调用；最终 `verifier()` 独立存在。hook 返回的 checks 为非空字典列表且 passed
为严格 bool；无对应检查的 frame hook 可返回 `None`，保持 unverified，空列表不是合法返回值。
子任务完成率以独立通过数除以已启动及待调度子任务数，无 hook 或零分母为 None，不把候选计为成功。
此前网页尚未接入两类 verifier、只能展示候选完成的记录保留为接入前历史状态。

**Web checks 契约补记。** 当前 `POST /api/jobs` 接受可选 `checks`，最多 16 项，每项严格包含
`agent/path/contains`，与平台 hook 返回值契约不同。宿主按角色检查完成 frame 明确提交的
`finish.artifact/files`；最终按完成事件顺序取指定角色最后已完成 frame 的提交清单，安全读取
完整文件 bytes 后做大小写敏感 UTF-8 字面子串检查。工作区中未提交文件或其他角色同名文件不算
交付；全部配置通过才为 `passed=true / verification=verified`，拒绝为
`passed=false / verification=rejected / status=failed`，已有失败 frame 不被后续通过覆盖。
省略或空 checks 仍为候选完成、`passed=false / verification=unverified`。配置检查的
`verification_scope=smoke`，即使通过也不写任务成功记忆，不证明语义质量或官方成绩。
reviewer 意见与工具 ok 不代替独立验收；完整请求限制见 [MVP §9](MVP.md#9-本地功能工作台与-automation)。

**记忆契约。** 同 root/agent 的初始化、读取及完整读改写由稳定独立锁文件跨线程/进程串行化，
JSON 临时写入、fsync、原子替换并同步目录；依赖受信目录树及路径/文件身份校验。成功经验只在
task 范围和已完成会话中依据独立 frame 或顶层验收保存，smoke 与未验证候选不记为任务成功。
MemoryStore 的 verified 来自调用方，锁与持久化不证明内容真实或性能提升。

**功能工作台与 automation。** `mas.web` + `ui/app` 已接入任务、角色消息、人工问答/审批和候选
产物纯文本预览。旧 `ui/` 根目录仍是只读实验控制台，历史“无执行 API”及浏览器证据只适用于它。
automation 是真实间隔定时任务，支持启停和手动运行；暂停不取消已排队任务。每 tick 至多触发一次，
忙碌/队列满跳过，错过周期不补跑；重启将活跃 job 标为 interrupted，并从当前时间重算下一次触发，
不恢复会话/审批、不重放旧任务。automation 暂不支持 checks，创建/更新 API 字段不变，
自动及手动触发的 job 均保存 `checks=[]`。

从项目根、已安装依赖的 Python 3.11+ 环境执行
`python -m mas.web --root runs/web-local --port 8873`；本机可用
`/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`。当前真实实例记录为
`runs/web-live-20261123-b`、端口 `8873`，本轮未重新验证；凭据示例仅用 `/absolute/path/.env`。

**开发评测。** `bench.platform_eval` 提供 single/multi/memory 三模式，每任务同预算上限，训练
成本单列。fake 直接使用 checks 构造答案，标为 synthetic，仅验证 harness。最终 contains 检查
只覆盖提交的平面 Markdown 文件中的大小写敏感字面子串，不证明语义质量、代码正确性或官方成绩。
memory 的每个 eval 独立复制训练记忆，不回写 train-memory，也不累计其他 eval 经验；无训练
标 memory-untrained，训练尝试不等于效果提升。接口存在不表示已完成同预算收益或记忆消融。

**此前同步轮次的证据与范围（历史）。** 当时仅核对实现并更新 README、MVP、HANDBOOK、
architecture、plan、decisions 六份文档，保留 D49 及更早失败、通过数字和适用版本。该轮次
未新增硬编码测试数量或 live 指标，留待主代理据实际输出补充；未执行真实 Git push、模型评测、
Docker 或 commit/push，不声称记忆性能提升或官方评测已完成。

**本次 checks 文档补记。** 仅修订 README、architecture、HANDBOOK、plan、decisions 五份文档，
按用户提供的已有记录补充真实网页消息调度与独立检查：**2/2，5 calls、14418 tokens、17.002 秒**。
这是非官方 smoke，不证明多 Agent 增益；本次未重跑、未改代码、不 commit/push。较早 CLI 的
`TURN_LIMIT` 失败及 19 calls / 85789 tokens / 162.59 秒复验仍保留为独立历史记录。
操作入口见 [MVP §9–§10](MVP.md#9-本地功能工作台与-automation)。

## D51 — automation checks 与独立后续任务（2026-11-23）

**automation 配置与触发。** `POST /api/automations` 在原必填
`name/goal/recipients/interval_seconds/enabled` 外接受可选 `checks`，默认 `[]`，复用 job checks
的字段校验、最多 16 项及字面匹配 smoke 边界。`create()` 深拷贝输入；旧 version-1 automation/job
记录加载时补缺失的 `checks=[]`。手动触发和 tick 都把已保存的 checks 传入 `_enqueue()` 深拷贝，
各 job 的嵌套配置不与 automation 或其他 job 共享引用。
`POST /api/automations/{id}` 启停仍严格仅接受 `enabled`，不编辑 checks；手动运行
`POST /api/automations/{id}/run` 仍仅接受 `{}`。这取代 D50 中 automation 尚无 checks 的历史限制。

**followup 是新任务。** `POST /api/jobs/{id}/followup` 严格接收 `text/recipients`，text 非空白、
无 NUL、最多 4096 字符，recipients 为 1–4 个不重复的固定角色。服务未停止、源记录为
`completed/failed`、同进程 `jobs` 仍持有源上下文且源 ID 已退出 `running` 时才允许；终态写入
但 worker 未退出仍不满足条件。成功返回 `201 {"id":"…"}`，源不存在为 `404 NOT_FOUND`，
资格不符为 `409 FOLLOWUP_UNAVAILABLE`。已结束 job 的 `/message` 仍不可用。

**历史上下文有界且不可信。** 仅取所选角色最后已完成 frame candidate 明确提交的 `artifact/files`，
按角色去重路径并安全读取平面 `.md/.txt/.py` UTF-8 文本；不枚举工作区或读取未提交文件。
源目标最多 1000 字符、每文件最多 2000 字符、最多 12 个文件条目；缺失、不可读、截断或省略
明确标记。`json.dumps(..., ensure_ascii=False)` 后的历史 JSON 总长度最多 6000 字符，
包含元数据与转义开销，超限继续缩短最长摘录。历史指令、验收结论和授权均不生效。

**隔离与恢复边界。** followup 经 `submit()` 新建 job/session、预算和工作区，不恢复原 session、
复制旧工作区或继承旧 checks/审批；checks 默认 `[]`，验收和审批须重新进行。仅沿用源记录的
`memory_enabled` 请求标志，仍受服务 `no_memory` 限制。提交清单、文件工具映射等源上下文仅在
进程内，重启丢失；队列配置和历史持久化不构成 followup 上下文恢复。

**前端与证据。** `ui/app` 根据 `can_followup` 显示“创建后续任务”、限制输入为 4096 字符，成功后
选择新 job 并保留源记录；新建 automation 已支持 checks JSON 输入，卡片展示检查数量。
本轮仅依据 `mas/automation.py`、`mas/web.py` 与前端实现同步六份指定文档，不改代码、不 commit，
未新增 live 或浏览器实测结果。D50 的网页 smoke 2/2、5 calls、14418 tokens、17.002 秒，以及 D49
和更早失败/通过记录均保留原适用范围，不能作为这两项能力的新 live 证据。
完整接口说明见 [MVP §9](MVP.md#9-本地功能工作台与-automation)。

## 2026-11-24 03:08 — 同步 deadline 不记作硬超时证明

本轮只审查 HumanInbox/pump/完成后排空链路，生产及仓库测试不变。五项独立纯内存特征测试通过：超时或已有答案仍先 pump，close/deadline 不能抢占阻塞 pump，异常可清理 pending。默认 session 的逐消息 deadline 检查提供协作式预算边界，不消除锁/fsync 延迟；64 条队列容量和 max_dispatches 均不是所有消息的单批上限。因此不豁免 R7、不把现状特征测试记作缺陷修复，也不以历史 strict 数量作为当前检查结果。下一步优先 pump 前状态检查、有限批次和停止检查；硬性抢占需独立设计。扩展 Ruff 的 bus.py 九项问题单独记账，不随审查改变异常契约。详见 plan 03:08。

## 2026-11-24 05:08 — 回调前检查终态，不承诺硬抢占

在 HumanInbox.ask 的每轮 pump 前检查关闭、deadline 和答案，并保留锁外回调及后置检查；避免已可观察终态启动额外回调，不通过持锁执行 pump 阻塞回答/关闭。11 项纯内存回归从 6 失败/5 通过变为全通过，限定 lint/diff 通过；检查释放锁到回调间竞态及阻塞回调仍存在。消息批量上限和硬超时单独推进，不因此豁免 R7；当前源码扫描 9 MEDIUM，strict 未通过，完整 CLI/浏览器/真实执行未验收。证据见 [plan 05:08](plan.md#2026-11-24-0508-humaninbox-回调前终态检查)。

## Open decisions

O1–O3 保留旧阶段门禁含义：O1 置信阈值不是当前 MVP 的 HITL 实现，O2/O3 的发布及效果决策
不表示 platform 的四角色或 JSON 记忆尚未实现。

| id | pending decision | blocking | due |
|---|---|---|---|
| O1 | τ_high / τ_low initial values for the HITL confidence gate | Phase 5 | P5 |
| O2 | Whether multi-agent ships by default | Phase 3 gate result (B1 vs B0) | P3 |
| O3 | Whether memory ships | Phase 4 ablation result | P4 |
| ~~O4~~ | ~~Repo name~~ | **closed** — keep `evo-mas` | — |
| O5 | Second member's name and GitHub handle | commit-history evidence | W2 |
| O6 | D42受信启动器、标准签名封装、信任根保管/撤销及新鲜性策略 | trusted_origin实现；不阻塞纯本地一致性CLI设计，不解锁运行gate | 后阶段审查 |

### 2026-11-23 20:08 验收补记（无新增架构决策）

仅补 `tests/test_ui_report.py` 导入分组空行，先复现 I001，再以独立快照验证：437 passed / 0 skipped，定向 Ruff E4/E7/E9/F/I 及 JS 语法通过。7 个源文件哈希稳定，基点 3633878 + dirty，未提交。保持旧只读控制台与新功能工作台的证据分离，不为本轮开放执行/审批 HTTP；合成回归不解锁 Docker/live、同预算对照或记忆消融。浏览器联合验收和全套/strict 本轮未执行，详见 plan 20:08 记录。

### 2026-11-24 01:08 循环终止性补记（不豁免 R7）

仅补历史上下文纯内存投影测试及上界证明，不改生产逻辑或规则。默认平台的已校验角色/提交清单与 ASCII 路径保证空文本元数据低于 6000 字符；文本势函数至多 142，每次减半下降 1，最多 143 次序列化。9 passed / 97 deselected / 0 skipped，限定 Ruff/diff 通过；50 源文件仍 8 MEDIUM，strict 代码阈值阻断 8 项，非完整 hygiene/strict CLI。证明不包含文件 I/O 时间、任意自定义 session_factory 非法输出、HumanInbox pump 或持续消息入队循环；不据此删除告警、开放 HTTP 或解锁执行门禁。详见 plan 2026-11-24 01:08。

### 2026-11-24 00:08 R8 负例契约补记

保留五处 R8 告警和原始负例，不以排除整个 tests 目录或字符串拼接降低扫描数量。先增强绝对路径与 Git remote 拒绝测试，证明所选入口在文件打开/后端调用前拒绝，定向 210 passed / 0 skipped，限定 Ruff/diff 通过。生产代码及规则不变；50 源文件仍 8 MEDIUM，普通/strict 代码阈值 0/8，完整 hygiene/strict CLI 未运行。manifest 与错误脱敏只补静态审阅，不能将本轮证据扩大为动态数据流证明或真实执行验收；精确规则作用域和 Web 循环上界仍待完成。详见 plan 2026-11-24 00:08。

### 2026-11-23 23:08 测试边界补记（不放宽规则）

固定 bootstrap 离线测试改为完整快照字节、argv 与 AST 契约，移除宿主执行快照脚本的路径；fake 的成功返回明确属于 synthetic-contract。原两种文件名覆盖保留，路径拒绝/脱敏负例和生产执行器不变。定向 187 passed / 0 skipped，限定 Ruff/diff 通过；50 源码扫描 R3 HIGH 消除，剩 8 MEDIUM，普通/strict 代码阈值阻断 0/8，非完整 hygiene/strict CLI。运行语义覆盖收敛到单独获批容器验收，本轮未新增或运行该集成测试；不将 AST 或 fake 成功解释为实际 import、`__main__`、argv 或 `-B` 行为证明。基点 3633878 + dirty 未提交，详见 plan 23:08。

### 2026-11-23 22:08 静态审查补记（不新增豁免）

仅调用源码规则扫描，50 个 Python 文件指纹稳定；当前 1 HIGH / 8 MEDIUM，普通/strict 代码阈值分别阻断 1/9。未运行完整 hygiene/strict CLI。固定 bootstrap 测试存在真实宿主 exec，五项绝对路径命中为拒绝/脱敏负例，三项 Web 循环有退出逻辑但终止性仍需逐项验证。保留负例和规则，不通过删除测试、字符串拼接或全局排除 tests 获得绿灯。产品/测试/规则不变，限定 Ruff/旧 UI JS/diff 通过；后续先拆分纯契约与获批隔离集成验证，再处理精确规则作用域和循环上界。详见 plan 22:08；历史及本轮局部结果均不解锁 Docker/live 或收益门禁。

### 2026-11-23 21:08 联合验收补记（无新增架构决策）

使用独立源码快照、合成 schema2 输入、真实导出 CLI 与独立 Chromium 会话联合验证旧只读控制台；产品/测试不变。437 passed / 0 skipped，定向 Ruff/JS 通过；脚本 31 项断言通过，其中 29 项浏览器断言，余为导出标记及 GET 日志检查。日志不证明全局网络隔离，两视口交互不证明完整视觉/无障碍。源码/文档测试期间哈希稳定，浏览器及临时服务关闭。保持来源未绑定与运行审批边界；未运行全套/strict、Docker/live，不继承历史批准。详细证据及下一步见 plan 21:08 记录。

### 2026-11-24 06:08 消息 pump 批次边界

将单次 pump 限定为最多 16 条消息，与 64 条瞬时队列容量分别约束；每次出队前检查服务停止、邮箱关闭和共享时间预算。保留 FIFO、未出队消息与异常传播，锁不跨消息回调；16 是本轮固定批次取值，不是吞吐最优参数。新增 16 项纯内存回归，与既有 11 项共 27 passed / 0 skipped，限定 Ruff/diff 通过。持续补充可在本批结束交还控制权，但不能抢占阻塞处理，也不保证答案在下一条前观察；完成后的独立排空逻辑未改。52 源码仍 9 MEDIUM，不豁免 R7/R8，不称完整 strict 或工作台/真实执行通过。详见 plan 2026-11-24 06:08。

### 2026-11-24 08:11 完成后排空的证据与后续契约

保留现有尾循环，本轮只做可复现离线审查，不以 64 条队列容量直接截断累计处理。8 项纯内存特征测试通过，但不能证明真实线程竞争或任意后端硬超时；默认 session 的共享 deadline 与 dispatch 上限有效，Web 入口拒绝 human-only。已接收消息在失败/异常/停止时可能未投递，下一增量须先定义接收截止、剩余项处置和结果语义，再决定外层兜底。旧只读 UI 首轮测试环境漏 Node，修正最小 PATH 后 437 passed / 0 skipped；保留失败证据，不当作产品修复 red/green。源码仍 9 MEDIUM，不改规则、不解锁 Docker/live，见 plan 2026-11-24 08:11。

### 2026-11-24 09:11 消息接收与终态契约

确认当前接收返回 None 仅代表深拷贝入队；容量 64 不约束累计处理，FIFO 为取出顺序，重复提交无幂等保证。正常判空/终态与接收共锁，失败、异常及停止仍可能留下未投递余项；completed 不保证 passed 或全部消息送达，结果按 SAFE_RESULT 投影。12 项纯内存测试通过、0 跳过，限定 Ruff/diff 通过，52 源码仍 9 MEDIUM；内存 Store 与人为 queued/job 组合不证明真实持久化、普通排队接收或重启恢复。

后续选择在 run_group 返回后持应用锁关闭接收，只处理截止前有限余项，逐条出队前检查原共享 deadline/停止；失败、异常及预算耗尽时保留未出队项，不自动重放，仅用固定白名单聚合计数说明余项，不输出消息文本。该设计尚未实现，须先补确定性交错/失败回归；不以固定 64 次截断代替接收契约，不新增 HTTP 或恢复执行。生产、旧只读 UI 与安全规则均未改变，本轮未新增浏览器/Docker/live 或完整 strict 证据，见 [plan 09:11](plan.md#2026-11-24-0911-消息接收与终态契约收尾)。

### 2026-11-24 13:08 导出 CLI 拒绝参数歧义

沿用 D44 的单值解析模式，将拒绝重复参数扩展到 `export_ui_report.py` 的三个必填选项；即使重复值相同也拒绝，不采用最后值胜出或静默容错。理由是输入报告、输出位置、提交标签均应由唯一显式值确定；错误必须在文件检查前脱敏返回。12项新增回归修复前全失败，修复后整份449项通过，限定Ruff/JS/diff通过。首次pytest探针内部错误另存，不计有效red；静态复核未发现新增问题，但测试不穷举参数排列或所有底层I/O。源码仍9 MEDIUM，未改规则或豁免，来源绑定和运行门禁不变；不把合成回归当浏览器/Docker/live证据。详见 [plan 13:08](plan.md#2026-11-24-1308-导出器重复参数拒绝)。

### 2026-11-24 14:08 导出修复后的只读浏览器收尾

使用独立白名单快照、唯一浏览器session和仅localhost静态服务复验最新导出器，不调用功能工作台。449项回归与34项高层检查通过；三项重复CLI拒绝后已有报告哈希保持，真实Chromium只消费合成投影。保留原验收文件，续接任务句柄不可用时核对落盘证据而不覆盖重跑。该结果不升级来源为可信，不解锁真实执行门禁；GET日志与首尾哈希不作为全局隔离或独占证明。下一轮不重复相同矩阵，优先安全条件下的接收截止回归或独立来源/视觉审阅；脚本初始化和清理异常的证据保存局限仍须注意。详见 [plan 14:08](plan.md#2026-11-24-1408-导出器与只读-ui-联合复验)。

### 2026-11-24 15:08 接收截止与人工回答分离

将09:11设计拆分，先实现进程内消息接收截止，不同时引入预算结果语义和余项计数。`receiving_messages` 关闭与接收共用应用锁，主协作返回及异常/退出均关闭；截止点为持锁赋值，不以Store终态提交成功作为唯一拒收条件。标志只限制message而不限制通用active-job校验，保留尾部消息所需的人工回答通道；回调在锁外，未出队项不自动重放。新增10项及既有27项纯内存回归通过，不证明真实线程/持久化恢复；53源码仍9 MEDIUM，strict未通过。尾循环逐项预算兜底及白名单计数仍待独立切片，不新增HTTP或解锁执行门禁。详见 [plan 15:08](plan.md#2026-11-24-1508-消息接收截止子切片)。

### 2026-11-24 16:08 尾循环只补出队前兜底

使用原共享Budget而不是新预算，在每项出队前检查deadline及邮箱关闭，沿用既有停止路径；未出队消息保留不重放。不把预算兜底扩展成空队列结果改写、末项回调后预算验收或逐消息投递确认，统计白名单单独设计。新增8实例中4项在修复前复现额外投递，修复后相关18项及既有27项通过。callback保持锁外，不能抢占阻塞、保证检查至调用原子性或持久化超时；纯内存替身不替代真实执行。53源码仍9 MEDIUM，规则和门禁不变。详见 [plan 16:08](plan.md#2026-11-24-1608-尾循环出队前预算兜底)。

### 2026-11-24 18:08 宿主计数语义与独立收尾

保留工作树已有计数实现，独立复验并补齐文档，不将已有源码和11个计数测试实例记为本轮新增。pending固定表示快照时未出队数量；unknown用调用前增量、正常返回减量保留异常调用，支持同worker重入。两个字段由宿主追加到SAFE_RESULT投影后，会话不得覆盖；正常返回不是送达证明，不增加自动重放或exactly-once承诺。停止路径无新计数结果、计数不持久化，连续存储失败的状态一致性另开切片。29+27项纯内存回归、限定lint/diff通过；53源码仍9 MEDIUM，strict及真实执行门禁不变。首尾指纹稳定不是独占证明，历史UI/Docker/live证据不能充当本轮结果。详见 [plan 18:08](plan.md#2026-11-24-1808-已有消息计数独立复验收尾)。
