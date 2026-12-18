# Execution Plan — end to end

## 2026-12-07 19:08 Docker门禁复核与只读回归

- 阅读 HANDBOOK、计划、自动化近期历史与当日日志；任务列表无待办。基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，工作树有多项既有改动；未发现对仓库文件仍打开的句柄。长驻 WorkBuddy 会话在临时 host-cli 目录，子进程为 MCP 服务，不是该工作树上的开发写入证据。保留所有原有改动，不作代码/测试写入。
- Docker 检查失败：客户端无法连接 `~/.docker/run/docker.sock`，daemon 当前不可用。没有执行 Docker/隔离测试，也没有安装软件、拉取镜像、宿主回退、凭据操作或 live/付费实验。
- 使用已有隔离测试环境运行 `tests/test_ui_report.py`：**539 passed / 0 skipped（0.88s）**。两个基础 Python 解释器均无 pytest，未安装依赖；改用预置测试环境后成功。
- `ruff check mas bench scripts tests --select E4,E7,E9,F,I`、两个 UI JavaScript `node --check`、`git diff --check` 均退出 0。`python3 scripts/robustness_check.py --code-only --strict` 退出 1：六条既有 R8 MEDIUM，输出明确 hygiene NOT RUN，不能称完整安全门禁通过。
- 检查 HEAD 与 diff 确认本轮没有产品代码、正式测试或执行/审批 HTTP 能力改动；同步 README、HANDBOOK、architecture、decisions 与本计划的真实状态。没有提交或发布。
- 下一步：daemon 可用且批准镜像、执行审批和安全门禁齐备后，再运行已审查 Docker 隔离验收；否则继续只做不依赖该门禁的独立、安全小增量。真实实验依次按单 Agent 基线→隔离审批→多 Agent 对照→记忆消融推进，无额外模型额度许可不发起付费 live。

## 2026-12-07 18:08 矛盾报告浏览器失败关闭复验

- 以已有合成输入经 `scripts/export_ui_report.py` 投影，在临时静态目录提供 `ui/index.html`；未读取真实 runs、环境配置或凭据，未启动工作台后端。投影仍只包含白名单字段，输入中的合成标记未进入报告。
- 使用真实 Chromium 复验 5 个场景：有效快照、`summary.total` 改错、`summary.passed` 改错、任务 `passed` 改错、恢复有效快照。三种矛盾均显示“未能导入报告 · 当前无可展示数据”，不显示任务/汇总/门禁数据；恢复后重新显示 1 项任务和四项门禁。共 59 组断言通过。
- 资源记录仅有同源页面、CSS、JS、`report.json`（浏览器自动请求 favicon 的 404 除外），没有 `/api/...` 请求；浏览器和静态服务均已关闭。证据：[ui-summary-20261207-1808.json](../.workbuddy/outputs/ui-summary-20261207-1808.json)。
- `tests/test_ui_report.py` **539 passed / 0 skipped（1.15s）**；Ruff `E4,E7,E9,F,I`、`node --check ui/app.js`、`node --check ui/app/app.js`、`git diff --check` 均退出 0。
- `scripts/robustness_check.py --code-only --strict` 仍以 6 条既有 R8 MEDIUM 退出 1；输出明确 hygiene 未运行，因此不是整体安全门禁通过。未运行后端、Docker/live、模型或付费实验，没有操作凭据、安装软件、拉取镜像、提交、推送、合并、部署或删除文件。
- 本轮没有修改产品代码或正式测试；仅同步 README、HANDBOOK、architecture、decisions 与本计划。基点仍为 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，进入时用户改动保留。下一步仍等待真实后端联调、Docker 隔离审批、模型额度/实验授权及人工视觉审阅等独立门禁，不把本轮静态证据外推为真实执行通过。

## 2026-12-07 17:08 报告摘要一致性校验

- 在旧只读页 `ui/app.js` 的 `validateReport()` 中，先校验每条任务的字段，再核对 `summary.total === tasks.length` 及 `summary.passed` 等于通过任务数；矛盾的静态快照不进入渲染。导出器既有的汇总校验保持不变。
- `tests/test_ui_report.py` 新增三项合成报告变异（总数、通过数、任务判定）。修复前定向运行 3 failed / 536 deselected；修复后专项 **539 passed / 0 skipped（1.00s）**。
- 指定 Ruff `E4,E7,E9,F,I`、`node --check ui/app.js`、`node --check ui/app/app.js`、`git diff --check` 均退出 0。57 份 Python 源码的 code-only strict 有六条原有 R8 MEDIUM，退出 1；hygiene 未运行，不能认定整体安全门禁通过。
- 基点仍为 `4641ce3`，保留已有未提交改动。本轮未做浏览器重测、真实后端、Docker/live、凭据、安装、镜像、提交或发布。下一步可用合成矛盾报告补浏览器失败关闭验收；真实执行仍依隔离、额度和凭据门禁。

## 2026-12-07 只读报告 UI 与导出器浏览器验收

本轮仅服务由 `scripts/export_ui_report.py` 从合成输入投影出的 `report.json`，通过独立静态目录打开 `ui/index.html`；未连接运行器、真实运行记录或工作台 API。产物位于 `.workbuddy/outputs/ui-browser-20261207-1508-followup/`。合成输入含额外字段和转录标记，检查确认均未进入白名单投影。

- 浏览器成功显示概览、任务明细、单任务详情和门禁状态；键盘方向键可切换标签。网络仅见同源文档、CSS、JS、`report.json`，另有浏览器自动请求 favicon 得到404；未见 `/api/...` 请求。
- 缺少 `report.json` 时呈现 HTTP 404 和“无可展示数据”，不回退模拟值；自动 axe 扫描在设计说明标签页为 40 passes、0 violations、0 incomplete，不代表完整人工视觉/无障碍审查。
- `tests/test_ui_report.py` **536 passed（0.90s）**；指定 Ruff、两份 UI JS 语法检查、`git diff --check` 通过。曾用不含 pytest 的托管基础解释器调用测试而无法启动，改用仓库测试环境后通过，未安装依赖。
- `scripts/robustness_check.py --code-only --strict` 仍以 6 条既有 R8 MEDIUM 退出 1；hygiene 未运行，整体安全门禁不通过。没有 Docker/daemon/live/模型、凭据、安装、镜像、提交或发布操作。
- 本轮基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`；保留进入时的用户改动。仅本轮证据和五份状态文档有新增/更新；静态服务与浏览器均已关闭。浏览器证据、脱敏的合成输入与投影报告见 [验收说明](../.workbuddy/outputs/ui-browser-20261207-1508-followup/overview.md)、[输入样例](../.workbuddy/outputs/ui-browser-20261207-1508-followup/synthetic-input.json)、[投影报告](../.workbuddy/outputs/ui-browser-20261207-1508-followup/site/report.json)。
- 下一步：如需继续真实后端/Docker 或付费 live 验收，仍须等待各自批准和门禁；视觉方面可另行做人工审阅。本轮已完成只读快照链路验收，不据此声称后端联合验收或实验通过。

## 2026-12-04 脱敏canary用途登记收尾

逐项审阅 `WorkspaceTools.dispatch`、`_error`、`_backend_result` 与 `test_backend_errors_do_not_leak`，登记两处 redaction-canary：第224行 `backend-exception-redacted` 为三个注入hook抛出的异常文本，第234行 `backend-stderr-redacted` 为注入Python hook返回的stderr。两处均不作为文件访问目标；断言分别验证固定BACKEND_ERROR及完整BACKEND_FAILED结果。stdout仍保留宿主hook数据，本轮不宣称stdout脱敏或真实后端隔离。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + 37 tracked修改、4 untracked，既有改动保留；两个仓库cwd Node同属WorkBuddy Electron，目标未见打开句柄。93文件前置及验收期间采样稳定，不等于独占锁。
- 六处用途登记全部完成，原六条R8 MEDIUM、阈值与解析器保持。新增6项参数化绑定失效实例；改进现有断言，精确检查单行内容只使对应声明过期、移动整文件使同文件全部过期、改函数名使同函数全部过期，而不相关声明继续有效。接受结果按file/line比较，遵守解析器排序契约。
- 本轮选择 `tests/test_robustness.py tests/test_ui_report.py`，另选四个已登记拒绝测试与 `tests/test_platform_tools.py::test_backend_errors_do_not_leak`：**817 passed / 0 skipped（1.35s）**。较上轮增加7项，其中6项为新增绑定实例，1项为扩大测试选择；首次运行通过，不声称先红后绿。
- 仓库Ruff E4/E7/E9/F/I、旧只读UI `node --check ui/app.js`、diff通过。57源码code-only普通退出0、strict退出1；六条R8全部附用途说明但仍阻断strict，完整hygiene未运行，整体安全门禁未通过。
- 运行时、UI、导出算法与HTTP能力未改；本轮没有浏览器、daemon/镜像检查、Docker或live验收，不报告当前daemon可用性。既有浏览器结果不计入当前验收；视觉/完整无障碍、可信来源unbound、批准镜像与隔离审批、额度及凭据轮换确认仍待满足。
- 下一步：R8登记切片收尾，不重复扩充同类样本；具备可视审阅条件后优先只读UI联合验收。真实单Agent→隔离审批→多Agent→记忆消融按门禁推进；无新增条件及独立安全事项时停止。未安装、拉镜像、操作凭据、提交、推送、合并、部署或删除用户文件。

交付 `.workbuddy/outputs/overview-20261204-r8-canary.md`、`r8-canary-20261204.patch`、`r8-canary-20261204-checks.json`、`r8-canary-20261204-closeout.json`。以下为历史时点。

## 2026-12-03 MarkdownTools路径拒绝用途登记

逐项核对 `MarkdownTools.dispatch` → `_md_name` → `_safe_name` 与父类调用守卫，登记 `markdown-absolute-path-rejected`，绑定 `tests/test_triage_eval.py:247`、`test_markdown_tools_reject_unsafe_paths` 和整行SHA-256。读写绝对路径在字符串校验阶段拒绝，早于Path后缀判断和父类dispatch；工具名不允许时返回TOOL_NOT_ALLOWED。现有9项参数化测试检查固定错误和父类未调用；fs_list单独委派并拒绝遍历。这是离线拒绝契约，不是系统调用级隔离。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，既有37 tracked修改和4 untracked保留。目标未见打开句柄；93文件前置与验收期间采样稳定，不能视作排他锁。
- 累计四项用途登记，六条R8 MEDIUM保留，剩两个脱敏canary待逐项审阅。实际源码绑定检查覆盖四项且保护未登记告警；内容/行号/函数变更失效矩阵新增3实例，不自动刷新已有hash。
- 首轮809 passed / 1 failed：原内容变异在顶层装饰器前添加缩进，触发INVALID而非STALE。改为注释前增加空白，并用ast.parse确保语法有效；未修改生产解析器或放宽断言。
- 最终离线选择 `tests/test_robustness.py tests/test_ui_report.py` 及四个已登记拒绝测试：**810 passed / 0 skipped（1.16s）**。比前轮多12项，其中9项来自扩大选择、3项是新增绑定回归。
- 仓库Ruff E4/E7/E9/F/I、旧UI `node --check ui/app.js`、diff通过。57源码code-only普通退出0、strict退出1；完整hygiene未运行，整体安全门禁未通过。
- 运行时、UI、HTTP及导出算法未改；未重跑浏览器、探测daemon或检查镜像，不能报告当前Docker可用性。视觉/完整无障碍、可信来源unbound、批准镜像/隔离审批、额度与凭据轮换确认仍待满足。
- 下一步独立审阅两个脱敏canary；视觉条件恢复后优先只读UI。真实单Agent→隔离审批→多Agent→记忆消融按门禁推进。未安装、拉镜像、操作凭据、运行Docker/live、提交、推送、合并、部署或删除用户文件。

交付 `.workbuddy/outputs/overview-20261203-r8-markdown.md`、`r8-markdown-20261203.patch`、首轮 `r8-markdown-20261203-checks.json`、最终 `r8-markdown-20261203-checks-final.json` 与 `r8-markdown-20261203-closeout.json`。下方为历史时点。

## 2026-12-03 Workspace路径拒绝用途登记

独立审阅 `WorkspaceTools.dispatch` → `_WorkspaceFiles.validate` → `_safe_name` 与现有访问守卫，登记 `workspace-absolute-path-rejected`，绑定 `tests/test_platform_tools.py:58`、装饰器所属 `test_paths_rejected_before_backend` 和整行SHA-256。同一行三个绝对路径均作为拒绝输入：读/写/删除由名字校验拒绝；python_run对txt样本先以扩展名拒绝，对两个py样本由名字校验拒绝。守卫在合成workspace初始化后启用，断言固定INVALID_PATH及无_path、os.open或执行后端调用，不构成系统调用级隔离。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，37 tracked修改与4 untracked均保留。两个Node同属WorkBuddy Electron，目标未见打开句柄；93文件前置及验收期间采样稳定，非排他锁。
- 累计三项用途登记，原六条R8 MEDIUM保留，另三处待审阅。实际源码绑定检查改为按位置匹配，并断言同文件两个未登记canary保留原告警且没有用途注记；参数化失效矩阵新增3实例，覆盖本登记内容、行号、函数变化。
- 本轮 `tests/test_robustness.py tests/test_ui_report.py tests/test_git_publish.py::test_remote_allowlist tests/test_platform_eval.py::test_manifest_rejects_invalid_or_overlapping_tasks tests/test_platform_tools.py::test_paths_rejected_before_backend`：**798 passed / 0 skipped（1.16s）**。比前轮增加103项，其中100项来自扩大测试选择，3项是新增回归；不声称先红后绿。
- 仓库Ruff E4/E7/E9/F/I、旧UI `node --check ui/app.js`、diff通过。57源码code-only普通退出0、strict退出1；完整hygiene未运行，整体安全门禁未通过。合成后端仅用于拒绝契约，不是Docker或模型验收。
- 运行时、UI、HTTP与导出算法未改。浏览器未重跑，无新增视觉审阅条件证据；daemon及镜像未检查，不报告当前Docker可用性。可信来源仍unbound，视觉/完整无障碍、批准镜像与隔离审批、额度及凭据轮换确认仍待满足。
- 下一步逐项审阅余三处（两个脱敏canary、一个MarkdownTools拒绝样本），不自动刷新hash或豁免。视觉条件恢复后优先只读UI；真实单Agent→隔离审批→多Agent→记忆消融按各自门禁推进。未安装、拉镜像、操作凭据、运行Docker/live、提交、推送、合并、部署或删除用户文件。

交付 `.workbuddy/outputs/overview-20261203-r8-workspace.md`、`r8-workspace-20261203.patch`、`r8-workspace-20261203-checks.json` 和 `r8-workspace-20261203-closeout.json`。以下条目保留历史时点。

## 2026-12-03 Manifest拒绝样本用途登记

本轮仅登记 `manifest-absolute-path-rejected`：`tests/test_platform_eval.py:124` 的装饰器负例绑定 `test_manifest_rejects_invalid_or_overlapping_tasks` 和整行SHA-256。审阅 `load_manifest` → `_md_name` → `_safe_name`：先读取指定清单，再以字符串规则拒绝含斜杠的名字；短路发生在Path后缀判断之前，不将样本用作文件访问目标。现有15实例仅允许一次指定manifest的io.open，并守卫builtins.open、os.open、Path.stat/lstat；这不是系统调用级隔离。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + 37 tracked修改、4 untracked，既有改动保留。工作区两个Node属于WorkBuddy Electron，未观察目标文件打开句柄；93文件前置及验收期间采样稳定，不保证排他占用。
- 登记表现有两项，原六条R8 MEDIUM全保留，余四处未登记。真实源码绑定检查扩展到两项，内容/行号/函数变更失效新增3实例；生产运行时、UI、HTTP和导出算法未改。
- 实测 `tests/test_robustness.py tests/test_ui_report.py tests/test_git_publish.py::test_remote_allowlist tests/test_platform_eval.py::test_manifest_rejects_invalid_or_overlapping_tasks`：**695 passed / 0 skipped（1.12s）**。比前轮多18项，其中15项是扩大选择范围，3项是新增回归；无先红后绿声明。
- 仓库Ruff E4/E7/E9/F/I、旧UI `node --check ui/app.js` 和diff通过。57源码code-only普通退出0、strict退出1，六项R8中两项附用途注记；完整hygiene未运行，整体安全门禁未通过。
- 本轮未复验浏览器、探测daemon或检查镜像，不能报告当前Docker可用性；视觉、可信来源unbound、批准镜像/隔离审批、额度及凭据轮换门禁保持。未执行Docker/live、凭据操作、安装、拉镜像、提交、推送、合并、部署或删除用户文件。
- 下一步逐项审阅余下四处负例，不自动刷新hash、不增加豁免；视觉条件恢复后优先只读UI。真实单Agent→隔离审批→多Agent→记忆消融继续按各自门禁推进。

交付 `.workbuddy/outputs/overview-20261203-r8-manifest.md`、`r8-manifest-20261203.patch`、`r8-manifest-20261203-checks.json`、`r8-manifest-20261203-closeout.json`。下方为历史时点。

## 2026-12-03 Git remote 首项用途登记

完成最小实际登记：审阅 `ApprovedGitPublisher.__init__` 与 `test_remote_allowlist`，确认非法remote在文件访问/凭据校验之前拒绝；测试断言固定异常、无os.open/审批/Git调用且导出目录不存在。第78行新增 `git-remote-local-rejected` 声明及精确审阅绑定；原R8 MEDIUM保持，其余五处待审阅。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`；进入时37 tracked修改、4 untracked，保留既有改动。两个工作区会话存在；目标指纹两次一致、未见目标打开句柄，未发现正在写入证据，采样不等于排他锁。
- 首次673 passed、1 failed：旧测试要求登记表为空。改为真实源码绑定及原告警保留检查，新增内容、行号、函数名变化的三项失效回归；最终 `tests/test_robustness.py tests/test_ui_report.py tests/test_git_publish.py::test_remote_allowlist` **677 passed / 0 skipped（1.15s）**。
- `ruff check mas bench scripts tests --select E4,E7,E9,F,I`、`node --check ui/app.js`、`git diff --check`通过。57源码code-only普通退出0、strict退出1，均六条R8，只有一条带用途注记。完整hygiene未运行，离线替身测试不作为真实Git或隔离验收。
- 本轮未重跑浏览器或探测Docker，没有新视觉条件证据；未发起live、凭据或发布操作。只读UI/导出运行时代码未变，可信来源仍未验收。同步五主文档及robustness说明。
- 交付 `.workbuddy/outputs/overview-20261203-r8-remote.md`、`r8-remote-20261203.patch`、`r8-remote-20261203-checks.json`。
- 下一步逐项审阅余下五处拒绝/脱敏负例，登记不能消除原R8或刷新失效hash；视觉条件恢复后优先旧只读UI。真实单Agent→隔离审批→多Agent→记忆消融继续等待各自门禁。

以下为空表/CLI接入等历史时点记录。

## 2026-12-03 R8声明CLI接入

完成一个独立增量：在 `scan_code` 复用原始源码读取做全集用途审计；无效声明新增固定原因码的HIGH发现，普通和strict均失败。合法声明仅给原R8附 `[purpose=…; id=…]`，保留四元组接口、严重度及其他规则。`R8_PURPOSE_REVIEWS` 为空，未登记或自动批准六处样本；声明失败提示不再建议通过noqa处理。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`；进入时37 tracked修改、4 untracked，全部保留。两次前置93文件采样一致，相关工作目录进程无目标文件打开句柄；验收期间指纹稳定，采样不是排他锁。
- 新增17项CLI/扫描回归，修复前17失败；覆盖普通/strict、有效注记、五类固定拒绝原因、noqa冲突、默认hygiene合并、单次读取与其他规则保留。默认完整分支仅使用合成hygiene替身，不算真实完整扫描。
- 最终 `tests/test_robustness.py tests/test_ui_report.py` **659 passed / 0 skipped（0.98s）**；仓库Ruff E4/E7/E9/F/I、`node --check ui/app.js`及`git diff --check`通过。中间新增测试文本触发R3，改为拼接合成样本后复验通过；无新增豁免，原失败证据保留。
- 当前57源码只有六条既有R8 MEDIUM，code-only普通退出0、strict退出1；完整hygiene未运行，整体安全门禁未通过。没有将历史浏览器结果计作本轮验收。
- 运行时、前端、导出器与HTTP能力未改；本轮未运行浏览器、Docker daemon/镜像检查、Docker/live或凭据操作；未安装、拉镜像、提交、推送、合并、部署或删除用户文件。来源仍unbound，视觉/完整无障碍、批准镜像/执行审批、轮换及额度门禁保持。
- 下一步：在独立审阅实际测试与断言后逐项登记六处用途；不自动刷新哈希、不消除原R8。视觉条件恢复后优先旧只读UI。真实单Agent→隔离审批→多Agent→记忆消融继续按门禁推进。

交付：[本轮说明](../.workbuddy/outputs/overview-20261203-r8-cli.md)、[独立补丁](../.workbuddy/outputs/r8-cli-20261203.patch)、[最终验收](../.workbuddy/outputs/r8-cli-20261203-final.json)。下方章节保留历史时点。

## 2026-12-03 R8用途声明纯解析器

完成独立纯解析器 `audit_r8_purposes`，输入源码字符串与审阅记录，输出固定字段的 accepted/rejected；不读目标文件、不执行目标代码、不修改 Findings 或 CLI。新增59项合成测试，涵盖两种用途、函数体/装饰器、词法错误、过期登记、范围、重复、脱敏、原告警和其他规则保留。复核后修正非法声明重复ID遗漏及嵌套装饰器错误归属。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，进入时37 tracked修改、4 untracked，全部视为已有改动。63份源码/文档两次前置采样一致；相关进程未观察到打开的仓库文件，采样不能保证独占。
- 最终 `tests/test_robustness.py tests/test_ui_report.py`：**642 passed / 0 skipped（0.96s）**；仓库 Ruff E4/E7/E9/F/I、`node --check ui/app.js`、`git diff --check`通过。
- `--code-only --strict` 实际扫描57份源码，六条既有R8 MEDIUM、退出1。中间测试字符串引入的两条额外命中已改为合成构造；未新增豁免。完整hygiene未运行，整体安全门禁未通过。
- 本轮未复验浏览器，完整视觉/无障碍仍未完成；没有新增条件支持重跑旧矩阵。Docker daemon及镜像未检查、未运行Docker/live，未操作凭据或发布。可信来源仍unbound。
- 下一步：独立接入无效声明HIGH检查和生产审阅常量表，先完善CLI合成测试；六处真实登记必须逐项审阅，不能自动刷新哈希或豁免。视觉条件恢复后优先旧只读UI。

交付：[本轮说明](../.workbuddy/outputs/overview-20261203-r8-parser.md)、[独立增量](../.workbuddy/outputs/r8-parser-20261203.patch)、[收尾证据](../.workbuddy/outputs/r8-parser-20261203-evidence.json)。以下章节保留历史时点。

## 2026-12-03 R8用途声明契约设计

完成 [用途声明与拒绝契约](robustness.md#2026-12-03-r8-用途声明与拒绝契约设计完成尚未实现)：语法、规则/物理行绑定、唯一 ID 与审阅登记、过期和重复拒绝、六处候选审阅表、后续合成验收矩阵。合法声明仅作审计注记，原 R8 和阈值保持。**设计完成；解析器、CLI HIGH 检查和登记清单均未实现。** 同步五主文档，没有改生产、正式测试或 UI。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + 进入时36 tracked修改、4 untracked；目标未观察到打开句柄，75文件检查期间指纹一致，未发现并行写入证据。采样不保证独占。
- 本轮实际 `tests/test_robustness.py tests/test_ui_report.py`：**583 passed / 0 skipped（1.12s）**；仓库 Ruff E4/E7/E9/F/I、旧 UI JS 与 diff 通过。仅使用已有运行时及限定子进程环境。
- `python scripts/robustness_check.py --code-only --strict`：57源码、六条 R8 MEDIUM、退出1；完整 hygiene 未运行。本轮没有运行普通 code-only，不沿用历史退出码作为本轮结论。
- 旧390px截图读取仍为空，视觉复核未完成；未重跑浏览器矩阵。Docker daemon和镜像本轮未检查，也未执行Docker/live；来源unbound、隔离审批、额度、凭据轮换及完整无障碍门禁保持。
- 未安装软件、操作凭据、启动工作台/HTTP、提交、推送、合并、部署或删除用户文件。既有dirty修改保留。
- 下一切片：工作树稳定时实现独立纯解析器与合成拒绝矩阵，暂不接CLI、不登记或豁免六处样本；视觉条件恢复后优先旧只读UI。真实单Agent→隔离审批→多Agent→记忆消融仍按门禁推进。

本轮证据：`.workbuddy/outputs/r8-contract-20261203-evidence.json`；独立补丁与收尾：`r8-contract-20261203.patch`、`r8-contract-20261203-closeout.json`；汇总：`.workbuddy/outputs/overview-20261203-r8-contract.md`。这些测试验证已有实现，不是新设计的实现验收。

## 2026-11-30 文档同步补齐与独立复验

本轮补齐凌晨收尾遗漏：原始验收 JSON 存在，但原条目引用的汇总报告不存在，其他四份主文档尚未同步。本轮更新 README、HANDBOOK、architecture、decisions 和本计划，修正下方历史完成声明；已有注释豁免修复不算本轮新增。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，进入时36 tracked修改、4 untracked。检查同工作目录进程及75份目标文件句柄，未观察到目标文件打开句柄；验收前后75份指纹一致。采样不代表独占锁，现有用户改动保留。
- 本轮实际运行 `tests/test_robustness.py` 和 `tests/test_ui_report.py`：**583 passed / 0 skipped（1.10s）**；仓库 Ruff E4/E7/E9/F/I、旧只读 UI `ui/app.js` 语法及 diff 检查通过。使用现有运行时和限定环境，未安装软件。
- 57份 Python 源码保留6条 R8 MEDIUM，普通 code-only 退出0、strict退出1；完整 hygiene/strict 未运行。这是离线合成与本机文件契约验收，不是浏览器、Docker 或模型验收。
- 产品代码、正式测试、UI 和 HTTP 能力未改；未执行浏览器、Docker/live、凭据操作、提交、推送、合并、部署或删除。可信来源仍 unbound，视觉/无障碍、批准镜像及执行审批、模型额度与轮换门禁保持。
- 下一步：视觉条件恢复后优先复核旧只读 UI；否则独立设计规则专属、可审计的用途声明与拒绝契约，保留六项告警。单 Agent→隔离审批→多 Agent→记忆消融继续按门禁推进。

本轮证据：`.workbuddy/outputs/docs-reconcile-20261130-evidence.json`；收尾指纹与独立补丁：`docs-reconcile-20261130-closeout.json`、`docs-reconcile-20261130.patch`；汇总：`.workbuddy/outputs/overview-20261130-docs-reconcile.md`。下方记录按各自历史时点阅读。

### 2026-11-30 注释豁免修复验收收尾

本轮保留进入时已有的 `suppression_lines` 与相关回归：它们的文件修改时间为11月29日，晚于最新工作记录；本轮不将其归为新实现。只同步状态并独立复验，不增加用途豁免。

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；进入时36 tracked修改、4 untracked，原有改动保留。进程检查未发现正在写入的开发任务，验收前后白名单源码/UI/文档指纹一致；这不等于独占锁。
- 当前契约：仅真实COMMENT token中的既有 `noqa: robustness` 文本可豁免同一行；字符串、bytes、f-string及多行字符串内的标记不能豁免。分词异常或ERRORTOKEN时不给予豁免。真实注释仍是审阅者声明，不是路径用途证明，也不是规则专属声明。
- 本轮运行 `tests/test_robustness.py` 与 `tests/test_ui_report.py`：**583 passed / 0 skipped（1.10s）**。此为离线合成及本机文件契约测试，不代表浏览器或真实隔离验收；没有为已有修复补称先红后绿。
- 仓库Ruff E4/E7/E9/F/I、旧UI `ui/app.js` 语法及diff检查通过。57份Python源码保留6条R8 MEDIUM：普通code-only退出0，strict退出1；完整hygiene/strict未运行。
- 收尾更正：本时点留下验收JSON及本计划条目，五主文档同步和汇总报告未完成；由上方“文档同步补齐与独立复验”轮次补齐。原始证据记录生产代码、正式测试、UI和HTTP能力未改，未运行浏览器、Docker、live或凭据操作。
- 下一步：设计规则专属、可审计的用途声明与拒绝契约，保留现有六项告警；视觉条件恢复后复核旧UI。可信来源仍unbound，视觉/无障碍、Docker审批、额度及凭据轮换门禁保持。

历史证据：`.workbuddy/outputs/suppression-closeout-20261130-evidence.json`。原计划引用的总结未生成；本轮补齐后的汇总见 `.workbuddy/outputs/overview-20261130-docs-reconcile.md`，不追认为凌晨已交付。以下日期条目仅代表各自历史时点。

## 2026-11-28 23:33 仅源码安全检查入口

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；进入时36项tracked修改及4项untracked保留。核对同目录进程归属与目标文件句柄，未发现明确并行写入者；验收前仅本轮两份源码变化，验收期间指纹稳定。采样不构成独占锁。

- `scripts/robustness_check.py` 新增 `--code-only`，只扫描既有SCAN_DIRS中的Python源码，不调用Git或scan_hygiene。输出明确标注 `hygiene NOT RUN; not a full repository gate`。默认完整扫描路径、R1–R8规则、noqa和严重性阈值保持不变；未将CI切换到局部检查。
- 新增13项回归：10项跨普通/严格模式及告警级别验证退出码、范围提示与hygiene/Git零调用；2项以合成替身保护默认完整合并语义；1项验证非法选项在扫描前拒绝。修复前整个规则模块10 failed / 25 passed（0.20s），其中新增用例10失败/3通过。
- 修改后7模块联合离线测试 **1147 passed / 0 skipped（2.36s）**，覆盖旧只读UI/导出、合成bundle一致性与路径拒绝/脱敏。仓库Ruff `E4,E7,E9,F,I`、旧UI JS语法和diff检查通过。
- 对当前57份Python源码实际运行新CLI：`--code-only`退出0，六条R8为warning；`--code-only --strict`退出1，六条均为blocking。完整hygiene/完整strict未运行，不能称整体门禁通过。默认扫描只用合成替身测试，没有读取真实仓库凭据内容。
- 本轮优先尝试读取11月26日两张既有合成截图，仍无可视返回，视觉验收继续未完成；未重跑浏览器矩阵。未改产品运行时、UI、导出器或HTTP能力，无daemon探测、Docker/live、凭据操作、安装、拉镜像、提交、推送、合并、部署或用户文件删除。

复现命令：`python scripts/robustness_check.py --code-only --strict`（当前预期退出1）。证据：`.workbuddy/outputs/code-only-20261128-{red,green,closeout}.json`、本轮独立补丁 `code-only-20261128.patch`。下一步保留六项R8，先设计可审计的精确用途声明及拒绝回归；视觉读取条件恢复后复核旧UI。单Agent基线→隔离审批→多Agent对照→记忆消融继续按批准镜像、执行授权、凭据轮换和额度门禁推进。

### 2026-11-28 16:08 R8字面量漏报修复

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，保留进入时34项tracked修改及3项untracked。工作目录进程归属及目标句柄检查未发现明确写入者；验收前仅本轮扫描器和新增测试变化，验收期间及文档编辑前指纹稳定，采样不是独占锁。

- R8增加AST字面量解码识别，与原逐行正则取并集，捕获转义斜杠、相邻字面量（含跨行）、bytes及f-string静态片段；每规则每行只报告一次。只解析源码，不执行样本、不访问样本路径。
- 原正则、原有行级noqa语义及tests告警均保留；解析失败时继续原扫描。此为保守字面量检测，不识别变量传播、运行时拼接或实际路径用途，不以测试用途自动免除告警。f-string各静态片段也可能触发保守提示。
- 新增22项回归，先红 **13 failed / 9 passed（0.04s）**；修改后7模块 **1134 passed / 0 skipped（2.30s）**，涵盖旧只读UI/导出器、合成bundle一致性及路径拒绝/脱敏。
- 仓库Ruff `E4,E7,E9,F,I`、旧UI JS语法与diff检查通过。57份Python源码仍 **6项R8 MEDIUM**，原负例原样保留；完整hygiene/strict未运行，strict代码阈值仍未满足。
- 未改运行时/UI/HTTP能力；未运行浏览器、HTTP服务、daemon探测、Docker/live或凭据操作，无安装、拉镜像、提交、推送、合并、部署或用户文件删除。历史浏览器证据不计入本轮结果，来源/视觉及真实执行门禁不变。

证据：`.workbuddy/outputs/r8-literals-20261128-{red,green,closeout}.json`；独立补丁 `r8-literals-20261128.patch`。下一步若要处理六条已审查的R8样本，应先设计可审计的精确用途声明和拒绝回归，不继续扩大字符串形式矩阵或直接豁免tests；旧UI视觉条件恢复后优先复核。真实单Agent基线→隔离审批→多Agent对照→记忆消融仍须分别满足门禁。

### 2026-11-28 路径负例访问守卫

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；进入时34项tracked修改、3项untracked保留。进程复核未发现明确的另一个写入者；编辑前保存指纹，验收前仅两份预期测试变化，验收期间源码指纹稳定。此观察不等于排他锁。

- 加强现有15个manifest非法输入用例：只允许通过io.open读取一次合成manifest；builtins.open、os.open、Path.stat/lstat调用会使测试失败。监测的是这些访问入口，不声称覆盖任意系统调用。
- 加强现有9个MarkdownTools非法路径用例：fs_read/fs_write返回精确INVALID_PATH，python_run返回TOOL_NOT_ALLOWED，均在WorkspaceTools.dispatch之前拒绝；fs_list的遍历拒绝仍由父类负责。没有新增生产行为或测试豁免。
- 指定5个测试模块（platform_eval、triage_eval、platform_tools、git_publish、ui_report）本轮 **1018 passed / 0 skipped（2.15s）**。仓库Ruff `E4,E7,E9,F,I`、旧只读UI JS语法及diff检查通过；集合与历史不同，不直接比较数量。
- 56份Python源码仍 **6项R8 MEDIUM**：Git remote拒绝、manifest拒绝、WorkspaceTools拒绝、MarkdownTools拒绝各1处，backend异常/stderr脱敏canary共2处。源码未访问这些样本路径，相关离线测试通过；规则、原始样本和告警均保留。完整hygiene/strict未运行，strict代码阈值仍未满足。
- 未运行浏览器、HTTP、Docker/live或凭据操作；未安装、提交、推送、合并、部署或删除用户文件。来源绑定、视觉/完整无障碍、凭据轮换及模型额度门禁保留。

证据位于 `.workbuddy/outputs/path-guards-20261128-evidence.json`，本轮相对进入快照的测试补丁为 `path-guards-20261128.patch`；收尾记录为 `path-guards-20261128-closeout.json`。下一步可独立完善R8的语法上下文判定与规则回归（保留实际绝对路径访问告警，不全局豁免tests），或在具备视觉审阅条件后推进旧只读UI验收。真实执行顺序保持单Agent基线→隔离审批→多Agent对照→记忆消融。

### 2026-11-28 14:33 人工等待显式截止

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，保留进入时34项tracked修改、3项untracked。检查同目录进程名称、父子关系与句柄，未观察产品文件写入；候选文件两次指纹一致，检查期间全部受测指纹稳定。这不是排他占用保证。

- `HumanInbox.ask` 改用 `while time.monotonic() < deadline`，到限显式返回None；保留锁内截止复查、关闭/超时先于答复、pump前后检查及finally清理。等待锁也可能跨过截止；pump、锁和changed回调仍不可抢占，不保证硬超时或固定迭代次数。
- 新增4项纯内存回归：重复虚假唤醒直到精确截止、锁获取跨过截止，两类均覆盖已有/没有答复；验证终态后不再pump、过期答复不返回、条目清理和通知配对。属于语义保留回归，未声称修复前测试失败。
- 本轮指定离线集合 **853 passed / 0 skipped（1.77s）**，覆盖旧只读UI/导出器、合成bundle一致性、人工等待、尾处理、上下文压缩和路径安全负例。集合不同于09:11的994项，不能作覆盖量回退比较。
- 仓库Ruff `E4,E7,E9,F,I`、旧UI `node --check ui/app.js` 和 `git diff --check` 均通过。56个Python源码剩 **6 MEDIUM（R8×6）**，R7清零；扫描规则未修改。完整hygiene/strict未运行，strict代码阈值仍未满足。
- 未运行HTTP服务、浏览器、真实Docker或模型实验，未读取凭据、安装软件或发布。浏览器34项流程仍是11月26日历史证据；来源unbound、视觉/完整无障碍、凭据轮换与模型额度门禁保持。

本轮独立补丁与证据：`.workbuddy/outputs/deadline-20261128.patch`、`deadline-20261128-evidence.json`、`deadline-20261128-closeout.json`，复核脚本为`check-deadline-20261128.py`（一次性证据文件拒绝覆盖）。下一步优先核对6条R8的精确负例用途与适用范围，避免全局豁免测试；具备新视觉审阅条件后再推进旧只读UI联合验收。真实执行仍按单Agent基线→隔离审批→多Agent对照→记忆消融门禁推进。

### 2026-11-28 09:11 导入 lint 存量收敛

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，保留进入时15项tracked修改及3项untracked。工作区进程仅检查名称/cwd和可写句柄，未观察共享写入；92项文件采样稳定，不代表排他独占。

- 修复21个文件的23项问题（21 I001、2 F401）：空行/导入格式、两处stdlib排序、test_group_dispatch导入顺序，删除mas.web未使用的StudyRun/study_goal导入。审查study及test_platform的模块初始化，没有发现需依赖的注册副作用。
- 先通过stdin生成候选差异，再验证规范化AST：除两项明确删除的导入外，顶层导入集合和其余节点保持一致；写入前核对92项指纹，写入后逐文件比对候选输出。独立补丁只包含本轮21文件变化，不包含进入时既有改动。
- 当前指定离线集合 **994 passed / 0 skipped（4.17s）**，覆盖旧只读UI/导出、人工等待、尾处理、路径拒绝、合成bundle一致性、平台/群组调度和LLM离线测试；未执行整套测试或真实Docker模块。
- `ruff check --no-cache --select E4,E7,E9,F,I mas bench scripts tests` 全部通过；旧UI JS语法和git diff --check通过。测试前后92项指纹一致。
- 56个Python源码的scan_code仍有 **7 MEDIUM（1 R7、6 R8）**，未改扫描规则或增加豁免；完整hygiene/strict未运行，strict代码阈值仍未满足。
- 未运行浏览器、HTTP服务、Docker/live、凭据操作、安装或发布。历史浏览器证据不改成本轮结果；来源unbound、视觉/无障碍及真实执行门禁保留。

证据：`.workbuddy/outputs/lint-20261128-evidence.json`；本轮补丁：`.workbuddy/outputs/lint-20261128.patch`；验收脚本：`.workbuddy/outputs/check-lint-20261128.py`（一次性写入器，不应直接重复运行）。下一轮审查人工等待循环显式截止表达，保留回调/锁不可抢占的边界；真实Docker和模型实验仍按各自门禁推进。

### 2026-11-28 08:11 人工等待超时入口校验

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，保留进入时15项tracked修改及3项untracked。目标两次指纹稳定，未观察可写句柄；同cwd Node归属WorkBuddy，旧shell仍存活，采样不能证明独占。

- `HumanInbox.ask` 仅接受内置int/float，拒绝布尔、其他类型、NaN、正负无穷及无法转换为有限float的超大整数；计算后deadline也须有限。在分配ID、发布条目、changed或pump之前返回固定 `INVALID_HUMAN_TIMEOUT`，不回显输入。
- 保留有限零值/负值立即超时、正值正常答复及关闭/清理语义；有限极大正值仍可使用，不新增业务时长上限。回调、锁和等待仍为协作式，不能抢占阻塞调用；原while循环保留，本轮不为消除R7改写规则。
- 新增18项纯内存回归，修复前 **11 failed / 7 passed（0.28s）**；修复后指定离线集合 **755 passed / 0 skipped（1.37s）**，包含旧只读UI/导出器536项。受测前后92份源码/文档指纹一致。
- 仓库Ruff `E4,E7,E9,F,I` 仍 **23项失败（21 I001、2 F401）**；旧UI JS语法与diff通过。56份Python源码仍 **7 MEDIUM（R7×1、R8×6）**。完整strict/hygiene未运行，整体门禁未通过。

证据：`.workbuddy/outputs/inbox-timeout-20261128-red.json`、`inbox-timeout-20261128-green.json`，保留实际命令、退出码、HEAD及前后SHA-256；复验脚本 `check-inbox-timeout-20261128.py`。本轮只修改生产入口、对应测试和五主文档，不变更HTTP/UI能力。未启动HTTP、浏览器、Docker/live或操作凭据；历史浏览器结果不计本轮验收。来源unbound、完整视觉/无障碍、Docker批准镜像与审批、额度及凭据轮换门禁不变。下一轮可独立收敛lint存量，再审查人工等待循环的显式截止表达；不要以告警数量下降代替真实隔离验收。

### 2026-11-28 尾队列显式迭代上界

基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty。进入时14项tracked修改和3项untracked保留；编辑前92份允许范围源码/文档指纹稳定，未观察到明确并行写入，采样不构成独占锁。

- `mas/web.py` 在关闭消息接收的同一锁内捕获队列数量N，尾循环最多N次出队加一次终态检查；受支持入口下N≤64。回调仍在锁外执行，重入pump提前清空时立即保存结果。每条出队前仍检查停止、邮箱关闭及共享预算。
- 最后一次只做终态检查，空队列或非completed结果直接保存，不因刚耗尽时间预算而覆盖最终结果。若内部回调绕过接收入口持续补队列，到达N次后固定失败为 `JOB_FAILED`，保留未消费数量；不增加第N+1次回调。此界限不抢占阻塞回调，也不限制回调内部的重入工作量。
- 新增4项纯内存回归：N=1/64时内部补队列不能扩大处理次数；最后一条返回completed/failed并耗尽预算时，准确提交结果一次。既有FIFO、重入、截止、预算、停止及持久化失败回归一起执行。
- 本轮指定离线集合 **737 passed / 0 skipped（2.75s）**，覆盖尾队列、人工等待/上下文边界、路径拒绝及旧只读UI/导出器；实际节点清单见证据，不能仅因总数与上轮相同便视作同一集合。测试期间92份源码/文档指纹稳定。
- 仓库Ruff `E4,E7,E9,F,I` 失败23项（21 I001、2 F401）；旧UI JS语法及 `git diff --check` 通过。56份Python源码扫描剩 **7 MEDIUM（R7×1、R8×6）**。未更改扫描规则或豁免；完整strict/hygiene未运行，整体门禁未通过。

证据：`.workbuddy/outputs/tail-bound-20261128-evidence.json` 保存实际命令、退出码、基点和检查前后SHA-256；`tail-bound-20261128-before.json` 保存编辑前指纹。本轮未启动HTTP服务、浏览器、Docker或真实模型；不将离线替身、历史浏览器流程或跳过项作为当前真实验收。来源仍unbound，视觉/完整无障碍未完成；Docker批准镜像/审批、模型额度和凭据轮换确认门禁不变。下一轮优先处理人工等待入口timeout有限值校验，lint存量另行收敛。

### 2026-11-27 18:24 上下文压缩有限迭代

本轮仅修改 `mas/web.py` 的上下文投影内部压缩和 `tests/test_web.py` 的纯内存边界测试，保留进入时全部既有改动。基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；目标文件两次指纹一致且未观察到打开句柄，未发现明确并行写入，采样不构成独占锁。

- 将 `while True` 改为按所有文本长度的 `bit_length` 之和加一次最终检查的有限循环；现有文本上限对应最多143次序列化。文本耗尽后元数据仍超限时抛出固定 `FOLLOWUP_CONTEXT_TOO_LARGE`，不输出历史正文。
- 新增4项纯内存回归：元数据最终恰为6000或6001字符，交叉空目标/1000个控制字符目标。确认精确边界返回、超限固定错误及耗尽时终止；模拟未来元数据增长，不扩大公开角色校验范围。
- 当前离线联合回归 **737 passed / 0 skipped（1.15s）**，包含旧只读UI导出器536项及定向201项；未启动HTTP服务、浏览器、Docker或真实模型。测试前后源码指纹一致。
- 首次运行隔离PATH遗漏已有Node，结果23 failed / 711 passed / 3 skipped；补入现成受管Node目录后重跑同一测试集得到上述通过结果。未安装软件，两次证据均保留。
- 仓库范围Ruff `E4,E7,E9,F,I` 仍失败23项（21 I001、2 F401）；旧UI JS语法、`git diff --check` 通过。56个Python文件源码扫描为 **8 MEDIUM（R7×2、R8×6）**，无新增豁免或规则改动；完整strict/hygiene未运行，strict门禁未满足。

证据：`.workbuddy/outputs/evidence-context-bound-20261127-1824.json` 和 `evidence-context-bound-20261127-1824-green.json`，含实际命令、退出码、HEAD及受测前后SHA-256。历史浏览器流程不计入本轮验收，来源仍unbound，视觉/无障碍与真实执行门禁不变。下一轮优先收尾尾队列的显式迭代上界，另行处理人工等待入口timeout有限值校验与lint存量；不开放审批/执行HTTP能力。

### 2026-11-27 17:22 R7/R8适用性审查

本轮完成3处循环与6处绝对路径告警审查，生产、UI、正式测试及扫描规则未改。基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；进入时14项tracked修改和3项untracked保留。未观察到项目可写文件句柄，受测前后及文档编辑前指纹一致；这些采样不构成独占锁。

| 告警 | 当前代码依据 | 保留边界与最小后续方案 |
|---|---|---|
| R7 `mas/web.py:92` | 生产调用传入有限审批时间与剩余预算的较小值；pump前后检查deadline、关闭和答复，等待最多50ms | 协作式deadline不能抢占阻塞pump/锁/回调；直接调用ask尚无有限timeout校验。后续可在入口拒绝非有限timeout，并用显式截止条件表达循环 |
| R7 `mas/web.py:383` | 同锁关闭接收后，最多64条已接收消息逐项出队；每次检查预算、关闭和停机 | 依赖受支持message入口和回调返回。后续可按截止队列数量限定迭代，并保留空队列终态提交语义 |
| R7 `mas/web.py:488` | 目标≤1000字符、最多12份产物各≤2000字符；每次最长文本减半，bit_length势函数初值≤142，最多143次序列化检查 | 四个合法角色、每角色≤17个提交名、文件名≤200字符使空文本骨架小于6000。后续可按势函数限定迭代，元数据过大时固定失败，避免未来扩展破坏终止性 |
| R8 Git remote / manifest / WorkspaceTools / MarkdownTools四处 | 绝对路径是非法输入，分别在打开仓库、访问检查目标、进入文件后端或父类dispatch前拒绝 | manifest测试会读取自己的合成manifest，但不读取其中的绝对路径；不可将全部tests自动豁免 |
| R8 backend异常两处 | 合成异常文本与stderr脱敏canary，不是被打开的文件 | 保留泄漏断言和固定错误；未来规则需区分文字用途与实际访问，不能靠改写字符串隐藏告警 |

定向离线测试 **197 passed / 0 skipped（0.16s）**，覆盖inbox、纯内存上下文压缩、收尾队列及路径拒绝/脱敏。夹具无需修复：类级`showcase = False`覆盖`__new__`构造场景。这些测试不是模型、Docker、浏览器或硬超时验收。

扩大至`mas bench scripts tests`的Ruff E4/E7/E9/F/I检查退出1：**23项（21 I001、2 F401）**；F401位于`mas/web.py:45`既有StudyRun/study_goal导入，本轮未顺手整理已有开发内容。旧UI JS语法与diff-check通过。56个Python文件仍 **9 MEDIUM**；仅采集scan_code，完整strict/hygiene未运行，strict代码阈值仍不满足。此前导出器限定lint通过不代表这次扩大范围通过。

证据：`.workbuddy/outputs/r7-r8-before-20261127.json`保存实际命令、结果、HEAD及SHA-256；复验入口为同目录`check-r7-r8-20261127.py`。下一轮优先将上下文压缩改为显式有限迭代并测试元数据超限失败；另行处理入口timeout、尾队列上界及lint存量。保留六处R8原样，不改规则、不加noqa。来源绑定、视觉/无障碍、Docker审批和live额度门禁不变，本轮未重跑导出536项或浏览器34项历史矩阵。

### 2026-11-27 16:08 只读导出验收收敛

本轮只同步五份状态文档，修正README当前状态仍引用516项的过时表述；生产、UI及正式测试未改。基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，保留进入时14项tracked修改和3项untracked。检查时项目句柄仅为cwd，未观察可写文件句柄；目标指纹及检查前后源码稳定，不构成独占锁。

| 验收项 | 状态与证据 | 保留边界 |
|---|---|---|
| 白名单投影、参数拒绝、未知值、文件身份及失败清理契约 | 本轮 `tests/test_ui_report.py` **536 passed / 0 skipped，0.94s** | 本机文件原语和确定性注入，不等于任意竞态或真实内核故障 |
| 导出器与旧只读UI浏览器链路 | 历史2026-11-26 23:08真实Chromium两视口34项流程通过；本轮核对导出器及UI三文件与该快照逐字节相同 | 未重跑浏览器；文件相同不证明可信来源绑定或环境相同 |
| 截图视觉复核 | 本轮读取两张既有PNG仍未返回可视内容，未完成 | PNG文件头有效不代表视觉通过；完整无障碍也未验收 |
| 代码质量 | 本轮限定Ruff E4/E7/E9/F/I、旧UI Node语法、diff-check通过 | 未运行全套测试或完整strict/hygiene |
| 源码规则 | 本轮56个Python文件仍9 MEDIUM（R7×3/R8×6） | strict代码阈值未满足；扫描exit 0仅代表采集完成 |
| 真实执行 | 本轮未运行Docker/live或检查daemon | 历史单次审批不继承；daemon、批准镜像、审批、额度及凭据轮换条件须分别满足 |

导出契约按现有范围收尾：固定父目录fd完成创建/替换/清理、按已读输入身份拒绝别名、最多16次排他创建、成功replace后释放临时名称责任。首次路径解析和目录内部写入者仍须可信；unlink失败可能残留投影，close失败不保证fd释放，CLI失败不代表尚未发布。来源仍为unbound；跨平台、断电持久性、包装失败叠加close失败及工作台Store恢复保留独立待办，不阻止记录已完成的有限契约。

证据：`.workbuddy/outputs/evidence-readonly-closeout-20261127-1608.json` 保留实际命令、HEAD、SHA-256和前后稳定性；本轮受测测试文件也与00:08证据相同。浏览器历史入口见下方23:08记录。无安装、镜像拉取、凭据操作、提交、推送、合并、部署或用户文件删除。

下一步：优先针对 `mas/web.py` 的3处R7逐一形成终止性证据和最小修复方案；另行判断6处R8测试负例的规则适用性，不为过门禁直接豁免。视觉条件恢复后审阅现有截图；产品或验收条件未变时，不重复浏览器矩阵，也不继续无边界扩展导出器故障组合。真实单Agent基线→隔离审批→多Agent对照→记忆消融仍按原门禁推进。

### 2026-11-27 00:08 清理失败契约补验

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；保留进入时14项tracked修改和3项untracked。两次目标指纹一致，同cwd旧shell未见可写项目句柄，不构成独占证明。
- 仅新增20项正式测试并同步五主文档，生产/UI未改。12项unlink失败覆盖TypeError/NotImplementedError/OSError、已有/缺失输出及父目录改名；8项目录close失败覆盖发布前后、已有/缺失输出及报错时fd已关闭/仍打开。
- 本轮基线516 passed（1.04s），改后 **536 passed / 0 skipped（1.12s）**；限定Ruff E4/E7/E9/F/I、旧UI Node语法、diff通过。两次检查各自源码指纹稳定。56源码仍9 MEDIUM（R7×3/R8×6），strict代码阈值未满足，完整strict/hygiene及全套未运行。
- unlink失败无路径回退，输入和旧输出保留、原目录临时投影残留、替代目录同名文件不动、父目录fd关闭。目录close报错只调用一次，固定脱敏；已发布输出不回滚，失败退出不能推断未发布。注入未释放fd由测试自身清理，不能宣称生产保证释放。
- 证据：`.workbuddy/outputs/evidence-cleanup-baseline-20261127-0008.json`、`evidence-cleanup-20261127-0008.json`，含实际命令、HEAD及SHA-256；HEAD仅为dirty基点。本轮是本机文件原语配合确定性故障注入，不替代真实内核故障、跨平台、持久性或执行门禁。
- 未重复浏览器矩阵，未执行Docker/live、凭据操作、安装、拉镜像或提交发布。下一步收敛只读导出验收清单并优先复核现有截图；来源绑定、完整无障碍、包装失败同时close失败和Store恢复仍待办。真实执行须满足daemon、审批、额度及凭据轮换门禁，历史批准不继承。

### 2026-11-26 23:08 当前目录实现与只读 UI 联合复验

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + 既有dirty；保留14项tracked修改与3项untracked。项目cwd的两个Node属于WorkBuddy Electron，检查窗口目标文件稳定，未发现持续外部写入；不宣称独占。
- 本轮未改生产、UI或正式测试。复用已审阅的独立浏览器脚本，补复制时哈希核验、所有成功解析请求的方法记录和两视口截图；修正README当前状态中已过时的“dir_fd尚未实现”。五主文档同步本轮结果，历史时点保留。
- 当前7文件快照：**516 passed / 0 skipped（0.78s）**；限定Ruff E4/E7/E9/F/I、旧UI Node语法通过。真实Chromium在1440×1000与390×844完成**34项检查（4项导出、29项浏览器、1项请求日志）**：canary剔除、重复参数拒绝且保留输出、未知/零值、筛选、键盘详情/返回、只读门禁、错误与伪通过声明失败关闭、恢复及静态白名单。
- 56个Python源码规则扫描仍9 MEDIUM（R7×3/R8×6）；strict代码阈值未满足，完整strict/hygiene及全套未运行。扫描exit 0只代表完成采集。另8项证据一致性核对通过，明确核对34项计数、实际预期退出码、7文件快照哈希、扫描重合文件、编辑前源码/文档及HEAD稳定，不合并成安全门禁通过。
- 证据目录 `.workbuddy/outputs/ui-browser-20261126-2308/`：`check.py`、`acceptance.json`（实际命令、HEAD、SHA-256及请求）、`security.json`、`consistency.json`、`closeout.json`及两张PNG。截图已生成，但当前读取未返回可视内容，不作为人工视觉验收。关闭命令/服务关闭调用成功返回，未独立证明进程退出与端口释放。
- 临时loopback服务只提供合成投影和旧UI白名单资源；`/api/jobs`返回404仅证明该测试服务拒绝路径，未改功能工作台接口。GET日志仅涵盖该服务收到且解析成功的请求，不是全局网络隔离证据。输入为合成数据、来源仍unbound；HEAD不能单独复现dirty快照。
- 未执行Docker/live、凭据操作、安装、拉镜像、提交/推送/合并/部署或删除用户文件。历史审批不继承，模型额度及凭据轮换门禁不变。下一增量优先补unlink能力缺失与close失败契约；来源绑定、完整视觉/无障碍、跨平台、持久性与Store恢复继续待办，无源码或验收条件变化时不重复本矩阵。

### 2026-11-26 22:28 创建前目录切换与输入别名回归

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，保留既有14项tracked修改与3项untracked。存在项目cwd进程，但基线至编辑前指纹无变化，未观察持续外部写入；指纹采样不构成独占锁。
- 仅新增 `tests/test_ui_report.py` 的8项实例并同步五主文档。4项在父目录open后/临时open前切换目录，交叉已有/缺失输出，确认原目录写入精确投影、替代目录输出和同名临时文件保留、同一dir_fd用于创建与替换、成功不unlink及两个fd关闭。
- 另4项在读入投影后建立输出硬链接，交叉输入路径是否换成新文件及旧输出存在/缺失；验证读取时fstat身份被传入并用于拒绝、临时名生成前退出、无replace/unlink、目录fd关闭、CLI固定脱敏及所有合成原内容保留。测试将已有输出改名保留以建立别名，不把测试注入的目录变更归因于导出器。
- 基线508 passed/0 skipped（0.81s）；改后 **516 passed/0 skipped（0.90s）**。限定Ruff E4/E7/E9/F/I、旧只读UI JS语法、diff-check通过；56个Python源码扫描9 MEDIUM（R7×3/R8×6），strict阈值未满足。全套、完整strict/hygiene及浏览器未运行。
- 最小环境复用 `check-export-success-20261124-2208.py`；证据 `.workbuddy/outputs/evidence-alias-baseline-20261126-2228.json`、`evidence-alias-20261126-2228.json` 含实际命令、完整HEAD和dirty文件SHA-256，两次stable=true；基线到验收仅测试文件变化。HEAD不能单独代表受测快照。
- 生产及UI未改，无HTTP接口变更、Docker/live、凭据操作、安装、拉镜像、提交推送合并部署或用户文件删除。本机真实文件原语与确定性交错不证明真实线程竞态、所有异步窗口、跨平台或断电持久性；身份检查后的目录内部条目仍须可信写入者。
- 下一轮优先导出器与旧只读UI浏览器联合复验；来源绑定、完整视觉/无障碍、unlink能力缺失、close失败及Store恢复仍待办，真实隔离和后续模型实验按原门禁推进。

### 2026-11-26 19:08 输出包装失败资源释放回归

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty；进入时14项tracked修改、3项untracked保留。发现项目cwd开发进程，检查窗口内未观察到持续外部修改；基线及改后验收前后指纹稳定，不构成独占锁。
- 仅新增 `tests/test_ui_report.py` 的16项实例并同步五份主文档。输出fdopen注入OSError/ValueError/KeyboardInterrupt/SystemExit，交叉覆盖已有/缺失输出和父目录是否改名。输入包装正常执行；确认实际输出fd被注入、禁止replace、仅以原目录fd执行一次unlink、两个fd均关闭为EBADF，原输入与旧输出保留，替代目录的输出及同名临时文件不变。普通异常固定脱敏，中断原样传播且函数边界无输出。生产及UI未改。
- 本轮基线 **492 passed / 0 skipped（0.80s）**；改后 **508 passed / 0 skipped（0.84s）**。限定Ruff E4/E7/E9/F/I、旧只读UI JS语法、diff-check通过。56个Python源码规则扫描仍9 MEDIUM（R7×3/R8×6），扫描exit 0不等于strict通过；完整strict/hygiene、全套及浏览器未运行。
- 复用已审查的最小环境检查脚本 `check-export-success-20261124-2208.py`；证据位于 `.workbuddy/outputs/evidence-fdopen-baseline-20261126-1908.json` 和 `evidence-fdopen-20261126-1908.json`，记录命令、HEAD及dirty文件SHA-256，二次运行各自stable=true。仅提交号不能复现受测快照。
- 本组使用真实本地文件原语配合确定性异常注入，不证明真实信号、所有异步窗口、close/unlink自身失败、跨平台行为或断电持久性。无Docker/live、凭据操作、安装、拉镜像、HTTP接口变更、提交推送合并部署或用户文件删除。
- 下一轮补创建前父目录切换与输入别名保护，再做旧只读UI和导出器浏览器联合复验；unlink能力缺失、close失败及可信目录内部写入者限制继续保留。真实隔离、单Agent基线、多Agent对照及记忆消融按原门禁推进。

### 2026-11-26 18:08 碰撞上限与能力缺失失败关闭回归

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6` + dirty，进入时14项tracked修改及3项untracked保留。项目cwd进程存在；基线运行前后、编辑前及修改后验收前后指纹稳定，未观察持续外部写入，不构成独占锁。本轮未改生产代码或UI。
- `tests/test_ui_report.py` 新增14实例，均覆盖输出存在/缺失：2项使用16个真实碰撞文件验证排他创建次数封顶、禁止replace/unlink、碰撞内容和输入不变、目录fd关闭；6项直接调用atomic_write，逐一移除O_DIRECTORY/O_CLOEXEC/O_NOFOLLOW，确认输出打开前抛ReportError；6项在stat/open/replace的dir_fd调用点注入NotImplementedError，确认实际进入注入、CLI固定错误、不走路径回退、无临时残留、目录fd关闭及输入/旧输出保留。缺失flag测试限定输出函数，不声称覆盖全CLI缺失flag行为。
- 本轮基线478 passed/0 skipped（0.88s）；修改后 **492 passed/0 skipped（0.88s）**。限定Ruff E4/E7/E9/F/I、旧只读UI JS语法、diff-check通过。56个Python文件规则扫描仍9 MEDIUM（R7×3/R8×6）；扫描完成不代表strict通过，完整strict/hygiene、全套和浏览器未运行。
- 最小环境验证沿用已审查的 `check-export-success-20261124-2208.py`；证据为 `.workbuddy/outputs/evidence-failclosed-baseline-20261126-1808.json` 与 `evidence-failclosed-20261126-1808.json`，包含命令、HEAD、dirty内容SHA-256及stable=true。提交号不能单独复现dirty快照。
- 无Docker/live、凭据操作、安装、镜像拉取、HTTP接口变更、提交推送合并部署或用户文件删除。合成失败注入不是跨平台真实能力缺失、真实隔离、断电或模型收益证明。
- 下一增量补创建前父目录切换、输入别名切换与输出fdopen失败，再做旧只读UI浏览器联合复验；unlink能力缺失、close失败及任意异步中断仍未获本组覆盖。目录内部写入者信任、来源绑定、完整视觉/无障碍、Store恢复和真实执行门禁继续保留。

### 2026-11-26 17:08 固定目录替换失败回归

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，进入时14项tracked修改及3项untracked全部保留。导出器已包含dir_fd及输入身份保护，历史“待实现”不再描述当前源码；本轮不认领这些已有实现。项目cwd进程存在但未观察到本轮持续外部写入，指纹稳定不构成独占锁。
- 修改仅限测试及五份主文档：旧替换失败替身改为明确接收dir_fd参数并断言实际进入一次，避免TypeError被main捕获造成假通过；新增2实例（旧输出存在/缺失），在fsync后切换父目录并制造新目录同名文件，再注入replace失败，验证原目录单次清理、输入与旧输出保留、新目录文件不动、文件和目录fd关闭。
- 当前基线476 passed/0 skipped（0.75s）；改后478 passed/0 skipped（0.90s）。限定Ruff E4/E7/E9/F/I、旧UI Node语法及diff-check通过。56源码扫描9 MEDIUM（R7×3/R8×6），采集exit 0不表示strict通过，完整strict/hygiene及全套未运行。只读独立复核未发现新增测试阻断问题。
- 复用 `check-export-success-20261124-2208.py` 的最小环境离线验收；`.workbuddy/outputs/evidence-dirfd-baseline-20261126-1708.json` 与 `evidence-dirfd-cleanup-20261126-1708.json` 记录命令、HEAD、dirty源码前后哈希且stable=true。对应收尾记录为 `closeout-dirfd-20261126-1708.json`；提交号单独不能定位dirty受测版本。
- 本轮未运行浏览器、HTTP、Docker/live，未操作凭据、安装、拉镜像、提交推送合并部署或删除用户文件。真实隔离和付费实验门禁不因合成测试通过而解锁。
- 下一增量：补16次碰撞及能力缺失的失败关闭/不回退契约，再补创建前父目录切换、输入别名切换和输出fdopen失败；随后复验导出器与旧只读UI。目录内部条目替换仍须可信写入者，来源绑定、完整视觉/无障碍、Store恢复、多Agent对照及记忆消融仍未解决。

### 2026-11-25 19:24 输入包装中断资源释放回归

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`；进入时14项tracked修改及3项untracked保留。项目cwd存在WorkBuddy及其Node子进程、遗留shell/read进程，未以存在进程直接推断写入；两次目标采样未变，验收前后及文档编辑前92项指纹一致，不构成排他锁。10:39收尾曾观察到外部UI修改，当轮结果只适用于其受测快照，本轮不复用为当前证据。
- 仅扩展 `tests/test_ui_report.py` 既有fdopen测试：新增KeyboardInterrupt/SystemExit × 输出存在/不存在共4实例；确认同一个异常对象传播、调用边界stdout/stderr为空、实际descriptor为EBADF、输入及旧输出保留。所有8个包装失败实例增加atomic_write不得调用的守卫。生产源码、UI与HTTP接口未改；没有产品修复或red阶段。
- 本轮 `tests/test_ui_report.py` **476 passed / 0 skipped（1.46s）**；Ruff `E4,E7,E9,F,I`、旧UI `node --check ui/app.js` 与diff-check通过。56个Python文件代码扫描仍 **9 MEDIUM（R7×3/R8×6）**；扫描exit 0仅表示完成，strict代码阈值未满足，完整strict/hygiene与全套未运行。
- 复用已审查 `check-export-success-20261124-2208.py`，最小环境运行，证据 `.workbuddy/outputs/evidence-interrupt-20261125-1924.json` 记录命令、HEAD和前后指纹；dirty文件哈希才定位受测版本。未运行浏览器、HTTP、Docker/live，未操作凭据、安装、拉镜像、提交、推送、合并、部署或删除用户文件。
- 本组在包装函数调用点确定性抛出异常，不是真实信号/任意异步窗口或close失败证明；调用边界无输出不保证上层解释器不会显示未处理异常。目录描述符实现、输入别名保护、来源绑定、完整视觉/无障碍、Store恢复及真实执行门禁仍待办。下一增量优先按00:08设计实施dir_fd，并保留可信目录内部写入者前提。

### 2026-11-25 10:39 已有输入描述符修复独立验收

- 基点 `4641ce36d0cd30020547e221116bb3e47fbb8fe6`，进入时9项tracked修改及未跟踪 `mas/study.py` 全部保留。两个已观察项目cwd Node的父进程为WorkBuddy Electron；90项源码/文档指纹在验收前后及文档编辑前一致，未观察持续外部写入，不构成排他锁。
- 审阅既有 `read_report`：fdopen成功才转移descriptor所有权，失败时关闭原descriptor并重新抛出。已有4项回归检查OSError/ValueError、已有/缺失输出、EBADF、源内容及旧输出保留和固定错误。此次未编写该修复或新增测试，也未重跑历史red阶段。
- 当前整份 `tests/test_ui_report.py` **472 passed / 0 skipped（1.59s）**；限定Ruff `E4,E7,E9,F,I`、旧只读UI `ui/app.js`语法和diff-check通过。54个Python文件代码规则扫描 **9 MEDIUM（R7×3/R8×6）**，未达到strict代码阈值；完整strict/hygiene、全套、浏览器及真实执行均未验收。扫描退出0表示采集成功，不代表strict通过。
- 复用已审查 `.workbuddy/outputs/check-export-success-20261124-2208.py`，最小环境运行；本轮证据 `.workbuddy/outputs/evidence-fdopen-20261125-1039.json` 记录命令、结果、完整HEAD与前后指纹。当前dirty源码指纹才定位被测内容，HEAD不能单独代表本轮版本。
- 本轮仅同步五主文档并产出验收记录。`atomic_write`仍为路径实现，目录切换、临时名称复用和断电持久性限制不变；BaseException资源清理分支并非都已测试。下一轮按00:08设计实现目录描述符及输入别名保护，并更新相应失败/碰撞回归；可信来源、完整视觉/无障碍及Store恢复继续待办。
- 未启动功能工作台或审批/执行HTTP接口，未读凭据/原始转录、探测daemon、运行Docker/live、安装、拉镜像、提交、推送、合并、部署或删除用户文件；历史单次批准、模型额度和凭据轮换门禁未改变。

### 2026-11-25 00:08 导出目录描述符设计

- 新HEAD `33efc284490b73cf6b766c6e9fffb66703ca1b66`，进入时工作树干净；既有未提交改动已由其他工作纳入新提交，本轮未提交或查询远端。项目cwd的两个Node归属WorkBuddy Electron，未观察持续外部写入；验收87项源码/文档指纹一致，不构成排他锁。
- 本轮完成architecture顶部设计：固定打开的父目录对象，创建/stat/replace/cleanup使用同一dir_fd；首次祖先解析及目录内写入者仍需可信。稳定符号链接祖先保持兼容，成功定位于固定目录对象而非保证原路径不变。输入fstat身份与固定目录目标比较、有限16次排他创建、失败所有权及无路径回退等均为待实现契约。
- 新增独立探针文件 `.workbuddy/outputs/test_dirfd_contract_20261125_0008.py`，私有合成目录进行真实本机文件操作：4项父目录切换后的创建/replace/unlink（含同名文件保留），2项O_EXCL普通/符号链接碰撞拒绝，1项目录内部临时名称替换负对照。**7 passed / 0 skipped（0.03s）**；负对照证实dir_fd不能固定临时条目身份，不把原语通过称为生产修复。
- 既有 `tests/test_ui_report.py` **468 passed / 0 skipped（1.53s）**；限定Ruff `E4,E7,E9,F,I`、旧UI JS语法及diff-check通过。53源码扫描仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过，未执行完整strict/hygiene或全套。没有red阶段，生产/正式测试/UI不变。
- 复现脚本 `check-dirfd-20261125-0008.py` 复用同目录已审查 `check-export-success-20261124-2208.py` 的最小环境、命令执行及指纹函数；新证据路径拒绝覆盖并传播失败/指纹变化。证据 `.workbuddy/outputs/evidence-dirfd-20261125-0008.json`。仅macOS原语探针；Linux、真实并发/恶意写入者、所有错误分支资源释放及持久性均未验收。
- 同步五主文档，README修正“仍有上轮未提交改动”的过时描述，远端/CI仅保留为历史记录不复验。下一轮实现上述输出加固及输入别名保护，先补确定性回归；可信来源、完整视觉/无障碍、Store恢复继续待办。
- 未启动浏览器/HTTP、探测daemon、运行Docker/live、读取凭据/敏感转录、安装/拉镜像、提交/推送/合并/部署或删除用户文件；历史Docker单次审批不授权本轮重跑，额外模型额度与凭据轮换门禁未改变。

### 2026-11-24 23:08 导出目录信任契约

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；既有43项tracked修改及5项untracked保留。项目cwd进程为WorkBuddy Electron及其Node子进程；7个编辑目标二次采样稳定，未观察持续外部写入，不构成排他锁。
- 仅补 `atomic_write` docstring及输入/输出CLI help，明确文件本身拒绝符号链接不等于祖先拒绝：父目录及祖先须可信且稳定。没有修改I/O算法或实现目录竞态修复。
- 新增5个实例：稳定符号链接祖先输入/输出两例；fsync后、replace前切换父目录两例；help前提声明一例。切换后原目录临时投影残留：新目录无同名临时文件时返回1；若复用同名文件，当前实现可返回0并将该文件作为输出。仅在pytest私有合成目录执行真实文件操作与确定性注入，明确记录不可信目录下的限制，不把危险行为当作安全保证。
- 本轮投影/Node契约 **468 passed / 0 skipped（1.56s）**；限定Ruff `E4,E7,E9,F,I`、旧UI JS语法、diff检查通过，验收87项指纹稳定。53源码扫描仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过；扫描退出0不表示strict通过，完整strict/hygiene及全套未跑。独立只读复核无阻断发现。
- 证据 `.workbuddy/outputs/evidence-20261124-2308-directory-contract.json`；复用已审查的 `check-export-success-20261124-2208.py`，传入新证据路径即可重跑且拒绝覆盖。历史浏览器结果不计本轮，本轮无浏览器/HTTP/Docker/live、凭据、安装、拉镜像或提交发布操作。
- 下一步设计基于目录描述符的创建/替换/清理与目录身份契约，明确祖先解析和平台支持范围后再实现；重复lstat并不能消除TOCTOU。当前不支持不可信或并发变动目录，也不承诺目录fsync/断电持久性。可信来源绑定、完整视觉/无障碍和Store恢复继续待办。

### 2026-11-24 22:08 导出成功后的临时路径释放

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；43项tracked修改及5项untracked保留。本轮只改导出器成功替换后清理、补4项测试、同步五主文档。进程检查限定命令名/cwd，源码两次指纹一致；验收前后87项指纹稳定，采样不构成排他锁。
- `atomic_write` 在 `os.replace` 正常返回后将 `temporary` 置None，不再unlink已消耗的临时路径。避免成功输出因多余清理报错而返回失败，也避免删除该路径随后创建的独立文件。替换前失败仍沿用原单次清理及脱敏错误，不自动重试。
- 新增4实例：成功替换后清理拒绝/临时路径复用 × 输出已有/缺失。真实replace配合确定性交错，断言退出0、输出精确等于白名单投影、输入不变、不调用unlink、复用文件保留。修复前 **4 failed / 459 deselected（0.18s）**；修复后整份投影/Node契约 **463 passed / 0 skipped（1.70s）**。
- 限定Ruff `E4,E7,E9,F,I`、旧UI JS语法和diff-check通过。53源码规则扫描仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过，未执行完整strict/hygiene或全套。独立只读复核未发现新增阻断问题。
- 输出目录及其祖先仍须可信、稳定；当前路径式检查/替换未锁定父目录身份，未新增目录fsync，替换前失败清理竞态仍未解决。本轮不是恶意目录、真实线程竞态、真实权限故障、断电持久性或异步中断证明，也不外推到工作台Store。
- 证据 `.workbuddy/outputs/evidence-export-success-20261124-2208-{red,green}.json`，复现脚本 `check-export-success-20261124-2208.py` 接受新证据路径并拒绝覆盖。下一步独立定义父目录信任及路径变更契约；来源绑定、完整视觉/无障碍和Store恢复继续待办。
- 无浏览器/HTTP/Docker/live、凭据/敏感转录读取、安装、拉镜像、提交/推送/合并/部署或用户文件删除；未将历史运行结果作为本轮验收。

### 2026-11-24 21:08 导出清理失败边界

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty，43项tracked修改和5项untracked保留；本轮仅新增6项测试及同步五主文档，生产实现/UI未改。进程检查只读cwd/可执行文件名，不读取参数或环境；编辑前测试指纹一致，验收前后87项源码/文档一致，未观察持续写入，采样不构成排他锁。
- `tests/test_ui_report.py` 新增部分写入/fsync/replace失败叠加unlink PermissionError × 输出存在/不存在。验证固定脱敏stderr、exit 1、输入不变、旧输出保留或仍不存在、一次清理无重试、残留临时文件及已关闭描述符；完整残留与白名单投影精确相等，部分残留为合成JSON前缀，原始transcript canary不进入残留。
- 实测 **459 passed / 0 skipped / 1.60s**；限定Ruff `E4,E7,E9,F,I`、旧UI JS语法及diff-check通过。53源码扫描仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过；未运行完整strict/hygiene或全套。扫描exit 0仅表示完成。
- 现有代码已满足这些断言，无产品修复及red阶段。清理失败仍可能遗留部分或完整投影；固定错误不向调用者证明清理成功。仅合成异常、顺序执行和临时目录，不代表真实权限故障、所有字段绝无敏感内容、目录竞态、断电持久性或替换成功后清理异常的完整语义。测试残留保留于本轮合成工作区，不删除用户文件。
- 证据 `.workbuddy/outputs/evidence-export-cleanup-20261124-2108.json`；复现脚本 `check-export-cleanup-20261124-2108.py` 接受新证据路径、拒绝覆盖，使用最小子进程环境并传播失败/指纹变化。
- 下一步优先审查成功replace后的清理调用语义与输出目录信任边界，再决定是否需要最小修复；可信来源/完整视觉、Store恢复及执行门禁仍待办。本轮无浏览器/HTTP/Docker/live、凭据/敏感转录读取、安装、拉镜像、提交/推送/合并/部署或用户文件删除；历史浏览器/Docker/live结果不计本轮验收。

### 2026-11-24 20:08 导出替换前故障契约

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；43项tracked与5项untracked既有改动保留。编辑前两次63项指纹相同，验收前后及文档同步前87项指纹相同，未观察持续外部写入；采样不构成排他锁。进程检查只输出脱敏标识，未调用已有服务。
- 仅在 `tests/test_ui_report.py` 新增4项参数化实例：部分JSON写入后抛错、临时文件fsync抛错，各覆盖输出已存在/不存在。验证不调用replace、输入字节不变、旧输出完整保留或输出仍不存在、临时文件清理和固定脱敏stderr。产品导出器与两套UI均未改。
- 实测 `tests/test_ui_report.py` **453 passed / 0 skipped / 1.65s**，包含已有Node契约；限定Ruff `E4,E7,E9,F,I`、旧UI JS语法及diff-check通过。53源码扫描 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过；未跑完整strict/hygiene或全套。扫描exit 0仅表示完成。
- 故障由测试注入，使用合成报告和临时文件；不代表真实磁盘故障、断电持久性、父目录fsync、并发路径替换或清理自身失败验收。没有产品缺陷修复，故不制造red阶段。此前浏览器结果不计本轮。
- 证据 `.workbuddy/outputs/evidence-export-io-20261124-2008.json`，复现脚本 `check-export-io-20261124-2008.py` 使用最小环境、拒绝覆盖证据并传播失败/指纹变化；收尾证据另存 `evidence-export-io-20261124-2008-closeout.json`。
- 下一步可独立审查输出目录/清理失败边界，或来源可信绑定与完整视觉/无障碍；Store缓存/磁盘及调度恢复仍待办。不重复同一UI矩阵，不扩大执行权限。本轮无浏览器/HTTP/Docker/live、凭据/敏感转录读取、安装、拉镜像、提交/推送/合并/部署或用户文件删除。

### 2026-11-24 19:08 终态写入失败的进程内状态契约

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty，进入时43项tracked修改、5项untracked全部保留。修改 `mas/web.py` 和既有 `tests/test_web_receipt_cutoff.py`，同步五主文档。仓库cwd检查及编辑目标两次指纹未观察外部变化；验收前后87项源码/文档稳定，不构成排他锁。
- `_finish_job` 在应用锁内只尝试一次终态 `store.status`；写入异常不再进入第二次失败写入，改为宿主固定 `STATE_PERSISTENCE_UNKNOWN`、failed/passed=False，保留pending/unknown消息计数。finally仍关闭inbox、清理running。中间状态写入不在该单次终态保证内。
- `state()` 仅对故障job投影 `status=failed`、`stored_status`、`persistence_status=unknown`；不修改Store快照。stored_status仅为Store内存缓存，不是磁盘事实。故障job拒绝message/answer/followup；成功路径不增加上述状态字段，正常followup条件保留。未新增HTTP入口，未修改UI。
- 底层 `_commit` 可在replace之后、目录fsync期间失败，因此不宣称落盘失败/成功，不自动补写或重放。Store缓存/磁盘仍可能遗留running或终态，内存标记不跨重启；调度器、启动/关闭及中间状态失败恢复未解决。真实磁盘故障、重启、线程交错与阻塞硬超时不在本轮验收内。
- 调整2项旧特征断言、新增8实例。red **9 failed / 27 passed（0.27s）**，其中1项字段缺失；初次green **36 passed（0.11s）**。独立静态复核无阻断问题，按建议补投递抛错+终态写入失败组合，最终 **37 passed（0.11s）**；既有inbox/pump **27 passed / 106 deselected（0.16s）**，均0 skipped。全部使用内存Store/session/Budget替身，直接调用state投影，不启动服务器或后端。
- 限定Ruff `E4,E7,E9,F,I`、diff-check通过；53源码扫描仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过，未执行完整strict/hygiene CLI或全套。扫描exit 0仅表示完成。
- 证据 `.workbuddy/outputs/evidence-persistence-20261124-1908-{red,green,final}.json`；复现脚本 `check-persistence-20261124-1908.py` 拒绝覆盖已有证据、最小环境并传播失败/哈希变化。下方旧状态保留为历史。
- 下一步独立审查Store提交后的缓存/磁盘不确定性及调度恢复契约，不直接扩大真实运行。可信来源、完整视觉/无障碍、Docker批准镜像和执行门禁、额外live许可继续保留。本轮无HTTP/浏览器/Docker/live、凭据/敏感转录、安装、提交/推送/合并/部署/删除操作。

### 2026-11-24 18:08 已有消息计数独立复验收尾

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；保留43项tracked修改与5项untracked。发现 `mas/web.py`、`tests/test_web_receipt_cutoff.py` 已有17:20–17:23计数改动，而文档仍停在16:08；本轮不改产品、正式测试或UI，只独立复验并同步五主文档。进程cwd检查、目标两次指纹与验收前后87项源码/文档哈希未观察持续外部变化；续接编辑前再次一致，不构成排他锁证明。
- 已有实现由宿主生成两个字段：`pending_message_count` 为快照时仍未出队数量；`message_delivery_unknown_count` 在callback前累加、正常返回减回、异常保留，支持worker内重入。结果先深拷贝SAFE_RESULT字段，再加宿主计数；会话伪造同名字段和白名单外消息正文不能覆盖或进入结果。正常返回/unknown为零不等于真实送达，不能据此推断全部SAFE_RESULT内容均无敏感信息。
- 本轮实际执行 `tests/test_web_receipt_cutoff.py`：**29 passed in 0.10s / 0 skipped**；`tests/test_web.py -k "test_message_batch or test_inbox_"`：**27 passed / 106 deselected in 0.15s / 0 skipped**。覆盖未出队/异常未知分离、会话伪造计数、重入和存储失败等现有回归。新增的11个计数实例属于本轮开始前已有工作，不归为本轮新增；不使用17:08旧red/green证据替代本轮结果。
- 内存Store/session/固定Budget替身，不构造真实应用或Store，不启动模型/工具/HTTP；确定性交错不是实际线程并发、真实时钟或持久化验收。独立审查确认停止路径不生成新结果计数；计数不持久化、不支持重启恢复或自动重放。连续store.status失败可使第二次异常外逸，finally清理后可能遗留running记录，留待独立状态契约切片；不承诺阻塞callback/锁/fsync硬超时。
- `mas/web.py`、计数测试和本轮复现脚本的限定Ruff `E4,E7,E9,F,I` 通过；diff-check通过。仅调用 `python_files()`/`scan_code()`：53 Python文件仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过。扫描exit 0只代表完成，未执行完整hygiene/strict CLI或全套，未修改规则或加豁免。
- 本轮证据 `.workbuddy/outputs/evidence-counts-closeout-20261124-1808.json`；脚本 `.workbuddy/outputs/check-counts-closeout-20261124-1808.py`，最小子进程环境、禁用插件自动加载与缓存，拒绝覆盖既有证据，传播子命令失败或哈希变化。重跑须复制脚本并改新证据文件名，不覆盖本轮记录。
- 未重复旧只读UI浏览器矩阵，未运行HTTP/浏览器/Docker/live或付费实验，未读取凭据/敏感转录，未安装/拉镜像/提交/推送/合并/部署/删除。后续优先用纯内存故障注入定义连续存储失败的状态一致性契约；可信来源绑定、完整视觉/无障碍、真实Docker批准镜像与执行门禁、额外live许可继续保留。

### 2026-11-24 16:08 尾循环出队前预算兜底

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；保留43项tracked修改及5项untracked。只修改 `mas/web.py` 尾循环6行、既有 `tests/test_web_receipt_cutoff.py` 增补8实例及五主文档；不改UI/导出器/HTTP入口。进程工作目录检查及目标两次指纹未见持续外部写入，测试前后、文档编辑前指纹一致；这些观察不构成排他锁。
- 在既有 stopping 检查及失败/空队列终态判断之后，每次出队前增加 inbox.closed 与原共享 Budget.remaining_seconds 检查。不重置deadline，未出队消息按FIFO留在内存、不自动重放；异常沿用固定 JOB_FAILED。stopping仍走既有退出语义，不凭空提交新结果；人工回答通道不因接收截止而提前关闭。
- 新增8实例覆盖预算/关闭/停止在首项前及一次回调后出现，以及空尾队列的completed/failed结果。修复前 **4 failed / 14 passed in 0.11s**，四项均复现预算或关闭后仍投递余项；停止检查原已存在。修复后 **18 passed in 0.09s / 0 skipped**；既有inbox/pump **27 passed / 106 deselected in 0.15s / 0 skipped**。均为纯内存Store/session/Budget替身，不是真实线程、持久化、HTTP或执行验收。
- 三文件限定Ruff `E4,E7,E9,F,I`、diff-check通过。53 Python源码scan_code仍 **9 MEDIUM（R7×3/R8×6）**；strict代码阈值仍未通过，未跑完整hygiene/strict CLI或全套。不修改规则或新增豁免；扫描命令exit 0只代表扫描完成。
- 独立只读审查未发现新增阻断问题；应用锁→邮箱锁顺序与既有路径一致，callback不持两锁。仍不保证检查至调用原子性、单次阻塞可抢占、锁/持久化硬超时；空队列不补预算检查，末项回调耗尽预算不会由本层新增后置校验。真实Budget时钟/真实并发和人工审批集成未覆盖。
- 证据 `.workbuddy/outputs/evidence-tail-20261124-1608-{red,green}.json`，脚本 `check-tail-20261124-1608.py`；拒绝覆盖既有证据，包装脚本传播子命令失败或指纹变化，但不把源码扫描结果当strict通过。首次误发无变化编辑被拒绝、无文件变化，不计测试失败。
- 本轮不重复上轮UI矩阵；无浏览器、HTTP、Docker/live、模型额度使用、凭据/敏感转录、安装/拉镜像、提交/推送/合并/部署/删除操作。下一步单独定义并验证固定白名单余项计数，区分未出队与已出队投递状态未知；可信来源绑定、完整视觉/无障碍和真实执行门禁继续保留。

### 2026-11-24 15:08 消息接收截止子切片

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；43项既有tracked修改及原4项untracked全部保留，新增 `tests/test_web_receipt_cutoff.py`。续接目标源码与red指纹一致；green前后源码/文档稳定，文档编辑前再次一致。未观察明确持续外部写入，不构成排他锁。
- `mas/web.py` 增加进程内 `receiving_messages`；主协作返回后持应用锁关闭，except/finally也持锁关闭，`message()` 同锁拒收。线性化点是持锁赋值，返回到取得锁间先成功入队仍属截止前。Store仍ACTIVE且可读取时返回 `MESSAGE_RECEIPT_CLOSED`；既有终态校验优先。未新增/开放HTTP入口，未改变人工answer条件或提前关闭inbox。
- 截止前有限余项沿用FIFO/锁外callback；返回失败或异常保留未出队项，不自动重放。仅完成09:11设计的接收截止子切片，尾循环逐项原deadline兜底、停止检查增强、白名单余项计数留下一轮；没有硬超时、全消息送达或exactly-once保证。
- red **10 failed in 0.14s**：其中非零FIFO及Store提交失败用例复现旧行为仍接收；其余部分因新字段缺失而失败，不全算行为复现。green **10 passed in 0.08s / 0 skipped**；既有inbox/pump **27 passed / 106 deselected in 0.15s / 0 skipped**。内存Store、session和固定Budget，不构造应用/真实Store、不启动服务/模型/工具；确定性交错非真实线程调度。
- `mas/web.py`、新测试及复现脚本 Ruff `E4,E7,E9,F,I` exit 0；diff-check exit 0。53 Python源码scan_code仍 **9 MEDIUM（R7×3/R8×6）**，strict代码阈值未通过，未执行完整hygiene/strict CLI，未放宽规则。扫描命令exit 0只代表扫描完成。
- 独立静态审查未见明确新增缺陷；人工通道用例只检查inbox生命周期，不是实际答复验收；同锁用例只验证关闭赋值持锁，非并发接收证明。未覆盖真实持久化/提交生效后报错、重启恢复、尾投递人工/审批集成；既有初始化在try之前、HTTP固定错误默认为400等边界未改。
- 证据 `.workbuddy/outputs/evidence-cutoff-20261124-1508-{red,green}.json`；复现脚本 `check-cutoff-20261124-1508.py`，既有路径拒绝覆盖。包装脚本本身不传播子命令失败，须核对JSON每项exit_code；本轮green五项均0，不能把red包装exit 0误读为通过。重跑应先复制脚本并改用新证据文件名。
- 同步README/HANDBOOK/architecture/plan/decisions；旧记录保留为当时状态。不重复上轮449/34矩阵，不计为本轮通过；未做全套、浏览器、HTTP、Docker/live或付费实验，未读取凭据/敏感转录，未安装/拉镜像/提交/推送/合并/部署/删除。
- 下一步在安全编辑条件下补尾循环预算耗尽/停止与余项保留回归，再实现外层兜底和固定白名单计数；真实执行、可信来源绑定及完整视觉/无障碍仍按门禁推进。

### 2026-11-24 14:08 导出器与只读 UI 联合复验

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + dirty；43项tracked修改、4项untracked均保留。未修改产品或正式测试；新增独立验收脚本并同步五份主文档。7个输入文件和5文档验收首尾、续接编辑前哈希均一致，未观察目标变化；不是排他锁或期间绝无短暂改动的证明。
- 白名单快照运行 `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py`：**449 passed in 1.61s / 0 skipped**。显式已有Node路径并禁用pytest插件自动加载；三Python文件限定Ruff `E4,E7,E9,F,I`、旧UI `node --check ui/app.js` exit 0。独立脚本同规则Ruff及工作树diff-check也通过。
- 真实Chromium视口1440×1000、390×844，使用合成报告：**34项高层检查通过**，即29项浏览器检查、1项私有canary未投影、3项重复CLI选项拒绝且报告哈希不变、1项GET日志检查。三条CLI exit 1为预期拒绝，其余四条命令exit 0；这些数量不等于底层assert数量。
- 浏览器覆盖摘要未知值/显式零、搜索/状态筛选/空状态、Enter详情与返回焦点、四项只读门禁、导入gate passed/损坏JSON/缺失报告整体拒绝及恢复。整页横向溢出仅在门禁视图检查。临时静态服务的docs/script/API三路径404验证不是工作台API验收。
- 脚本记录专用浏览器与临时静态服务关闭；源文件/文档首尾一致。续接时后台任务句柄不可查询，直接核验已完成的acceptance.json、命令退出码、检查计数和当前文件哈希，未重跑或覆盖证据。GET日志仅记录该服务GET请求，不证明全局网络隔离。
- 独立静态审查指出脚本初始化在try之前，清理异常也可能阻断证据落盘；本次成功落盘不证明所有失败分支可恢复。复跑须使用新目录及唯一session，现目录拒绝覆盖。证据 `.workbuddy/outputs/ui-browser-20261124-1408/{acceptance.json,check.py}`，快照保留于其snapshot目录。
- 未做全套、完整strict/源码扫描、功能工作台HTTP、Docker/live或付费实验；上轮9 MEDIUM（R7×3/R8×6）是历史未解决状态，不作为本轮扫描。没有凭据/敏感转录读取、安装、拉镜像、提交、推送、合并、部署或删除用户文件。
- 本轮闭合上轮解析修复后的浏览器链路，不再重复扩张相同矩阵。下一步在安全编辑条件下补消息接收截止的确定性交错/失败回归，或独立可信来源绑定/视觉审阅；完整无障碍、真实执行和额度门禁均未解锁。

### 2026-11-24 13:08 导出器重复参数拒绝

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + 43项既有tracked修改、4项untracked，保留未提交。本轮仅修改导出器、其测试和五份主文档；既有注释英文化不是本轮变更。续接时五个目标文件与red证据一致，green前后指纹稳定；未观察目标文件外部变化，不是排他锁。既有服务未调用或重启。
- `SingleValueAction` + `default=argparse.SUPPRESS` 拒绝重复 `--report/--out/--commit`，包括同值重复；仍为必填、禁止参数缩写，错误不回显参数。解析失败发生于输入/输出文件检查前，白名单投影、原子输出及固定门禁不变。
- 新增12项合成实例：三选项 × 同/异值 × 重复项等号/空格写法；合法异值commit避免被格式校验掩盖。修复前 **12 failed / 437 deselected，0.31s**，均在错误进入输出exists检查时被拦截。最初探针替换共享Path方法导致pytest内部错误（exit 3），已用monkeypatch.context限制补丁生命周期；初次证据保留，不计作有效red。
- 修复后 **449 passed in 1.69s / 0 skipped**，两个Python文件Ruff `E4,E7,E9,F,I`、旧UI Node语法和diff-check均exit 0。五文件前后SHA-256一致。此为本地合成报告与Node契约，不是浏览器或真实后端验收；未跑全套。
- 52个Python源码scan_code仍 **9 MEDIUM（R7×3/R8×6）**，普通/strict代码阈值阻断0/9，扫描前后哈希一致。未执行完整hygiene/strict CLI，不能称strict通过，未放宽规则或新增豁免。
- 独立只读审查未发现本次解析/异常边界缺陷；新增测试不穷举首次等号写法、参数排列，也未拦截所有底层I/O。当前无调用入口绕过解析的声明；不将测试计数当完备证明。
- 证据位于 `.workbuddy/outputs/evidence-export-arguments-20261124-1308-{red,red-verified,green,security}.json`；复现脚本 `check-export-arguments-20261124-1308.py`。保留失败证据，已有证据路径拒绝覆盖。
- 下一步：在独立安全条件下补旧UI完整视觉/无障碍及可信来源绑定；消息接收截止设计仍未实现，后续先补确定性交错/失败回归。Docker/live/同预算对照/记忆消融按门禁推进，不继承历史许可。本轮没有浏览器、HTTP、Docker/live、凭据或敏感转录操作，没有安装、拉镜像、提交、推送、合并、部署或删除用户文件。

### 2026-11-24 09:11 消息接收与终态契约收尾

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + 43 项既存 tracked 修改、3 项 untracked。86 个源码/文档两次采样一致，验收 89 项指纹稳定；未观察持续写入，非排他锁。生产、正式测试、UI 与接口均未改；新增独立离线契约测试及复现脚本。
- 当前接收契约：校验通过且记录为 ACTIVE、内存 job 存在、队列有空位时，在应用锁内深拷贝入队；成功仅表示接收，既不保证投递，也不保证任务通过。64 是瞬时容量，满队列拒绝不改变原 FIFO；相同 payload 可重复入队，不提供幂等或 exactly-once。queued 用例人为保留内存 job，只验证条件分支，普通排队任务尚未创建 job 时不可据此推定可接收。
- 正常完成的判空及终态写入与接收共锁；持续新消息可延迟判空，当前没有 run_group 返回即关闭接收的独立截止点。失败/异常/成功终态后拒绝新接收；关闭依赖 store 成功提交 interrupted 才拒收。本轮未验证持久化失败、真实线程交错或重启。
- 已接收余项在失败/停止时可留在进程内队列，当前 worker 不自动重试已出队项或排空余项；没有逐消息回执、持久化恢复和自动重放保证。已出队回调不能取消。任务 completed 与 passed 分开，采用最后返回结果的安全白名单投影；不能将任务终态解释成每条消息成功。
- 本轮实际 **12 passed in 0.06s / 0 skipped**；限定 Ruff `E4,E7,E9,F`、diff-check 通过。52 Python 源码 scan_code 仍 **9 MEDIUM（R7×3/R8×6）**，strict 代码阈值未通过；未运行完整 hygiene CLI、全套、浏览器、Docker/live 或 HTTP。纯内存 session/store 为替身，不是真实执行验收。
- 独立静态复核确认主体契约，指出 queued/真实 store 提交及重启边界；已写入上述限制。复核对 latest 断言覆盖不足的疑问经主代理核对：用例精确比较新结果的 calls=1/tokens=2/elapsed_s=0.25，初始值为 0/0/0.125，故覆盖结果替换；未覆盖嵌套对象别名隔离。
- 证据位于 `.workbuddy/outputs/evidence-receipt-20261124-0911.json`，复现脚本 `check-receipt-20261124-0911.py`，测试 `test_receipt_contract_20261124_0911.py` 依赖上轮 `test_drain_audit_20261124_0811.py` 的纯内存 fixture。历史其他用例不计本轮数量。
- 下一实现切片：新增进程内接收截止标志，在 run_group 返回后持应用锁关闭接收；只处理截止前的有限余项，并在逐项出队前检查原共享 deadline/停止。失败、异常、截止预算耗尽时保留未出队项，不自动重放；仅聚合固定白名单计数说明余项，禁止暴露消息文本，避免将 completed 解释成全部投递成功。**该设计尚未实现**，需要先补确定性交错/失败回归，不新增 HTTP 或自动恢复执行，不以固定64次截断替代语义。


### 2026-11-24 08:11 完成后排空边界与只读 UI 复验

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + 43 项既存 tracked 修改、3 项 untracked；采样期间及文档编辑前 86 项源码/文档稳定，非排他锁。生产代码和正式测试未改；本轮新增离线审查脚本和证据位于 `.workbuddy/outputs/`。
- 纯内存排空特征测试 **8 passed / 0 skipped**：有限补入可累计处理 65 条，64 仅为瞬时队列容量；正常完成判空与接收共用应用锁，终态后拒绝新消息；失败/异常可留下已接收未投递消息。停止插入出队与回调之间时，已出队调用仍发生；该测试为确定性交错替身，不是真实线程竞争。
- 默认 `CollaborationSession.post_message` 在消息前后检查原共享 deadline，completed 后超时返回 failed/BUDGET_EXCEEDED；角色 dispatch 另受累计上限控制。不能用忽略预算的替身推断默认实现无限循环。Web 公共入口只接受四角色，human-only 在入队前拒绝；无新 result 保留旧 elapsed_s 仅在合成替身中验证，不宣称为当前公共入口缺陷。
- 旧只读 UI 投影/Node 联合回归首轮 **23 failed / 411 passed / 3 skipped**，原因是检查脚本最小 PATH 未包含已安装 Node。补入 managed Node v22.22.2 目录后，同一源码 **437 passed / 0 skipped，0.82s**，前后 SHA-256 一致。首轮失败证据保留；这是执行环境修正，不是产品 red/green。未新增浏览器验收。
- 既有 inbox/pump 定向回归 **27 passed / 106 deselected / 0 skipped**；6 文件限定 Ruff `E4,E7,E9,F` 及 diff-check 通过。52 Python 源码扫描仍 **9 MEDIUM（R7×3/R8×6）**，不构成 strict 通过，未运行完整 hygiene CLI。未跑全套、工作台 HTTP、Docker 或 live，未安装/提交/推送/部署。
- 证据：`evidence-drain-20261124-0811.json`、`evidence-ui-recheck-20261124-0811.json`；测试为 `test_drain_audit_20261124_0811.py`。检查脚本 `check-drain-20261124-0811.py` 随后补入 Node 路径及必填 `--output` 新文件路径，保留既有证据；历史哈希对应当时版本。
- 决策：本轮完成审查，不给尾循环直接添加 64 次截断。下一增量先定义接收截止、已接收余项处置与终态结果语义，再设计外层预算兜底及纯内存回归。旧 UI 完整视觉/无障碍、可信来源绑定及真实执行门禁仍待补；不继承历史模型额度或 Docker 批准。

### 2026-11-24 06:08 消息 pump 有限批次

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + 既存 dirty/untracked，未提交；续接时 86 项源码/文档与 red 证据一致，验收前后及文档编辑前指纹稳定。未发现持续外部写入，非排他锁。
- `mas/web.py` 新增 `_pump_messages(self, job, session, budget)` 并接入 `_work.pump`：每批最多 16 条，逐次出队前检查停机、邮箱关闭、共享时间预算；FIFO，未处理消息留队，无 session 时不出队，发送异常透传。锁不跨 post_message；未新增或调用 HTTP 入口。
- `tests/test_web.py` 新增 16 项纯内存实例，覆盖 0/1/16/17/64 队列、持续补充、三类停止的前置/处理中触发、异常保留后续消息、人工回复/关闭及无 session。初次 red 为 **15 failed / 11 passed / 106 deselected，0.22s**，失败均为新 helper 尚不存在，不能当作旧循环行为的直接复现；后加无 session 用例。green 为 **27 passed / 106 deselected，0.08s / 0 skipped**，没有构造应用、创建任务或调用模型/后端。
- 两修改文件限定 Ruff `E4,E7,E9,F` 与 diff-check 通过。52 Python 源码 scan_code 仍 **9 MEDIUM（R7×3/R8×6）**，普通/strict 代码阈值阻断 0/9；扫描进程退出 0 仅表示扫描完成，不是 strict 通过。未运行完整 CLI/hygiene；历史 bus lint 不在限定范围，规则/豁免未改。
- 独立只读审查未发现新增锁序、FIFO、异常或接入问题；默认会话 busy 路径仅收消息，不递归驱动 pump。测试不证明真实线程竞争或完整会话集成。答案在本批结束后观察、检查至调用竞态、单次阻塞不可抢占仍保留；完成后的独立排空循环未改。
- 证据 `.workbuddy/outputs/evidence-batch-20261124-0608-{red,green}.json` 与 `check-batch-20261124-0608.py`，包含各命令退出码、输出和 SHA-256；脚本顶层退出码不能替代各检查结果。未跑全套/浏览器/Docker/live，不继承历史批准。
- 下一小增量：审查完成后排空循环的预算、接收截止与结果语义，再选择纯内存回归；阻塞硬超时另行设计。UI 视觉/可信来源、完整协作执行链、同预算对照和记忆消融仍待门禁。

### 2026-11-24 05:08 HumanInbox 回调前终态检查

- 基点 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e` + 既存 dirty/untracked，未提交。目标及近期 triage 文件两次指纹一致，验收前后源码/文档哈希稳定；不是排他锁，不覆盖外部改动。
- `mas/web.py` 的 HumanInbox.ask 每轮 pump 前增加锁内 closed/deadline/answer 检查，覆盖初次进入和 Condition 唤醒；pump 仍在锁外，返回后仍检查状态，finally 清理保持。未新增、开放或调用 HTTP 入口，UI/导出器不变。
- `tests/test_web.py` 新增 9 个确定性状态组合（调用前/回调内/唤醒时 × 超时/关闭/答案）、异常清理和预关闭，共 11 项纯内存测试。修复前 **6 failed / 5 passed / 106 deselected，0.12s**；修复后 **11 passed / 106 deselected，0.07s / 0 skipped**。没有构造 WebApplication、创建任务或调用模型/后端；合成单测不作为真实执行验收。
- 修改两文件 Ruff `E4,E7,E9,F`、diff-check 通过。52 个 Python 源文件 scan_code 为 **9 MEDIUM（R7×3/R8×6）**，普通/strict 代码阈值阻断 0/9；新增的第六个 R8 在外部 triage 测试。本轮未改规则/豁免/triage，未运行完整 CLI/hygiene，不能称 strict 通过。历史 bus lint 不在本轮限定范围。
- 独立只读审查未发现本小改动的新逻辑/清理/锁死问题。保留限制：释放锁到 pump 之间仍可能发生状态变化；阻塞 pump 不可抢占；changed(False) 异常可覆盖结果是既有行为。测试模拟时间和唤醒，不证明真实线程调度或硬超时。
- 证据 `.workbuddy/outputs/evidence-inbox-20261124-0508-{red,green}.json`，复现脚本 `check-inbox-20261124-0508.py`，包含命令、结果及输入 SHA-256。未跑全套/浏览器/Docker/live，不继承历史审批。
- 下一小增量：消息 pump 有限批次、逐项停止检查及持续入队回归；硬超时另行设计。UI 视觉/可信来源、完整协作执行链、同预算对照和记忆消融仍待门禁。

### 2026-11-24 03:08 HumanInbox 与消息循环边界审查

- 当前基点为 `91686ad9f964035a8b2f17bb238b2fe4c6c9833e`（02:29 文档提交）加 35 个既存修改；两次 61 文件源码/文档指纹一致，不构成排他锁。本轮生产及仓库测试不变，仅新增独立审查脚本并同步五主文档。
- 纯内存 HumanInbox 特征测试 **5 passed / 0 skipped，0.111s**：已过期/已有答案仍先 pump；阻塞 pump 不被 deadline 或 close 打断；pump 异常仍清理 pending。通过表示复现现状，不表示修复验收。无 WebApplication、job、HTTP 或模型调用。
- `pump()` 无单批条数上限；64 是瞬时队列容量，持续补充不保证单批 64 次退出。但默认 session 的 human_message/post_message 前后检查共享 deadline，正常有限返回下仍受总预算约束，不能断言必然无限循环。bus.append 的锁与 fsync、回调及后端没有被同步 deadline 强制中断；人工等待可能迟至共享预算边界才得到处理。完成后的排空循环同样依赖 post_message 的预算与返回语义，max_dispatches 不限制仅发给 human 的消息数量。
- 扩展 Ruff 对脚本/web/platform/bus 报 **9 项，均在 bus.py**（UP035×1、UP017×1、FURB162×1、TRY004×6）；不自动改变现有异常契约。历史 strict 8 MEDIUM 本轮未复测，不作当前数字。
- 复现脚本：`.workbuddy/outputs/test_inbox_audit_20261124_0308.py`。下一增量：在 pump 前检查过期/关闭/已有答案，限制每批消息数量并逐项检查停止；需补持续入队、及时回复、关闭回归。不能声称批量上限解决阻塞 I/O，硬超时需另行隔离设计。真实 Docker/live/对照/消融门禁不变。

### 2026-11-24 01:08 Web 历史上下文压缩上界

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty/untracked，未提交。目标文件编辑前指纹稳定；两个 Node 进程归属编辑器，另有既存 Python 服务，未调用或重启；进程/指纹检查不提供排他锁。
- `tests/test_web.py` 新增 9 项纯内存投影测试：不构造 WebApplication、不创建 job、不调用 HTTP/审批，不读取真实产物。覆盖 1/4 角色、每角色 17 个提交名、200 字符路径、空文本/中文/控制字符/引号与反斜线转义；断言最多读取 12 项、精确 omitted 数、保留前缀及不可信标记。
- 终止性前提：recipients 校验最多四个去重角色，finish.files 最多 16 项，加主产物每角色最多 17 项；安全路径是最长 200 字符 ASCII，最多 12 个摘录。正文清空后的保守元数据包络小于 6000 字符。令势函数为所有文本长度的 bit_length 之和，初值至多 `10 + 12*11 = 142`；每次非零最长文本减半使其严格下降 1，因此至多 142 次减半、143 次 JSON 序列化即返回。该证明仅适用于现有验证入口及默认平台，不能覆盖任意注入的畸形 session_factory 输出、文件读取耗时或另外两个循环。
- 当前实测：**9 passed, 97 deselected in 0.17s / 0 skipped**；限定 Ruff E4/E7/E9/F 与 diff-check 通过。50 个 Python 源文件扫描前后哈希稳定，仍为 **R8×5/R7×3，8 MEDIUM**，普通/strict 代码阈值 0/8。规则和生产代码不变，完整 hygiene/strict CLI、全套、浏览器、Docker/live 未执行。
- 证据：`runs/web-loop-20261124-0108/{check.py,evidence.json}`。下一步审查 HumanInbox 的 pump 阻塞与消息持续入队时的退出条件；本轮证明不据此豁免 R7 或扩大执行授权。UI 来源绑定及真实执行/同预算对照/记忆消融门禁不变。

## 2026-11-23 当前交接：platform 协作 MVP

新入口及配置见 [MVP.md](MVP.md)，架构见 [architecture.md §19](architecture.md#19-协作-mvpplatform-运行时2026-11-23)。
`mas.chat` / `mas.web` → `CollaborationSession` 已实现同步、有界的四角色 coordinator / researcher /
coder / reviewer，权限不同，独立 transcript/workspace/JSON 记忆，递归 `delegate`、`finish.files`
显式交接与共享 `Budget`。默认消息只入队，可选 `auto_dispatch=True` 开启 FIFO 有界调度；
`run_group` 显式指定角色并开启调度，网页已使用，CLI 群消息仍只入队。会话限创建线程串行调用，
HITL 仅同进程同实例恢复；多个 Web job 可并发，不代表同 session 角色并行。

当前已实现：

- `ui/app` 功能工作台的任务、角色消息、人工问答/审批、候选产物和 automation；旧 `ui/` 根目录
  只读控制台的限制与历史浏览器结果不覆盖新工作台。
- 独立 `subtask_verifier(agent, goal, workspace, candidate)` 与最终 `verifier()` 接口。
  网页 `POST /api/jobs` 已支持可选 `checks`（每项 `agent/path/contains`），宿主按角色检查
  完成 frame 明确提交的 `finish.artifact/files`；最终取指定角色最后已完成 frame 的提交清单，
  安全读取后做大小写敏感 UTF-8 子串匹配，未提交文件或其他角色同名文件不算交付。
  省略或空 checks 仍为候选完成、`passed=false / verification=unverified`；配置后属于
  `verification_scope=smoke`，即使通过也不写成功记忆。此前尚未接入的说明仅描述接入前状态。
- 同 root/agent 私有记忆以独立稳定锁文件跨线程/进程串行化初始化、读取和读改写，JSON 原子替换
  并 fsync；依赖受信目录树，未验证候选和 smoke 不写为任务成功记忆。
- automation 真实间隔调度、启停及手动运行一次。暂停不取消已排队任务；忙碌/队列满跳过，不补跑
  遗漏周期；重启将活跃 job 标为 interrupted，重算下一次时间，不重放旧任务或恢复会话/审批。
  创建支持可选 checks，默认 `[]`；旧 version-1 automation/job 缺失时补 `[]`，创建配置与手动/tick
  触发的 job 均深拷贝 checks。`POST /api/automations/{id}` 启停仍仅接受 enabled，不编辑 checks；
  前端新建 automation 已支持 checks 输入及检查数量展示。
- `POST /api/jobs/{id}/followup` 创建新独立 job/session；服务未停止、源为 `completed/failed`、
  同进程源上下文仍可用且源 ID 已退出 `running` 时才允许。payload 仅 text（最多 4096 字符）与
  recipients；仅取所选角色最后已完成 frame 明确提交的安全文本摘录。序列化历史 JSON 最多
  6000 字符，源目标最多 1000、每文件最多 2000、最多 12 个文件，内容为不可信参考。
  新任务使用新预算、新工作区，不继承旧 checks/审批；进程内源上下文重启丢失。
  前端依据 `can_followup` 提供“创建后续任务”，成功后选中新 job，原记录保留。
- `bench.platform_eval` 的 single/multi/memory 三模式同预算 development harness，训练成本单列。
  fake 直接按 checks 构造答案，标为 synthetic；contains 仅检查最终 Markdown 的字面子串。
  每个 memory eval 使用独立训练记忆副本，不回写训练库或累计其他 eval 经验。

从项目根的 Python 3.11+ 项目环境执行 `python -m mas.web --root runs/web-local --port 8873`；
本机 managed Python 为 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`。
当前真实实例记录为 `runs/web-live-20261123-b`、端口 `8873`，本轮未启动或重新验证。
启动与 live 示例见 [MVP §9](MVP.md#9-本地功能工作台与-automation)，凭据仅使用示例 `/absolute/path/.env`。

已有真实网页消息调度与独立检查实测：**2/2，5 calls、14418 tokens、17.002 秒**；
本次按用户提供的已有记录补记，未重跑，属于非官方 smoke，不证明任务语义质量或多 Agent 增益。

以下 CLI smoke 属于较早版本证据，不是本轮功能工作台或新 harness 验收。

已有 HKGAI 文本 smoke：首轮 **`TURN_LIMIT` 失败**保留，复验 **19 calls、85789 tokens、
162.59 秒、3 个专家 candidate**，文本检查通过。依据会话根
`outputs/mvp-live-retest-summary.json`，不是本次文档维护重跑，不是课程官方评测或任务效果结论。
该次 Python/Git 均为 `unavailable`，没有执行 Python/Git。

当前待办与证据责任：

1. Python 后端已有独立宿主获批验收：同目录导入、两断言通过、退出码 0，详见 [MVP §6](MVP.md#6-python宿主预拉-digest-镜像逐次人审)。13:08 轮次核对既有安全摘要后同步状态，未重新执行；完整协作执行链仍未由该证据证明。后续执行须重新满足逐次审批及预算门禁。
2. Git backend 已存在，但未真实 push；真实发布需单独的宿主目标配置和逐次明确审批。
3. 网页已通过可选 checks 区分未验收候选与独立 smoke 通过/拒绝；后续仍需符合任务目标的完整
   验收。reviewer 意见、工具 ok 或字面 contains 均不能替代完整任务验收；功能 UI 的实际交互
   与视觉验收范围仍需单独记录，不能由上述网页消息调度与检查结果推定。
4. JSON 记忆及三模式 harness 已实现，性能提升仍待冻结任务、同预算对照和记忆消融证明；
   synthetic 或公开开发任务结果不能冒充官方评测。新增实测指标和测试数量由主代理据实际输出补充。
5. automation checks、消息自动调度及独立 followup 已实现；跨进程会话恢复、已结束 Web job 的
   原 session 续聊仍不支持，S-tier 未配置。以上实现核对不等于新增 live 或浏览器验收结果。

以下 `bench.runner` → `mas/orchestrator.py` 记录属于旧实验路线，保留分解失败、修复复验和历史
Docker/UI 结果。旧 Phase 4 的 SQLite、Phase 5 的置信门/8 秒降级是设计，不描述新 MVP 的 JSON
记忆及同实例 HITL。旧发布和收益 gate 没有因新 MVP smoke 而通过。
此前六份文档同步轮次未运行 live、Docker、commit 或 push，该范围记录保留。
此前 checks 补记轮次仅修订五份指定文档并记录已有网页实测，不改代码、不运行 live/Docker、不 commit/push。
本轮仅同步六份指定文档中的 automation checks、followup 及前端能力，不新增 live 结果；
后文历史提交计划不构成当前执行指令。

### 2026-11-24 00:08 R8 负例拒绝边界补强

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty/untracked，未提交；编辑前两次 58 项源码/文档指纹一致，未观察持续外部写入，非排他锁。现有服务未启动、停止或调用。
- `test_platform_tools` 保留既有绝对路径负例，增加 `/Users`、`/home` 下 `.py` 合成路径；绝对路径分支阻断并断言 `_path` 和 `os.open` 零调用，检查精确 `INVALID_PATH`。这样覆盖 Python 后缀允许但路径仍须拒绝的情形。
- `test_git_publish::test_remote_allowlist` 检查精确 remote 拒绝错误，同时断言审批、文件打开、Git 调用均未发生，导出目录未创建。仅测试契约增强，生产代码、R8 规则及五处告警均保留，未新增豁免。
- 实测 `tests/test_platform_tools.py` 加 Git remote 定向用例：**210 passed in 0.34s / 0 skipped**；禁用第三方自动插件、字节码和 pytest cache。两个修改文件的 Ruff `E4,E7,E9,F` 与 diff-check 通过。这是离线合成后端契约，不是实际 Git/Docker/模型执行验收。
- 50 源文件扫描仍为 **8 MEDIUM（R8×5、R7×3）**，普通/strict 代码阈值阻断 0/8；未运行完整 hygiene/strict CLI。源码哈希与扫描复现脚本保存在 `runs/r8-contract-20261124-0008/{source-scan.json,check.py}`。
- R8 仅为逐行正则，不能从字符串推断安全数据流；不得直接排除整个 tests 目录。评测 manifest 负例和异常脱敏已有断言，本轮仅静态审阅，未将其列为新测试结果。下一步可针对三个 Web 循环证明退出/资源上界；R8 精确作用域仍待独立规则设计及回归。
- 未跑全套、浏览器、Docker/live，未读取凭据或敏感转录，未调用功能工作台 HTTP；视觉/来源绑定、完整执行链、同预算收益和记忆消融门禁不变。

### 2026-11-23 23:08 bootstrap 离线契约收紧

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty/untracked，未提交。修改前 50 个 Python 源文件与 22:08 指纹一致；验收期间源码稳定，仅 `tests/test_platform_tools.py` 相对上一轮变化。进程检查不构成排他锁。
- 删除测试中宿主 `exec`、`runpy.run_path` 映射和全局 sys 修改；两种文件名分别验证审批消费的完整快照字节、精确 argv、固定 bootstrap 的完整 AST 和快照清理。输入脚本若被误执行会立即抛错；fake 返回值明确标为 synthetic-contract。生产执行器、路径负例、安全规则不变。
- 实测 `tests/test_platform_tools.py` **187 passed in 0.25s / 0 skipped**；禁用第三方 pytest 自动插件、字节码和 pytest cache，使用最小子进程环境；仓库 Ruff `E4,E7,E9,F` 与 diff-check 通过。
- 50 源文件 `scan_code` 剩 **8 MEDIUM：R8 五项、R7 三项**；R3 HIGH 消除。普通代码阈值阻断 0 项，strict 代码阈值仍阻断 8 项；未调用 hygiene 或完整 robustness CLI，不能称完整门禁通过。
- 本轮仅完成离线契约部分；真实同目录 import、`__main__`、argv 和 `-B` 运行语义的容器集成测试尚待单独批准与实现/验收。没有继承历史 Python/Docker 许可，没有运行浏览器、全套测试、Docker、live 或功能工作台 HTTP。
- 证据：`.workbuddy/outputs/evidence-20261123-2308-bootstrap-contract.json`，复现脚本 `check-bootstrap-contract-20261123-2308.py`。下一步可独立处理 R8 规则精确作用域或证明三个 Web 循环上界；不删除负例、不靠字符串拼接避检。视觉/来源绑定、同预算收益、记忆消融门禁仍保留。

### 2026-11-23 22:08 strict 测试契约静态审查

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty/untracked，未提交；产品、测试、规则及执行权限不变。50 个 Python 源文件检查前后 SHA-256 一致，五份主文档写入前指纹稳定，未观察持续外部写入；进程检查不是排他锁。
- 调用已审阅规则脚本的 `scan_code`，仅读取 mas/bench/scripts/tests 的 Python 源码；未调用 `scan_hygiene`、未运行完整 CLI，未导入测试或执行宿主 bootstrap。**当前代码扫描 9 项：1 HIGH / 8 MEDIUM；按 NORMAL 阈值 1 项阻断，STRICT 阈值 9 项阻断。** 这不是完整 hygiene/strict 命令或远程 CI 的结果。
- R3 `tests/test_platform_tools.py:316` 的固定 `exec(BOOTSTRAP, {})` 会经映射后的 `runpy.run_path` 在宿主执行测试作者构造的两份脚本。它不是模型代码或生产回退，但属于实际宿主执行，不能由“假执行器”名称推定无执行；`noqa: S102` 不豁免 robustness。CI 普通模式也会因该 HIGH 命中阻断。
- 五项 R8 位于 `tests/test_platform_tools.py:58/:211/:221`、`tests/test_git_publish.py:77`、`tests/test_platform_eval.py:121`，分别是非法绝对路径、后端异常/结果脱敏、非法 Git remote、非法评测路径的负例。它们不直接证明生产路径越界；不得通过删除负例或拼接字符串躲避规则。
- 三项 R7 位于 `mas/web.py:90/:313/:406`：人工邮箱有 deadline/closed 检查但 pump 在检查前；消息排空有 stopping/status/queue 条件但持续入队下总上界待核；上下文压缩会逐次减半文本，但所有文本清空后固定元数据大小上界仍需证明。当前为静态审阅，不宣称循环必然无界或已通过终止性验收。
- 本轮通过：仓库范围无缓存 Ruff `E4,E7,E9,F`、旧 UI Node 语法、diff-check。未运行 pytest、浏览器、完整 strict/hygiene、Docker 或 live，历史 437/31 等数字不计本轮实测。
- 证据与可重现脚本：`.workbuddy/outputs/evidence-20261123-2208-strict-contract.json`、`check-strict-contract-20261123-2208.py`。下一轮可优先将固定 bootstrap 宿主执行测试拆为纯 argv/AST 契约与单独获批隔离集成测试；保留路径拒绝负例，审查 R8 的精确测试作用域；独立证明三个循环的上界。未添加豁免，9 项冲突仍待解决。视觉/来源绑定、完整协作执行链、同预算收益、记忆消融及 Docker/live 逐次许可门禁不变。

### 2026-11-23 21:08 只读 UI 浏览器联合验收

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty/untracked，未提交；产品源码与测试不变。在独立白名单快照中运行，测试前后 7 项源码及 5 份主要文档哈希稳定，未观察持续外部写入；进程检查不等于排他锁。
- 实际执行导出 CLI，将合成 schema2 报告转成 schema1，合成私有标记未透传；安全投影 **437 passed in 1.51s / 0 skipped**，定向 Ruff `E4,E7,E9,F,I`、Node 语法通过。
- 真实 Chromium 使用独立会话与随机 loopback 端口，1440×1000、390×844 验证搜索/状态筛选、空态、Enter 详情焦点与返回、未知用量/显式零、只读门禁、passed 门禁声明拒绝、损坏 JSON/404 拒绝及重新加载恢复。共 **31 项脚本断言通过：29 项浏览器断言、1 项导出标记检查、1 项 GET 日志检查**。日志仅记录 GET，最后一项不证明全局网络隔离；页面横向溢出仅检查门禁视图。
- 静态服务只提供 3 个 UI 资源和合成投影，文档/源码/`/api/jobs` 请求返回 404；未启动或调用功能工作台。浏览器与本轮服务均已关闭。证据与可重现脚本：`.workbuddy/outputs/ui-browser-20261123-2108/{acceptance.json,check.py}`；含源码 SHA-256 与实际命令输出。
- 这是当前真实浏览器上的合成契约验收，不是 live、Docker、完整视觉/无障碍或可信来源证明。未跑全套 pytest/strict，13:08 strict 历史问题未复测；不继承历史运行审批。下一步优先独立视觉审阅或审查 strict 测试契约；不重复本矩阵，不自动运行宿主 exec、Docker 或付费实验。

### 2026-11-23 20:08 只读 UI 测试 lint 收尾

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty/untracked；未提交。源码最近外部修改为 18:32，本轮未观察到持续写入；进程检查不构成排他锁。
- `tests/test_ui_report.py` 仅补第三方与项目导入之间的空行；修复前定向 Ruff 复现 I001，未修改 UI/导出器行为或测试断言。
- 独立快照实际执行：安全投影回归 **437 passed in 1.47s，0 skipped**；三文件 Ruff `E4,E7,E9,F,I` 与旧 UI Node 语法检查通过，7 个输入文件检查前后 SHA-256 一致。原工作树定向 Ruff 与 diff-check 收尾通过。
- 证据：`.workbuddy/outputs/evidence-20261123-2008-ui-lint.json`。这是合成数据契约验收，不是浏览器、Docker、模型或同预算收益验收；全套 pytest/strict 未复测，13:08 strict 历史问题不宣称已解决。
- 下一增量：独立只读浏览器联合验收；不启动或调用功能工作台审批/执行 HTTP 接口。Docker 重跑仍须 daemon、批准镜像及逐次许可齐备，live 仍须额度许可及凭据轮换确认；既有实测不自动授权重跑。

### 2026-11-23 13:08 文档证据同步与静态检查（历史）

以下失败和通过结果仅属于当时版本/轮次，原始证据保留；本轮未重跑这些检查，不能据此推定当前结果。

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + 既有 dirty/untracked，未提交。
  当前未观察到持续外部写入；进程检查不是排他锁。本轮仅修正七份文档的 Python 待验收表述，
  不修改产品源码、测试、只读 UI 或执行权限。
- 读取会话交付目录既有安全摘要 `outputs/mvp-python-verification.json`，确认输入哈希、
  固定镜像及退出 0 的记录。没有重跑容器、模型、浏览器或 pytest；既有结果不算本轮真实验收。
- 本轮实际通过：七份文档状态检查、37 个本地链接文件目标检查（未验证锚点）、
  `git diff --check`、managed Node 对 `ui/app.js` 的语法检查，以及
  `ruff check --no-cache --select E4,E7,E9,F mas bench scripts tests`。
- **本轮 strict robustness 失败：5 blocking（43 Python / 62 tracked）**。
  R3：`tests/test_platform_tools.py:316` 的 `exec(BOOTSTRAP, {})`；
  R8：同文件 `:58`、`:211`、`:221` 及 `tests/test_git_publish.py:77`。
  只读核查表明四处 R8 位于路径拒绝/诊断脱敏的测试样本，R3 位于固定 bootstrap 的宿主测试；
  尚未修复或豁免，不能引用此前 strict 通过覆盖当前失败，也不能把这些发现直接等同生产漏洞。
- 下一小增量先审查上述测试与静态检查的契约冲突，尤其宿主 `exec` 路径；保持有效负例，
  不自动添加豁免或执行该宿主路径。UI 视觉/可信来源、完整协作执行链、同预算收益和记忆消融仍待补。
  Docker 重跑需当前 daemon、批准镜像和逐次执行许可；凭据轮换与额外 live 许可未确认，
  不进行凭据相关操作或付费实验。

## 2026-11-23 旧 orchestrator 验收：真实协同链已通（历史）

用户再次授权修复与 live。分解 schema 谓词枚举、提示约束、安全诊断及顶层产物精确匹配门禁已落地；新增六项回归测试（含旧产物与大小写不匹配案例）。最终源码测试 1395 passed / 4 Docker opt-in skipped；修改文件 Ruff、strict robustness 通过。独立审查发现的旧产物误验收缺口已修复并复审。

首次修复 live 9 calls / 7273 tokens / 23.020 s；最终代码 live 9 calls / 7210 tokens / 18.418 s，均 1/1 passed。最终链路为 1 decomposition + 4 bids + 4 worker calls，两个子任务完成、report.md 发布并通过顶层验收，内容 items: 2。原始证据在 runs/collaboration-fixed-20261123/live.json 和 runs/collaboration-final-20261123/live.json。

后续顺序：审查并提交本轮最小修复（当前未提交）→ 在冻结任务、同预算下多 Agent/单 Agent 对照 → 记忆消融。仅控制链 smoke 通过，不解锁并行/Agent shell，不把两次 smoke 作为效果结论。历史 Docker 实测与本轮未启用 Docker 分开。

## 2026-11-23 较早状态与执行优先级（历史）

**本节覆盖下文历史阻塞与下一步，不删除历史。** 状态来源为用户提供的实测及主代理复验结果，
不是本次文档维护重新执行的测试。旧 Docker 未执行/BLOCKED、未做协同 live 和优先追加 UI
边界矩阵的指引已被本节取代；其余安全、预算与同预算收益门禁不因局部通过而解除。

### 已完成的真实 Docker 验证与边界

- 使用官方 Alpine 3.22，固定 digest
  `sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f`。
- 真实 Docker 初测 **3 passed / 1 failed**；失败原因是旧 probe 将 DOWN 状态的 fallback
  tunnels 误报。保留失败历史，不能将初测改写为全通过。
- probe 已改为**精确名称与类型白名单 + DOWN 且无地址 + 全路由表拒绝外部路由**，
  配套 **60 项纯解析回归**；解析测试不能冒充容器实测。
- 主代理复验 **1393 passed in 45.97 s**，总数已包含 **4 项真实 Docker 测试**，不额外累加；
  Ruff、strict 检查通过。
- 验证仅限 **host-only 固定脚本边界**；不代表 Agent 已接 shell、容器逃逸安全得到证明、
  PR2 已合并或全部运行能力已解锁。

### 一次受控 HKGAI live：分解失败，协同未通过

HKGAI endpoint/model 匹配现有受保护配置；不在文档中复制配置或密钥。
已对新任务 `bench/tasks/collaboration_demo/01_count.md` 调用一次：

| 指标 | 单次结果 |
|---|---|
| calls | 1 |
| tokens | 920 |
| time | 4.131 s |
| crashed | false |
| 失败分类 | decomposeerror |
| bid / worker | 0 / 0 |

协同顺序**未验收通过**，尚未进入竞标/worker 执行，`crashed=false` 不表示成功，
也不是同预算 multi-agent 收益门禁通过。原报告 `runs/collaboration-20261123/live.json`
保持私有，不暴露转录；本次维护不读取该报告或原始日志。**不能自动再跑 live。**

### UI 与模拟展示的证据分离

- `outputs/console/preview.html` 展示真实历史 **19/45**，不是新协同结果；
  用户已确认 **EvoMath 就是 EVO-MAS**。
- `outputs/collaboration-mock.html` 为独立模拟，流程是
  **Planner → Solver → Reviewer → Finalizer**，含一次回退；参考 AutoGen Studio 交互与
  CrewAI sequential，不代表当前 orchestrator 已实现该顺序，也不表示改用这些框架。
- 浏览器实测 UI 筛选/详情与 mock 三情景通过；**视觉审阅仍未完成**，不扩张为完整视觉验收。

### 下一步（取代历史 UI 优先级）

1. 优先补齐**分解失败的脱敏可观测性**，以安全分类和必要结构信息定位问题，不暴露密钥、
   prompt、转录或原始异常；本次仅记录此待办，不修改实现。
2. 修复后先做离线回归，确认分解及后续协同顺序的预期，不用 mock 展示替代真实执行证据。
3. 离线回归通过并确认执行授权/预算后，再进行**一次受控 live**；不自动重试或循环调用。
4. 不继续循环堆 UI 边界测试；视觉未完成作为已知限制保留。

**交付边界：** 未提交、push 或 merge。本次只更新 `docs/HANDBOOK.md`、`docs/plan.md`、
`docs/decisions.md`，不读 `.env` 或原始日志、不写密钥、不改其他文件，不执行 Docker/live/测试。

## 以下为历史计划与验收记录（原文保留）

> Companion to `architecture.md`. Follow phases top to bottom; each has a **gate**.
> Do not start phase N+1 until phase N's gate is green. Two of these phases exist
> specifically because research says skipping them is how multi-agent systems fail.

运行能力的执行顺序固定为 **baseline → 隔离与审批 → multi-agent → memory / evolution**。
保持现有 Python / 原生 tool-call 框架。**2026-11-19 最新授权取代旧“不做前端”限制**：
推进下一步，同时开展 UI 前端设计，主要设计手册同步开发。只读 UI/文档作为并行工作，
不解锁运行 gate。先固定单 agent baseline 并做同预算反馈对比；在启用 shell/code execution
前完成 OS 隔离和审批门禁，再验证 multi-agent，最后评估记忆与演化。
下文阶段是路线图，不代表所有能力已实现；历史测试数量不代表当前 HEAD。

## The two research findings that changed the design

**F1 — MAST (NeurIPS 2025, 1,642 annotated traces across 7 frameworks).**
Failure rates of 41%–86.7%. Failures split: system design 44.2%, inter-agent misalignment
32.3%, verification/termination 23.5%. Single largest mode is **step repetition (15.7%)**,
followed by **unaware of termination conditions (12.4%)** and **reasoning–action mismatch (13.2%)**.
Reported interventions: tightening role specs **+9.4%** success; adding one high-level
task-objective verification step **+15.6%** — same underlying model, no retraining.

→ Our `done_when` predicates and the verifier gate are not decoration; they are the largest
single lever in the paper. The bounded delegation caps are the second.

**F2 — MAS often barely beats a single agent.**
The same study notes multi-agent gains "often remain minimal compared to single-agent
frameworks or simple baselines". Given our two graded metrics are *completion rate* and
*wall-clock time*, and multi-agent adds both failure surface and turns, this is decisive:

→ **The orchestrator must route single-agent by default and fan out only when it pays.**
This becomes the headline routing logic in the architecture doc:

```
goal arrives
  ├─ single ToolLoop can plausibly do it (≤1 artifact, no parallelism)  → ONE agent
  ├─ subtasks genuinely independent (≥2 can run concurrently)           → FAN-OUT
  └─ requires specialisation we can name (search-heavy vs code-heavy)   → SPECIALISTS
```

上述路由是目标设计。当前关键词仅为启发式，尚不能证明子任务独立；实际子任务调度仍串行，
竞标候选仅为标签，使用相同 LLM 执行器。fan-out 控制流不能作为并行执行或加速证据，
`--multi-agent` 默认关闭，须以同预算 live 对比验证收益。

## Phase 1 — Harness before agents (Day 1–2)

| # | task | acceptance |
|---|---|---|
| 1.1 | repo init, `.env`/`.gitignore`, key never committed | `git status` clean of `.env`; `runs/` ignored |
| 1.2 | `llm.py`: OpenAI client with `base_url`, **budget accounting**, `FakeLLM` for tests | unit test asserts token + call count |
| 1.3 | `bus.py`: append-only log, typed envelope, per-agent views | unit test asserts my view excludes unrelated msgs |
| 1.4 | `bench/runner.py` + 1 stub task that writes a fixed file | prints `report.json`, 1/1 passed |

**Gate:** `python -m bench.runner` green with a stub that has no LLM in it.

Why first: after Test Set arrives there is no time to build measurement. And without a
baseline you cannot tell a prompt improvement from luck.

## Phase 2 — Single-agent vertical slice (Day 3–5)

- 当前工具为 `fs.read/write/list`；`shell.exec` 仍待 OS 隔离及审批门禁，timeout、输出上限、cwd 和路径限制不等于 OS 隔离
- agent loop on native tool calls, `max_turns` hard cap, no debate, no memory yet
- predicates evaluated by a stub verifier

**Gate:** 5 self-written tasks pass with the single agent. Record `TCR_base`, `Turns_base`,
`Time_base`. **This number is the control for the whole project.**

## Phase 3 — Multi-agent, and the honest test (Day 6–9)

- ✅ `mas/orchestrator.py`: routing (single by default, fan_out for parallel markers),
  decompose via structured output, bounded Contract-Net (depth 2 / 12 subtasks / 3 rounds)
- ✅ opt-in `--multi-agent` runner flag; single-agent baseline unchanged
- 历史记录：52 项单元测试涉及路由、分解校验、竞标、授标、fan-out 与错误路径；不是当前 HEAD 的通过数
- ⬜ Live gate: `TCR_multi >= TCR_base` **and** `Time_multi < Time_base` on the 15-task pool

**Gate:** `TCR_multi >= TCR_base` **and** `Time_multi < Time_base` on the same 15 tasks.
If it fails, do **not** ship multi-agent by default — ship the router from F2 that falls back
to single, and write that finding into the report. Shipping a worse architecture because the
assignment says "multi-agent" is how you lose both metrics.

## Phase 4 — Memory & evolution (Day 10–12)

- SQLite `lesson` table, write one row per task (~200 tokens max)
- retrieve top-k by `task_sig`, inject 2 plan skeletons + 2 anti-patterns, hard cap
- decay lessons whose win-rate collapses

**Gate:** ablation on the same 12 tasks, memory ON vs OFF, same seed. Ship memory only if
Δcompletion > 0. If negative, that is still a publishable finding — write it up.

## Phase 5 — HITL & robustness (Day 13–15)

- confidence gate with `τ_high` / `τ_low`, 8 s answer budget, conservative fallback
- every auto-decision appended to `runs/<id>/decisions.log`
- tool-level: timeouts everywhere, retries ≤2 with exponential backoff, never raise into
  the agent loop — return `ok=False` with a one-line reason

## Phase 6 — Self-benchmark & failure taxonomy (Day 16–20)

- 12 tasks, deliberately heterogeneous: file ops / code write+run / web-supported write-up
- label every failure with a MAST-style class (see table below)
- report top-3 classes; each must map to a change in the next iteration

| MAST mode | our countermeasure |
|---|---|
| step repetition (15.7%) | `max_turns`, done-fact ledger, no re-announce of finished work; **P2 addition (2026-11-15)**: passive `stall_events` telemetry plus an opt-in `--stall-limit` abort, and `--feedback-mode structured` answer-free diagnostics. Observed in the first live baseline (2 tasks hit the call cap after repeated rewrites) and in the scripted patch fixture's plain-text `done` turn. Opt-in only; live ablation under matched budgets is still pending |
| unaware of termination (12.4%) | `done_when` predicates + global deadline |
| reasoning–action mismatch (13.2%) | every tool result returned verbatim to the model; no silent handling |
| no/incomplete verification (8.2%) | verifier is a separate pass with its own predicate list |
| premature termination (6.2%) | artifact existence is mandatory before DONE |
| fail to ask clarification (6.8%) | `QUESTION` message type + confidence gate |

**Evaluation protocol gate（更正 2026-11-16 的解释）。** `bench/splits.py` 的 schema v2
拒绝错误 v1；加载时验证 digest 并从分配重算 metadata，runner 再绑定实际任务 SHA-256 / family。
仅修改 metadata 后重签 digest 不能通过语义校验。15 个公开开发任务分属 5 个 family、每族 3 个；
等比 (1/3, 1/3, 1/3) 是 **task-ID-disjoint within-family stratified**，每族 1/1/1，
总计 5/5/5。各 split 共享全部 5 个 family，因此 `task_disjoint=True`、
`family_disjoint=False`、`template_disjoint=None`（未验证）、`all_splits_nonempty=True`。
默认 0.6/0.2/0.2 每族 2/1/0，总计 10/5/0，heldout 为空。

`--split-manifest ... --split ...` 限制运行选择；`heldout_locked` 只是策略标签，
并非已实现的防泄漏保证。公开开发任务无论如何重新分配都不是独立 holdout，
未来独立评估仍需未参与开发的任务、冻结流程与防泄漏验证。`bench/stats.py` 可用于 seeded
bootstrap 区间与同预算配对差值；单次重复不能估计区间。协议接线不能作为模型准确率证据。

## Phase 7 — Test Set freeze (≈ W6)

Features frozen. Only: timeouts, fallbacks, prompt fixes that move a measured number.
Every change must come with before/after `report.json`. No refactoring after day 1 of this phase.

## Phase 8 — Report & defence (W7–W8)

Narrative spine: baseline → multi-agent (with the honest gate result) → memory ablation →
failure-mode evolution. Numbers before prose.

## 2026-11-19 pre-merge review evidence

历史 pre-merge revision（当时尚未提交，非当前 HEAD）：687 pytest tests passed; Ruff E4/E7/E9/F,
`git diff --check`, and strict robustness gate passed. Stub smoke passed 1/1;
15-task FakeLLM baseline and structured-feedback replays each passed 45/45 over
three repetitions; actual fan-out fixture passed 1/1. These are offline engineering
checks, not live model accuracy or generalization evidence. Independent read-only
source review found no confirmed merge blocker in split semantics, manifest/task
binding, artifact permissions, deadline accounting, or top-level acceptance.

Known limits remain: task parsing and hashing are not an atomic filesystem snapshot;
manifest validation does not replay the seed/ratio allocation algorithm; custom
verifiers remain a caller trust boundary; filesystem restrictions are not OS isolation.
Merge still requires fresh CI for the submitted HEAD, followed by main verification.

## 2026-11-19 main baseline and execution-gate status

以下为对应提交的历史记录，不是本次文档同步或当前 HEAD 的新验收。
PR #1 merged after fresh CI on `b11bb54` (run 44486637812). Main `edf2508`
passed a fresh local 687-test run and its own CI (44487479242).
The real plain single-agent baseline on that frozen main used 15 public development
tasks, three repetitions, 8 calls/turns and 32,000 tokens per task. It completed
19/45 checks (42.22%), 231 calls, 485,621 provider-reported tokens, zero crashes,
and 636.43 seconds overall. Failure counts: 12 predicate misses, 5 budget limits,
9 turn limits. This is a development baseline, not independent holdout evidence.
Source: local `runs/review-20261119/baseline-live-main-configured.json`.

The follow-up branch adds `mas/approval.py` and `mas/execution.py`: host-only,
one-attempt approvals bind exact argv, image digest, task identity, resource limits
and input bytes. Docker runs with no network, non-root, read-only root/input mount,
capabilities removed, bounded output and explicit cleanup. No Agent tool is exposed,
no writable workspace or artifact recovery is provided, and no host fallback exists.
历史离线 validation（当时 follow-up revision，非当前 HEAD）：798 tests, scoped Ruff and strict robustness gate passed;
independent source review found no confirmed blocker within this limited boundary.
**Actual Docker isolation acceptance is BLOCKED: the local daemon is unavailable.**
Do not enable execution or advance the multi-agent/memory gates on mock tests alone.
Memory remains unimplemented; multi-agent remains opt-in and serial.

## 2026-11-20 本地增量与当前门禁（优先于下方 11-19 计划）

代码基点：`36338789f548dad8e514b3132ae8596dec7a2343`，加未提交工作树改动，**不是干净提交验收**。
启动时已有六份文档及 UI/导出器/测试改动，未覆盖或撤销；进程工作目录核对未发现其他开发进程
占用同一仓库。自动化历史和本项目工作日志当时不存在，以现有交接文档及 Git 状态核对。

本轮完整小增量：补齐 runner `token_source` → UI schema 1 `source.token_source` 的封闭枚举
投影和文字展示。缺失为 unknown；非法/null 来源拒绝；旧 UI 投影缺字段兼容，不从 backend
推断来源。provider/reservation 组合标签不声称纯实测。新增 14 项 Python 参数化用例，并扩展
真实 Node 校验器测试（来源保留、缺失兼容、非法输入拒绝、中文标签）；不读取原始运行报告。

实际执行（Python 3.13 隔离环境 / Node 22.22.2）：
- `python -m pytest -q -p no:cacheprovider tests/test_ui_report.py`：**238 passed，0.52 s**。
- `python -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py`：
  **1036 passed，32.42 s**，四项真实 Docker 用例显式排除，不计 skip 或隔离通过。
- `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests`：通过。
- `node --check ui/app.js`、`python -B scripts/robustness_check.py --strict`：通过，严格门禁无发现。
- `git diff --check`：通过；静态 `ui/` 仅含 HTML/JS/CSS 三文件，符号链接 0，未生成 report.json。

当前阻塞和后续：
1. **Docker daemon 已恢复可用**：空配置、最小环境、显式本机 socket 单次 version 查询返回 Linux。
   这是可用性检查，未执行容器；获批准的本地 digest 镜像与完整执行门禁尚未确认，真实隔离仍 BLOCKED。
2. **浏览器联合验收未完成**：当前命令路径无浏览器自动化工具，托管依赖目录无相关现成包；
   按要求未安装软件，不以 Node 校验代替真实键盘、reduced motion、窄屏和四视图验收。
3. 下轮可安全推进非 token 遥测未知值（当前 calls/time 等缺省零值）、预算/协议摘要及静态安全审查；
   本轮不宣称整个 UI/导出契约完结。完整浏览器验收须有已批准可用工具。
4. 不读取 .env、完整环境或敏感转录，不执行凭据相关操作；轮换确认、额外 live 额度许可尚缺。
   baseline 反馈对比、多 agent 同预算 gate、memory 消融保持未解锁；未提交、推送、合并或部署。

## 2026-11-20 D30 数值未知语义与真实浏览器检查

- 基点：`36338789f548dad8e514b3132ae8596dec7a2343` + 既有 dirty 工作树；不是干净提交或远程 CI。
  预检查未发现独立开发写入证据，保留全部已有改动；该检查不构成全局锁。
- 修改 `scripts/export_ui_report.py`、`ui/app.js`、`ui/index.html`、`tests/test_ui_report.py`：
  summary calls/known_tokens/elapsed_s、task calls/elapsed_s 源字段缺失/null → null → “未知”；
  显式零保留，不从 token 总量、完整性标记或任务明细补猜。旧数字投影仍兼容；UI schema 1
  直接缺字段仍拒绝。repetition/crashed 默认 0/false 不变。六份主要文档同步，决策见 D30。

实际检查（项目 root，托管 Python venv 与 Node 22.22.2；以下不是安装命令）：

```bash
PATH="/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin:$PATH" /Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python -m pytest -q -p no:cacheprovider tests/test_ui_report.py
# 259 passed in 0.50s
PATH="/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin:$PATH" /Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py
# 1057 passed in 27.99s；显式排除真实 Docker，不以 skip 冒充容器通过
/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin/node --check ui/app.js
/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests
/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python -B scripts/robustness_check.py --strict
# JS/Ruff 通过；strict：29 python files / 62 tracked files，无发现
 git diff --check
```

真实浏览器：现成 CLI 0.43.0，独立会话、空配置、最小环境、仅允许 127.0.0.1。
一次性本地脚本 `runs/ui-numeric-20261120/check_browser.py` 通过真实 exporter 构造内存合成报告，
HTTP 仅提供固定 UI 文件和 report.json，不服务仓库 root，不读取私有报告，不写 ui/report.json。
实际执行 `python -B runs/ui-numeric-20261120/check_browser.py`（上述托管 venv）退出 0。

14 项断言通过：未知汇总/fake 标识、方向键 tab 焦点、任务未知与零、详情与焦点、返回焦点、
筛选空态、gates 无审批控件、End/Home 导航、390×844 窄屏/reduced-motion 媒体匹配、
表格局部横滚、零汇总、非法报告 fail-closed、缺失报告 fail-closed。
本地 `acceptance.json` 记录 status=passed、browser_closed=true、error=null；finally 关闭服务器。
已生成 desktop.png（1440×1000）、mobile.png（390×844）与 interactive-snapshot.json。
图片读取未返回可视内容，仅核验 PNG 文件与尺寸，**未完成视觉审阅**；不宣称对比度、可见焦点、
完整 reduced-motion 动效或屏幕阅读器审计。14 项仅是合成数据 UI 证据，不证明模型效果/隔离。

D30 当时剩余与下一步（repetition/crashed 后续已由 D31 修订）：优先预算/协议白名单投影等小增量，另行审查 repetition/crashed 未知语义、
报告-commit 可信绑定与视觉/无障碍。Docker 本轮未运行；批准的本地 digest 镜像与完整门禁
仍待确认。无凭据操作、模型调用、安装、拉镜像、提交、push、合并或部署。

## 2026-11-20 D31 未知元数据验收收尾（18:08 轮次）

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + 未提交工作树，**不是干净提交或远程 CI 验收**。
  启动时 D31 源码与测试已存在，本轮保留全部既有改动，不叠加业务功能；补验收证据和六份文档。
  同目录进程归属核对未发现独立开发写入证据，但不构成全局锁。
- D31 范围：task repetition/crashed 源字段缺失/null → null；显式 0/false/true 保留。
  UI 标签、详情、可访问名称及独立崩溃未知筛选一致；passed 必填且不由未知 crashed 改写。
  旧数字/布尔投影兼容，直接缺 UI 字段仍拒绝；不反推旧默认值来源。
- 使用现成 Python 3.13 venv / Node 22.22.2，项目 root 执行：
  - `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py`：**270 passed，0.49 s**。
  - `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py`：
    **1068 passed，27.58 s**；真实 Docker 测试显式排除，未把 skip 当作隔离通过。
  - `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests`：通过。
  - `node --check ui/app.js`：通过。
  - `python -B scripts/robustness_check.py --strict`：29 Python files / 62 tracked files，无发现。
  - `git diff --check`：通过。
  - 静态发布边界：`ui/` 仅有 app.js、index.html、styles.css；符号链接 0，未生成 report.json。

浏览器验收使用独立目录 `runs/ui-d31-20261120-1808/`、独立会话、空配置、最小环境及
127.0.0.1 域名白名单；HTTP 只提供固定 UI 文件和内存合成报告。首轮通过 9 项后在筛选断言
停止，原因是一次性脚本比较 Python/JavaScript JSON 字符串时空格格式不同，而非已确认 UI
缺陷；统一紧凑序列化后复验。首轮结果保留为 `acceptance-attempt1.json`，browser_closed=true。

复验命令：`python -B runs/ui-d31-20261120-1808/check_browser.py`，退出 0，**27 项断言通过**。
保留原 14 项覆盖，新增 13 项：缺失/null 标签、显式 0/false/true 标签、可访问重复编号、
未知详情、四种状态筛选、三种显式/null 详情、非法 crashed 类型拒绝、缺失 UI repetition 拒绝。
`acceptance.json`：status=passed、browser_closed=true、error=null；finally 已关闭本地服务器。
另有 `desktop.png`、`mobile.png`、`interactive-snapshot.json` 和 `local-checks.json`；后者记录
源码 SHA-256 以识别本地 dirty 文件，非签名证明或报告-commit 绑定。截图读取未返回可视内容，
仅核验文件格式与尺寸，未完成视觉审阅。未宣称完整视觉/无障碍审计，
reduced motion 仅验证媒体匹配；全部浏览器数据为合成 fixture，不是模型效果或真实隔离证据。

本轮未探测或运行 Docker、未读取私有报告或 `.env`、未操作凭据、未调用模型、未安装软件、
未拉镜像、未提交/push/合并/部署。历史 daemon 可用不保证当前门禁完整；批准的本地 digest
镜像与完整执行门禁尚待确认，真实隔离仍 BLOCKED。预算/协议投影、可信报告绑定与完整
视觉/无障碍审计仍待完成；baseline 反馈对比、多 Agent 对照和 memory 消融均未解锁。

## 2026-11-20 D32 预算配置快照验收（19:08 轮次）

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **未提交 dirty 工作树**；
  保留启动时所有改动。恢复收尾时未发现独立开发进程占用仓库，五个源码指纹与验收记录一致。
  下列结果不是干净 HEAD、远程 CI、模型效果或真实隔离验收。
- 修改 `scripts/export_ui_report.py`、`tests/test_ui_report.py`、`ui/app.js`、`ui/index.html`：
  budget 仅投影六个非负安全整数计数、feedback_mode 封闭枚举、multi_agent 布尔。
  源对象/字段缺失或 null 输出完整八字段 nullable 对象，零/false 保留，未知字段不导出。
  旧 UI schema 1 整体缺 budget/null 兼容；若提供对象则八字段必须齐全，否则 fail-closed。
  该区别是源数据缺失与投影结构损坏的边界，已在架构和决策中澄清。
- UI 概览只读显示；启用多 Agent 不代表审批。计数只验证安全表示，不替代 runner 配置校验；
  未包含时间预算，不能认定同预算对照或解锁 gate。没有修改 runner 或执行器，没有新增依赖。

### 本轮实际命令与结果

命令在仓库根执行；Python 使用 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`，
Ruff 使用同目录 `ruff`；Node 使用 `/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin/node`，
pytest 的 PATH 前置该 Node bin 以执行真实 JS 校验。下列不是预填的计划结果：

| 实际命令 | 结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **357 passed，0.59 s**；较 D31 增加 87 个实例 |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1155 passed，28.16 s**；真实 Docker 显式排除，不拿 skip 冒充通过 |
| `node --check ui/app.js` | 退出 0 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files；OK — no findings |
| `git diff --check` | 通过；收尾时再次执行 |
| `python -B runs/ui-d32-20261120-1908/check_browser.py` | 退出 0；真实浏览器合成数据 **16 项通过** |

浏览器使用现成工具、独立会话、空配置与最小环境，仅本机固定资源白名单和内存合成报告；
没有读取私有运行报告或生成 ui/report.json。16 项包括八项未知显示、零/false、只读提示、
键盘视图与详情焦点恢复、blocked gate、390×844 窄屏预算容器与 reduced-motion 媒体匹配、
启用不等于审批、旧预算缺失/null 兼容及非法类型/模式/部分对象/缺失报告拒绝。
`acceptance.json` 记录 error=null、browser_closed=true、server_closed=true。
`/favicon.ico` 请求返回 404，不扩大资源白名单。截图读取未返回可视内容，**未完成视觉审阅**；
媒体匹配不等于完整动效、屏幕阅读器或对比度审计。

本地证据：`runs/ui-d32-20261120-1908/` 下的 `acceptance.json`、`source-state.json`、
`desktop-budget.png`、`mobile-budget.png` 及一次性验收脚本。源码 SHA-256 仅标识 dirty 文件，
不是签名或可信报告-commit 绑定。交付摘要：`.workbuddy/outputs/overview-20261120-d32.md`。

本轮未探测/运行 Docker、未读取 .env/凭据/敏感转录、未调用付费模型、未安装或拉镜像，
未提交、推送、合并、部署或删除用户文件。批准镜像及完整隔离门禁、凭据轮换确认和额外
live 额度许可仍未确认。下一小增量优先评测协议白名单投影；视觉/无障碍审计和可信绑定
另行推进。baseline 反馈对比 → 隔离审批 → 多 Agent 对照 → memory 消融仍按门禁执行。

## 2026-11-20 D33 评测协议声明快照验收（20:08 轮次）

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **未提交 dirty 工作树**，保留全部既有改动。
  恢复收尾时未发现明确独立开发进程，五项源码 SHA-256 与验收前记录一致；进程检查不是全局锁。
  以下不是干净 HEAD、远程 CI、模型能力或真实 Docker 验收。
- 修改 `scripts/export_ui_report.py`、`tests/test_ui_report.py`、`ui/app.js`、`ui/index.html`：
  evaluation_protocol 仅投影 schema_version、strategy、split、split_task_count、task_disjoint、
  family_disjoint、template_disjoint、all_splits_nonempty 八字段。未修改 runner、执行器或 CSS。
- 版本仅严格整数 2；策略仅 within_family_stratified；split 使用既有四枚举；任务数为非负安全整数；
  四布尔严格校验。源协议对象/字段缺失或 null 保留未知，显式 0/false/true 保留，不补猜。
  非 null 协议 split 必须与 source.split 一致；任务数不强制等于含重复运行的 summary.total。
- 旧 UI schema 1 整体缺协议/null 兼容；提供对象须八字段齐全，否则拒绝。排除 manifest 名称/哈希、
  seed、warnings、覆盖/重叠明细和 heldout 策略标签等，不透传自由文本或未知字段。
  概览只读展示“报告声明”，不验证 manifest/任务绑定，不证明独立 holdout、防泄漏、泛化或 gate。

### D33 实际命令与结果

在项目 root 使用现成 Python 3.13 venv、Ruff 和 Node 22.22.2；可执行路径同 D32。
pytest 的 PATH 前置托管 Node bin，实际执行 JS 校验，不以 skip 代替。

| 实际命令 | 结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **397 passed，0.70 s**；较 D32 增加 40 个实例 |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1195 passed，27.86 s**；显式排除真实 Docker，不计为隔离通过 |
| `node --check ui/app.js` | 退出 0 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files；无发现 |
| `git diff --check` | 通过；文档收尾后再次检查 |
| `python -B runs/ui-d33-20261120-2008/check_browser.py` | 退出 0；真实浏览器合成数据 **21 项通过** |

浏览器使用独立会话、空配置、最小环境、127.0.0.1 白名单和固定资源映射；报告来自内存合成数据，
没有读取私有运行报告，也没有生成 ui/report.json。21 项覆盖：八项未知、只读声明边界、键盘切换
任务/设计视图、详情焦点与恢复、blocked gate、已知协议与 template 未知、任务数不改写汇总/gate、
390×844 窄屏容器与 reduced-motion 媒体匹配、零/false/true、旧格式缺协议/null、非法类型/策略、
split 冲突、部分对象、缺失报告拒绝，以及文档/源码/私有配置名称三个路由均 404。
最后三项仅访问固定测试服务的拒绝路由，未读取相应文件；favicon 返回 204，不扩大资源白名单。

`acceptance.json`：status=passed、browser_closed=true、server_closed=true、error=null。
证据位于 `runs/ui-d33-20261120-2008/`：acceptance.json、source-state.json、snapshot.json、
check_browser.py、desktop-protocol.png（1440×1000）和 mobile-protocol.png（390×844）。
恢复收尾再次读取截图仍未返回可视内容，仅确认尺寸，**视觉审阅未完成**；媒体匹配不代表完整
动效、屏幕阅读器、对比度或无障碍审计。源码指纹仅标识 dirty 文件，不是可信报告—commit 绑定。
UI 发布目录复查仅有三个普通文件、无符号链接。交付：`.workbuddy/outputs/overview-20261120-d33.md`。

只读源码复核未发现已确认的 D33 实质缺陷；协议渲染的未知/零/false 已由真实 DOM 验收覆盖，
额外字段不渲染的独立持久化回归尚未单列，可在下一验收增量补充；本轮不再扩展源码。
六份主要文档同步。下一步优先独立视觉/无障碍审查及可信证据绑定设计，不把展示层通过当运行解锁。
本轮未探测/运行 Docker、未读取 .env/凭据/敏感转录、未调用模型、未安装或拉镜像，未提交、推送、
合并、部署或删除用户文件。批准本地 digest 镜像及完整执行门禁、凭据轮换确认和额外 live 许可
仍待确认；baseline → 隔离审批 → 多 Agent 对照 → memory 消融按门禁推进。

## 2026-11-20 D34 响应式导航键盘修正（21:08 轮次）

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **未提交 dirty 工作树**，保留既有改动。
  续接时进程 cwd 检查未发现明确独立开发写入者；该检查不是全局文件锁。
- `ui/app.js` 新增 navigationTarget，并在 keydown 中使用现有响应式媒体查询：≤700px 仅左右键
  切换 tab，>700px 仅上下键，与 CSS 和 aria-orientation 一致。Home/End、循环、焦点跟随保留；
  非轴方向键不 preventDefault，窄屏上下键不再被导航拦截。Tab 可离开 tablist。
- `ui/index.html` 同步键盘说明；`tests/test_ui_report.py` 新增两个参数化实例，使用现成 Node
  执行实际导航函数，覆盖四个索引、两个布局方向、循环、Home/End 和不接管的按键。
  本轮未修改 CSS、exporter、runner、schema 或执行器，没有新增依赖或执行/审批 HTTP API。
- 独立只读源码审查未发现已确认的实质回归；纯函数回归不能代替真实焦点/布局验证。

### D34 实际命令与结果

在项目 root 使用现成 Python 3.13 venv、Ruff、Node 22.22.2；路径同 D32，pytest PATH 前置
托管 Node bin。以下为本轮实际执行结果，不是历史 CI、干净 HEAD 或模型/隔离验收。

| 实际命令 | 结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **399 passed，0.76 s**；较 D33 增加 2 个实例 |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1197 passed，28.22 s**；显式排除真实 Docker，无 skip 冒充隔离通过 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出 0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files；OK — no findings |
| `git diff --check` | 通过；文档收尾后复查 |

浏览器首次执行在启动浏览器/服务前被 exporter 拒绝：新合成 fixture 漏了必填 started_at。
`runs/ui-d34-20261120-2108/attempt-1.json` 保留失败摘要；仅补固定合成时间，不放宽业务校验。
后续真实浏览器结果另见本节验收收尾记录；不能把首次失败称为通过。
第二次执行完成 21 项检查后，在桌面 reduced-motion 联合断言处停止，浏览器与服务均关闭；
完整失败结果保留为 `attempt-2.json`。随后增加媒体匹配、逐控件 transition 和活动动画的诊断采集，
不修改 CSS 或放宽断言，以区分页面问题与模拟设置的生效时序。
第三次诊断运行 53 项通过，但 desktop-motion.json 的首次采样显示 reduce=true、所有控件过渡
时长为 0s，仍有 4 个此前启动的 CSSTransition；随后断言时已消失。保存 `attempt-3.json` 与
`attempt-3-desktop-motion.json`，不以这次受时序影响的通过掩盖问题。最终脚本改为先设 reduced-motion，
等待两帧后再交互，仍要求过渡时长为零且无活动动画。该最终验收只证明预设偏好场景，
**动态切换偏好时立即取消已启动过渡尚未通过/修复**，留待独立动效增量。
独立只读复核确认：非轴键未 preventDefault 且不切 tab，不等于已测实际滚动位移；计算焦点
样式不证明无裁剪/遮挡。reduced-motion 检查限定按钮/链接 transition 为零及检查时无活动动画，
不代表全状态动效、对比度、屏幕阅读器或完整 WCAG 验收。

### D34 浏览器验收收尾

最终 `python -B runs/ui-d34-20261120-2108/check_browser.py` 退出 0，**53 项通过**；
acceptance.json 记录 status=passed、error=null、browser_closed=true、server_closed=true。
使用现成浏览器、独立 session、空配置、最小环境，仅允许 127.0.0.1；服务仅映射 UI 三文件与
内存合成报告，没有读取历史私有报告或生成 ui/report.json。拒绝路径只在本地固定映射中返回404，
未读取对应文件。最终动效诊断均为 reduce=true、0s transition、无活动动画。

53 项包含桌面1440×1000/移动390×844的轴向按键、循环/Home/End、Tab离开、skip link、详情返回、
计算焦点样式、四视图整页无横向溢出、预设reduced-motion、701/700/1440断点保留焦点、只读gate、
额外协议字段不渲染、缺报告fail-closed、拒绝私有路由及五项源码指纹一致。
非轴键未取消默认事件，但未测实际滚动位移；焦点计算样式不等于无遮挡。两张PNG实际为
1440×1000、390×844，读取未返回可视内容，**视觉审阅未完成**。动态切换动效问题见上，不做完整
WCAG/屏幕阅读器/对比度承诺。源码SHA-256仅标识dirty文件，不是可信报告—commit绑定。

证据在 `runs/ui-d34-20261120-2108/`：check_browser.py、acceptance.json、source-state.json、
offline-acceptance.json、desktop/mobile-motion.json、desktop/mobile-focus.png、snapshot.json
及三次先前尝试记录。六份主要文档已同步；交付 `.workbuddy/outputs/overview-20261120-d34.md`。
下一轮优先独立修复/验收动态切换reduced-motion与实际滚动行为，再补视觉/无障碍和可信绑定。

本轮未探测/运行 Docker、未读取 .env/凭据/敏感转录、未调用付费模型、未安装或拉取镜像，
未提交、推送、合并、部署或删除用户文件。批准本地 digest 镜像及完整隔离授权、凭据轮换确认
和额外 live 许可仍缺；baseline → 隔离审批 → 多 Agent 对照 → memory 消融保持门禁顺序。

## 2026-11-20 D35 动态 reduced-motion 收尾（22:08 轮次）

- 基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **dirty 工作树**；保留启动时所有改动，未提交。
  进程 cwd/归属检查仅见当前 WorkBuddy 会话链，未发现明确独立开发写入者；不是全局锁。
- 最小修改：`ui/styles.css` 在 reduce 媒体下为 button/a 显式设置 `transition:none`，取消既有
  过渡属性；no-preference 保留颜色 150ms 过渡。`tests/test_ui_report.py` 新增一个静态守卫。
  未改 app.js、index.html、exporter/schema、执行器或框架；无新增依赖/执行审批 API。
- 独立只读复核未发现实质缺陷；静态守卫不证明级联，真实取消探针仅覆盖一个导航按钮。
  六份主要文档同步。以下为本轮实际结果，不是历史 CI、干净 HEAD 或真实隔离/模型验收。

### D35 实际命令与结果

项目 root，使用现成 Python venv `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`、
同目录 Ruff，以及 `/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin/node`；pytest PATH
前置托管 Node bin，未安装软件。

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **400 passed，0.76 s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1198 passed，28.18 s**；真实 Docker 显式排除，不以 skip 冒充通过 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出 0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过，文档收尾复查 |
| `python -B runs/ui-d35-20261120-2208/check_motion.py` | 退出 0，真实 Chromium **35 项通过** |

浏览器使用独立 session、空配置、最小环境、127.0.0.1 白名单；服务固定映射三个 UI 文件和
内存合成投影，不读取历史报告，不生成 ui/report.json。1440×1000 / 390×844 各两轮：先验证
no-preference 恢复 0.15s，创建真实 CSSTransition、pause 并 currentTime=0，再切换 reduce，
强制样式采样后断言 transitionProperty=none、旧对象 playState=idle、无活动动画。**暂停探针
避免自然过期假阳性**，但不宣称操作系统通知的零延迟或所有动画覆盖。四视图交互无动画/整页
横向溢出；窄屏真实 ArrowDown 使 scrollY>0 且不切 tab；blocked gate 无执行控件、三个拒绝
路由404、五项源码指纹一致。浏览器和服务均关闭，error=null。

证据：`runs/ui-d35-20261120-2208/` 的 check_motion.py、acceptance.json（含源码 SHA-256 和
动效诊断）、snapshot.json、1440-motion.png、390-motion.png。截图读取仍未返回可视内容，
**视觉审阅未完成**；窄屏为桌面 Chromium viewport，不是真机。尚未做屏幕阅读器、完整对比度/
焦点无遮挡/WCAG 审计，也未完成可信报告—commit 绑定；哈希只标识 dirty 源码。

本轮仅只读复核 Docker 测试门禁，没有探测 daemon 或执行容器：批准的本地 digest 镜像、可信
本机 CLI/socket 与完整隔离执行许可未确认。此前 daemon 可用记录不充当本轮就绪证明。
未读取 .env/密钥/完整环境/敏感转录，未操作凭据或调用模型；轮换确认及额外 live 许可仍缺。
未安装、拉镜像、提交、推送、合并、部署或删除用户文件。下一步优先补独立视觉/无障碍审查、
可信证据绑定；运行顺序 baseline → 隔离审批 → 多 Agent 对照 → memory 消融不变。
交付摘要：`.workbuddy/outputs/overview-20261120-d35.md`。

## 2026-11-20 D36 指定文本对比度（23:08 轮次）

基点仍为 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty 工作树；保留原有 UI、导出器、
测试和六份文档改动，未提交。仓库 cwd 进程检查未发现明确独立开发写入者；该检查不是全局锁。
本轮只改 styles.css 的 muted/accent 与导航编号 opacity、index.html 的 accent 令牌说明，
以及 test_ui_report.py 的 15 个回归实例；没有修改 JS、exporter/schema 或执行器。

旧颜色：中性标签 #64748b/#eef2f6 为 4.2302:1，窄屏提示 #64748b/#edf1f5 为 4.1927:1，
选中导航 #087f75/#e8f5f2 为 4.3631:1；均低于正常文本 4.5:1 目标。导航编号 .7 opacity
还会进一步降低对比度（编号 aria-hidden，不将它单独作为 WCAG 违规断言）。新 muted=#5c6b80、
accent=#076e65，编号 opacity=1；窄屏提示为 4.7810:1，选中导航为 5.4778:1。
14 配色 + 1 透明度测试先在旧 CSS 得到 **7 failed / 8 passed / 400 deselected**，证据
`runs/ui-d36-20261120-2308/before-tests.txt`；这是受控失败，不是最终验收失败。

### D36 离线实际命令与结果

现成 Python venv 和 Node 路径同 D35；pytest PATH 前置托管 Node bin，没有安装依赖。

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **415 passed，0.79 s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1213 passed，28.43 s**；显式排除真实 Docker |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed；续接复查通过 |
| `node --check ui/app.js` | 退出 0；续接复查通过 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现；续接复查通过 |
| `git diff --check` | 续接检查通过；最终文档收尾需复查 |

专项/离线原始输出保存在 `runs/ui-d36-20261120-2308/ui-tests.txt` 和 `offline-tests.txt`。
首次浏览器完成50项检查后 click 失败（窄屏任务按钮中心超出视口）；浏览器/服务已关闭。完整首次结果、脚本和已有截图
保留在 `runs/ui-d36-20261120-2308/attempt1/`，不能算作浏览器验收通过。

### D36 验收范围

真实 Chromium 使用独立 session、空配置、最小环境、仅127.0.0.1；固定HTTP路由映射三份UI
文件与内存合成报告，不服务仓库root，不读取历史原始报告，不生成ui/report.json。
指定普通文本/SVG fill 样本取 computed style，沿祖先找不透明背景，再计算 sRGB 相对亮度；
遇到 opacity、图片/渐变、filter、混合模式或半透明背景即拒绝，不猜测结果。
两种viewport覆盖四视图、标签、提示条、表头/任务/选中与hover状态，另以旧配色负对照验证探针。
这不是完整自动可访问性扫描，也不覆盖全部状态、占位符、非文本对比度、屏幕阅读器、焦点遮挡
或完整WCAG。移动尺寸为桌面Chromium模拟，不是真机；源码哈希不提供可信报告—commit绑定。

Docker：仅只读复核 opt-in 测试门禁；未探测daemon或执行容器。批准的本地digest镜像、可信
CLI/socket与完整执行许可未确认，仍BLOCKED。未读取.env/密钥/完整环境/敏感转录，未进行
凭据操作或模型调用。未安装、拉镜像、提交、推送、合并、部署或删除用户文件。
下一步优先焦点无遮挡/视觉审阅与可信绑定；baseline→隔离审批→多Agent→memory门禁不变。

## 2026-11-21 D36 联合验收收尾（00:08 轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty 工作树，无新提交。
读取自动化历史、最近项目记录、HANDBOOK/plan 并核对任务；仓库 cwd 进程仅发现本会话
工作进程，未见独立开发写入者（非全局锁）。五个源码指纹核对一致；既有改动全部保留。

本轮选择收尾 D36，不新增业务功能：旧验收在390px视口完成50项后，任务按钮中心超出
视口而点击失败。保留旧目录所有证据，新建独立验收副本，先真实滚动页面，再检查按钮
完整位于视口及中心命中自身，最后执行真实点击；不使用 DOM click/force 掩盖失败。
仅更新六份文档及独立验收证据，不改 UI、导出器、pytest 测试、schema 或执行器。

证据目录：`runs/ui-d36-closeout-20261121-0008/`。使用现成托管 Python venv、Node 22.22.2
与浏览器，固定HTTP路由/内存合成报告/最小环境/独立空配置，只监听127.0.0.1。
本轮重新执行（非引用历史结果）：

| 命令 | 本轮实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **415 passed，0.75 s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1213 passed，28.18 s**，显式排除真实Docker |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过，文档收尾后另复查 |

首轮浏览器通过63项后负对照失败；浏览器/服务已关闭。原脚本把合成后端黄色warning标签
误作为neutral标签做旧配色负对照，旧muted并不影响warning。独立final副本仅在负对照期间
临时切为neutral，测试结束恢复warning；不改产品或合成报告语义，不丢弃首轮失败证据。
最终真实 Chromium **70项通过**，浏览器/服务均关闭，源码指纹一致，证据在
`runs/ui-d36-closeout-20261121-0008-final/acceptance.json`。覆盖1440×1000及390×844四视图、
指定纯色文本对比度、任务滚动/中心命中/真实点击/hover、旧配色负对照与恢复、门禁只读、
三个非白名单路径404；不读取这些被拒绝路径的磁盘内容。执行命令为
`python -B runs/ui-d36-closeout-20261121-0008-final/check_contrast.py`。
截图读取未返回可视内容，视觉审阅仍未完成；指定样本不能当完整WCAG、焦点无遮挡或真机验收。

安全检查：UI仅三个普通静态文件，无符号链接/生成报告；五个UI相关源码的指定凭据模式
检测零匹配（非全面敏感信息保证）。未读取.env、密钥、完整环境、原始敏感转录。
Docker只读复核测试门禁，未探测daemon/启动容器；批准的本地digest镜像、可信CLI/socket
与完整执行许可未确认，保持BLOCKED。凭据轮换确认与额外live许可仍缺，不做凭据操作或
付费实验；baseline→隔离审批→多Agent→memory门禁不变。未安装、拉镜像、提交、推送、
合并、部署或删除用户文件。

## 2026-11-21 D37 键盘焦点外框裁剪（01:08 轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty；保留所有既有改动，未提交。
仓库cwd/父进程检查未发现本会话外独立开发写入者（非全局锁）。本轮最小修改为
ui/app.js 的详情focus后nearest/instant滚动、ui/styles.css标题8px scroll-margin，以及
 tests/test_ui_report.py 一个结构守卫；未改导出器/schema/执行器/框架。六份主要文档同步。

首试真实Chromium123项通过、1项失败；探针把两个文档链接循环三次造成目标误标，不能全数
作为有效覆盖。保留证据并另建verified副本：明确两个链接目标、加载5秒有界等待、根client视口
边界。修正后133项通过、同一701×844详情标题失败：外框bottom=850.921875超过844px约7px，
标题本体可见。产品改为8px留白（3px外框+4px偏移+舍入余量），focus后nearest/instant滚动。
验收脚本不调用focus/scrollIntoView替页面滚动；首试和verified失败文件不覆盖。

### D37 本轮实际命令与结果

使用现成托管Python venv及Node22.22.2，同D35路径；pytest PATH前置托管Node，无安装。
修改前专项415/离线1213通过只作本轮修改前记录，以下为修改后重跑：

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **416 passed，0.85 s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1214 passed，29.05 s**；显式排除真实Docker |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过；文档收尾另复查 |
| `python -B runs/ui-d37-20261121-0108-final/check_focus.py` | 真实Chromium **134项通过**，退出0 |

最终证据 `runs/ui-d37-20261121-0108-final/acceptance.json`，两次修复前证据分别位于
`runs/ui-d37-20261121-0108/` 和 `runs/ui-d37-20261121-0108-verified/`。三轮浏览器和HTTP服务
均已关闭，error=null；final五项源码指纹稳定。截图生成，但读取未返回可视内容，视觉审阅未完成。

最终覆盖1440×1000、701×844、700×844、390×844、320×640：真实Tab/Enter/轴向方向键、skip
到main、品牌/导航/两个文档链接/搜索/筛选/任务按钮/详情标题/返回按钮及恢复任务焦点；采样外框
视口和overflow祖先几何、九点命中。全屏遮挡与移除outline负对照、恢复检查通过；三个拒绝路径404，
gate仍只读。独立session、空配置、最小环境、仅127.0.0.1固定路由，内存合成报告，不服务仓库root。

局限：不是全像素、透明或pointer-events:none遮挡检测，不覆盖全部反向键盘路径、滚动容器两端、
屏幕阅读器/其他引擎/真机/完整WCAG；结构守卫不等于浏览器验收。源码哈希仅标识dirty文件，
可信报告—commit绑定仍缺。下一小增量可补反向焦点/横滚两端或可信绑定，不扩大本轮结论。

Docker仅只读复核门禁，未探测daemon/启动容器；批准本地digest镜像、可信CLI/socket及完整许可
未确认。凭据轮换确认和额外live许可仍缺，不做凭据或模型操作；baseline→隔离审批→多Agent→
memory顺序不变。未读取.env/密钥/完整环境/敏感转录，未安装、拉镜像、提交、推送、合并、部署
或删除用户文件。交付 `.workbuddy/outputs/overview-20261121-d37.md`。

## 2026-11-21 D38 反向键盘路径验收（02:08 轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **dirty 工作树**，既有改动全部保留，未提交。
仓库cwd与父进程核对未发现明确独立开发写入者；不构成全局文件锁。本轮只新增独立验收证据、
同步六份文档，未改UI、exporter/schema、pytest测试或执行器，未新增依赖/执行审批HTTP接口。

首试 `runs/ui-reverse-20261121-0208/check_focus.py` 通过25项检查后，
`1440 reverse target #failure-filter` 精确目标断言失败，整体status=failed；不能因failures数组
为空就认定通过，异常记录于error。脚本遗漏真实.table-scroll和可聚焦tabpanel，不是已确认的
产品缺陷。保留首试全部证据，另建 `runs/ui-reverse-20261121-0208-verified/` 修正序列。

verified每次Shift+Tab后立即断言目标，不用搜索循环跳过控件，不改产品tabindex：
- 任务按钮之后反向依次为.table-scroll、#failure-filter、#status-filter、#task-search、
  #view-tasks、#tab-tasks、.brand、.skip-link。
- 从第二个设计文档链接反向依次为首个文档链接、#view-design、#tab-design、.brand、.skip-link。
- ≤700px使用ArrowLeft，>700px使用ArrowUp；检查gates→tasks→overview→design及循环。

### D38 本轮实际命令与结果

项目root使用现成托管Python venv及Node22.22.2，路径同D35；pytest PATH前置托管Node。
以下为本轮已实际执行并收回的结果，不是引用D37旧通过数；文档收尾未重启浏览器或模型实验。

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **416 passed，0.79 s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1214 passed，28.49 s**；显式排除真实Docker，不以skip冒充隔离通过 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过；六份文档同步后再次通过，Ruff/JS/strict及五项源码指纹也复查通过 |
| `python -B runs/ui-reverse-20261121-0208-verified/check_focus.py` | 退出0，真实Chromium **304项通过** |

最终acceptance.json：status=passed、error=null、failures为空、browser_closed=true、server_closed=true。
首试浏览器和HTTP服务也已关闭。五项源码SHA-256覆盖app.js、index.html、styles.css、exporter、
test_ui_report.py，收尾与记录一致；只标识本地dirty内容，不是可信报告—commit签名绑定。

覆盖1440×1000、701×844、700×844、390×844、320×640；在D37正向路径、详情返回、负对照及
只读门禁检查上补反向路径。普通控件检查focus-visible、outline、视口/overflow祖先裁剪及内部
九点命中；**大tabpanel仅检查焦点样式与视口可见交集**，不声称整个面板外框可见或无遮挡。
验收脚本不调用focus/scrollIntoView代替产品滚动；遮挡层和去除outline负对照结束后恢复。
使用独立session、空配置、最小环境、仅127.0.0.1；HTTP固定映射三个静态UI文件与内存合成报告，
不服务仓库root、不读取历史私有报告、不生成ui/report.json。三个非白名单路由仅拒绝，不读磁盘。

局限：不是完整WCAG、屏幕阅读器、其他引擎或真机验收；未覆盖横向滚动容器两端、逐像素/透明
遮挡；截图视觉审阅及可信绑定仍未完成。UI只有三个普通静态文件，无符号链接或生成报告；
五项相关源码的三类凭据模式零匹配只是限定检查，不是全面敏感信息保证。

Docker仅只读复核测试门禁，未探测daemon或执行容器；批准本地digest镜像、可信CLI/socket及
完整执行许可未确认。凭据轮换确认和额外live许可仍缺，无凭据操作或付费实验。未读取.env、
密钥、完整环境或敏感转录，未安装、拉镜像、提交、推送、合并、部署或删除用户文件。
下一安全增量可选择横滚两端专项或可信绑定设计；baseline→隔离审批→多Agent→memory门禁不变。
交付摘要：`.workbuddy/outputs/overview-20261121-d38.md`。

## 2026-11-21 D39 横向滚动两端验收（03:08 轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **dirty 工作树**；保留全部既有修改，未提交。
仓库cwd/父进程检查未发现明确独立开发写入者（不是全局锁）。本轮新增独立浏览器验收和同步
六份主要文档，未改产品UI、exporter/schema、pytest测试、执行器或依赖，没有执行/审批HTTP API。

首试 `runs/ui-scroll-20261121-0308/` 在24项通过后因 `700 fixture overflow classification`
失败，整体不计通过；错误是假定width<1000必然溢出。CSS在700px把侧栏改为顶部导航，释放
可用宽度，实际max=0；701px仍有侧栏，max=3。保留首试证据，独立verified副本仅修正逐视口
预期与session；不修改产品以迎合测试，不静默跳过无溢出。

### D39 本轮实际命令与结果

在项目root使用现成托管Python venv和Node22.22.2（路径同D35）；pytest PATH前置托管Node。
下列为本轮实际执行结果，不是沿用D38通过数；恢复上下文后仅收回pytest结果，没有重复运行。

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **416 passed，0.86 s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1214 passed，28.35 s**；显式排除真实Docker，不以skip冒充隔离通过 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed；恢复后复查通过 |
| `node --check ui/app.js` | 退出0；恢复后复查通过 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现；恢复后复查通过 |
| `git diff --check` | 通过；六份文档收尾后再次通过，五项源码指纹及限定凭据模式扫描复查通过 |
| `python -B runs/ui-scroll-20261121-0308-verified/check_scroll.py` | 退出0，真实Chromium **58项通过** |

最终acceptance.json：status=passed、error=null、browser_closed=true、server_closed=true。
首试浏览器/服务也关闭；五项源码SHA-256（app.js/index.html/styles.css/exporter/test_ui_report）
收尾核对一致。指纹只标识本地dirty内容，不是可信报告—commit绑定或签名证明。

| 视口 | 横滚最大值/实测右端 | 实测左端 | 从右端Tab后scrollLeft |
|---|---:|---:|---:|
| 1440×1000 | 0 / 0px | 0px | 0px |
| 701×844 | 3 / 3px | 0px | 3px（任务已可见，无需回滚） |
| 700×844 | 0 / 0px | 0px | 0px |
| 390×844 | 112 / 112px | 0px | 0px（原生焦点揭示） |
| 320×640 | 182 / 182px | 0px | 0px（原生焦点揭示） |

真实Tab进入滚动容器；ArrowRight/Left到达两端，检查对应首末表头横向可见；从右端Tab进入
任务按钮，再Enter详情、返回任务及Shift+Tab回到容器。每个方向最多40次按键，每次稳定等待
上限1500ms；不设置scrollLeft、不调用脚本focus/scrollIntoView辅助通过。检查focus-visible、
轮廓样式、视口外框、任务按钮横向容器裁剪和无页面横向溢出；**不等于遮挡或轮廓颜色审计**。
仅一个fake/synthetic_fixture报告，经真实exporter内存投影；预设reduce、单Chromium、五视口，
不是全状态、屏幕阅读器、其他引擎、触屏真机、完整WCAG或模型能力验收。

独立session、空配置、最小环境、仅127.0.0.1；服务固定映射三个UI静态文件和内存合成报告，
不服务仓库root、不读取历史私有报告、不生成ui/report.json。三个404仅证明测试服务路由拒绝，
gates的button/input抽样不替代完整源码/API审查。UI仍仅三个普通文件，无符号链接或报告；
五项相关源码三类凭据模式零匹配只是限定扫描，不保证全部敏感信息安全。

Docker仅只读复核门禁，未探测daemon或执行容器；批准本地digest镜像、可信CLI/socket与完整
执行许可未确认。凭据轮换确认及额外live许可仍缺；没有凭据操作、模型实验、安装、拉镜像、
提交、推送、合并、部署或删除用户文件。baseline→隔离审批→多Agent→memory顺序不变。
下一安全增量优先独立截图视觉审阅或可信报告绑定设计；完整无障碍/跨引擎/真机仍待完成。
交付摘要：`.workbuddy/outputs/overview-20261121-d39.md`；首次失败与独立复验均保留在runs。

## 2026-11-21 D40 门禁声明信任边界（05:08 轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **dirty 工作树**，保留既有修改，未提交。
仓库cwd/进程归属检查未发现明确独立开发写入者，不作为全局锁。本轮修改app.js、index.html、
test_ui_report.py，并同步六份文档；exporter、schema版本、CSS和执行器未改，无执行/审批HTTP接口。

缺口：exporter固定未通过门禁，但浏览器直接输入仍接受`gates[].status="passed"`；唯一明确的
Commit未绑定警告来自可替换notice。新增12个门禁状态参数化实例及1个静态警告守卫，先运行
`-k 'claim_gate_pass or binding_warning'` 得 **5 failed、8 passed、416 deselected（0.77s）**，
确认四类门禁均可伪造通过且缺静态警告，然后修复；未将此预期失败计作最终通过。

产品现仅接受pending/blocked，passed使整份导入失败关闭；任务passed语义不变。来源标签注明
操作者声明，HTML固定警告不依赖notice，备注标为不可信文本；继续textContent安全渲染。
不验证签名、工作树或报告绑定，不进一步收紧门禁id/title/detail；不能保证自由文本声明真实。

### D40 本轮实际命令与结果

使用现成托管Python venv `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`、
Node22.22.2，pytest PATH前置其bin；无依赖安装。恢复上下文后收取已运行结果，未重复启动全套。

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **429 passed，1.33s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1227 passed，28.91s**；显式排除真实Docker，不用skip冒充隔离验收 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，OK — no findings |
| `git diff --check` | 通过 |
| `python -B runs/ui-trust-20261121-0508/check_trust.py` | 退出0，真实Chromium **34项通过** |

浏览器证据：`runs/ui-trust-20261121-0508/acceptance.json`，error=null，browser_closed=true，
server_closed=true；五项源码SHA-256一致。指纹标识本地dirty内容，不是签名或可信绑定。

1440×1000与390×844两视口，每视口15项：正常投影/任务通过、无通过门禁徽标、无执行控件；
逐一篡改baseline/docker/multi-agent/memory为passed时拒绝并保留静态警告；空备注/恶意HTML
不能移除警告或执行脚本；警告可见且页面无横溢出；恢复正常报告后无伪造状态残留。
另含3个非白名单路由404及1项源码指纹检查。截图生成但未完成视觉审阅。
`scrollIntoView`仅用于展示警告，不是键盘、焦点或完整无障碍验收；控件抽样不替代完整API审查。

仅fake/synthetic_fixture经真实exporter内存投影，独立浏览器session、空配置、最小环境、
仅127.0.0.1；固定服务三个UI文件和合成报告，不服务仓库root，不读取历史私有报告或.env，
不生成ui/report.json。404只证明此测试服务路由限制；未完成跨引擎/真机/完整WCAG或可信绑定。

Docker仅只读复核测试门禁，未探测daemon或执行容器；批准本地digest镜像、可信CLI/socket与
完整执行许可未确认。凭据轮换及额外live授权仍缺，未操作凭据/模型；无安装、拉镜像、提交、
推送、合并、部署或删除文件。baseline→隔离审批→多Agent→memory顺序不变。
下一安全增量优先可信报告绑定方案或独立截图视觉审阅，不把展示修复当作门禁完成。
交付：`.workbuddy/outputs/overview-20261121-d40.md` 及本轮acceptance.json。

## 2026-11-21 D41 门禁清单完整性（06:08 轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + **dirty工作树**；原有修改全部保留，未提交。
读取自动化历史、HANDBOOK/plan、最近工作记录并核对任务；仓库cwd仅见当前会话链，未发现
明确独立开发写入者（不是全局锁）。本轮仅改ui/app.js、tests/test_ui_report.py及六份文档；
exporter/schema版本、CSS/HTML、执行器和依赖不变，无执行/审批HTTP接口。

D40拒绝passed但仍接受空/不完整门禁清单。本轮以四项长度、固定ID集合和去重联合校验，
要求baseline/docker/multi-agent/memory各一次；遗漏、重复、未知、额外项均拒绝整份报告。
完整清单允许重排，沿输入顺序展示；不补造缺失项，任务passed及pending/blocked限制不变。
新增8实例先红：**6 failed、2 passed、429 deselected，0.51s**；失败证据保留于before-tests.txt。
独立只读源码复核未发现明显回归，仅为静态复核，不替代运行结果。

### D41 本轮实际命令与结果

项目root，Python使用 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`，Ruff
使用同目录可执行文件；Node使用 `/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin/node`；
pytest PATH前置托管Node bin，无安装。以下均本轮实际运行，不是历史CI或干净HEAD结果：

| 命令 | 实际结果 |
|---|---|
| `python -B -m pytest -q -p no:cacheprovider tests/test_ui_report.py` | **437 passed，1.85s** |
| `python -B -m pytest -q -p no:cacheprovider --ignore=tests/test_execution_docker.py` | **1235 passed，29.39s**；显式排除真实Docker，不以skip冒充验收 |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | All checks passed |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过；文档收尾复查通过 |
| `python -B runs/ui-gate-inventory-20261121-0608/check_inventory.py` | 退出0，真实Chromium **40项通过** |

证据：`runs/ui-gate-inventory-20261121-0608/`，含修复前输出、ui-tests.txt、offline-tests.txt、
check_inventory.py、acceptance.json及两张截图。acceptance状态passed、error=null，浏览器/服务
均关闭、五项源码SHA-256一致；指纹仅标识dirty文件，不是签名或可信报告—commit绑定。

1440×1000/390×844各18项：六类无效清单拒绝及静态警告保留（12项）；正常/重排清单的任务
passed保留、四门禁渲染且无执行控件、无整页横溢出（6项）。另加三非白名单路由404与指纹检查。
每次重新导航，从拒绝恢复到完整报告；未覆盖同页面热更新，因为产品无该入口。仅合成fake报告
经真实exporter内存投影；独立session、空配置、最小环境、127.0.0.1固定路由服务，不服务仓库root，
不读历史私有报告、不生成ui/report.json。截图读取未返回可视内容，视觉审阅仍未完成。

安全检查：ui仅三个普通静态文件、无符号链接或report.json；五项相关源码指定三类凭据模式
零匹配（非全面秘密扫描）。未读取.env、密钥、完整环境或原始敏感转录。Docker仅只读复核测试
门禁，未探测daemon或执行容器；批准本地digest镜像、可信CLI/socket及完整许可仍未确认。
凭据轮换确认和额外live许可仍缺，未进行凭据或模型操作；未安装、拉镜像、提交、推送、合并、
部署或删除用户文件。baseline→隔离审批→多Agent→memory顺序不变。

局限：title/detail仍为不可信自由文本，清单完整不等于内容真实，未验证签名或可信绑定；不是
完整WCAG、跨引擎或真机验收。下一安全增量优先可信报告绑定方案或独立视觉审阅，不继续用
展示层测试代替运行门禁。交付 `.workbuddy/outputs/overview-20261121-d41.md`及acceptance.json。

## 2026-11-21 07:08 D42：来源绑定最小设计与既有链路复验

本轮基点 `36338789f548dad8e514b3132ae8596dec7a2343` + 既有dirty工作树，保留全部既有改动；
不是干净HEAD或远程CI证据。仓库cwd进程核对未发现明确独立开发写入者（非全局锁）。
只改六份主要文档及独立验收记录，未修改UI/exporter/pytest测试/runner/执行器或schema。

architecture §18.3.1及decisions D42新增**设计而非实现**：将操作者声明、本地字节一致性、
受信来源分开。拟议私有sidecar绑定report/投影/实际执行快照/安全输入；第一版拟只绑定
不可变干净快照，dirty仅记录局部指纹并保持unbound，不清理或自动提交现有工作树。
只读设计审查指出摘要不能证明实际从快照执行，已补受信启动器和签名渠道责任：不能对任意
用户上传报告补签；必须由受控执行渠道生成声明，信任策略位于报告外。签名封装/信任根待审，
未产生或读取密钥；本轮没有新验证器、sidecar或可信来源测试通过的结论。

下一实现切片：先评审并实现纯合成输入的独立本地一致性CLI，先写篡改/重放/路径/输入范围
回归；不得将其local_consistent误称可信来源。来源信任与运行gate分别审查；D40/D41固定警告、
门禁pending/blocked和四ID完整性保持。独立视觉审阅也仍是可选安全工作。

### D42 本轮实际验收

项目root执行，Python使用 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`，
Node使用 `/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin/node`；无安装。

| 实际命令 | 本轮结果 |
|---|---|
| `python -m pytest tests/test_ui_report.py -q` | **437 passed，1.92s** |
| `python -m pytest -q --ignore=tests/test_execution_docker.py` | **1235 passed，29.21s**，明确排除Docker，非skip验收 |
| `python runs/ui-binding-design-20261121-0708/check_inventory.py` | 真实Chromium **40项通过**；browser_closed/server_closed=true，error=null |
| `python -m ruff check mas bench scripts tests` | **失败：50项**；未指定CI规则集，涉及BLE001/UP/TRY004/I001等，保留ruff.txt，未自动修复 |
| `python -m ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | **通过**；规则与`.github/workflows/ci.yml`第43行一致，不代表上行问题已修复 |
| `node --check ui/app.js` | 退出0 |
| `python scripts/robustness_check.py --strict` | 29 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过 |

首次Ruff失败使其后串联的JS/strict命令未执行，随后已明确补跑；不能将首次检查写成通过。
本轮不扩大成全仓lint重构，50项保留为后续规则/兼容性评估项，不修改规则配置来掩盖失败。

证据使用独立 `runs/ui-binding-design-20261121-0708/`，不覆盖D41。包含pytest-ui.txt、
pytest-offline.txt、ruff.txt、ruff-ci.txt、robustness.txt、js-check.txt、safety.json、浏览器脚本、
acceptance.json及两张截图。浏览器重跑D41既有矩阵，非新增40项：1440×1000/390×844，六类
无效门禁清单失败关闭及固定警告、完整/重排清单、任务passed、无执行控件、无整页横溢出，
另有三非白名单路由404及源码指纹核对。固定资源映射/内存合成报告/独立session/空配置/
最小环境/127.0.0.1；无私有报告读取，无ui/report.json，浏览器及服务已关闭。
五项源码指纹最终一致，且与D41证据相同；这些指纹不是完整源码证明或可信绑定。
UI仅三个普通静态文件，无符号链接；五项源码的三类凭据模式零匹配，非全面秘密审计。

本轮未执行Docker/live或凭据操作，未探测daemon；获批准镜像/可信配置/完整执行许可、
凭据轮换确认和额外live许可仍缺。未安装、拉镜像、提交、推送、合并、部署或删除用户文件。
截图未独立视觉审阅，完整无障碍/跨引擎/真机仍未完成；绑定设计不计作绑定实现或验收通过。
交付 `.workbuddy/outputs/overview-20261121-d42.md` 及本轮acceptance.json。

## 2026-11-21 D43：已有合成本地一致性 CLI 收尾（09:11轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty；没有新提交。先读自动化记录、
HANDBOOK、plan及当日日志，任务列表为空。发现08:20–08:22新增但尚未记入D42文档的
`scripts/verify_local_bundle.py`、`tests/test_local_consistency.py`；保留其内容，未归为本轮新写。
限定cwd/进程名检查未发现独立开发写入者（非全局锁）；七项源码指纹本轮前后稳定。
本轮选取一个收尾增量：审阅已有实验CLI、独立本地/浏览器复验及同步六份文档，产品源码未改。

实验契约见architecture §18.3.1 D43：固定受控合成目录及四成员，不透明payload，仅字节数/hash
与外部run/commit预期检查；无sidecar为unbound，提供但损坏为invalid，匹配为local_consistent。
结果始终trusted_origin=false/source_binding=unbound，不能导入UI升级gate。69项覆盖篡改、
错误run/commit、封闭schema、畸形/重复key、超限、路径/祖先软链、FIFO/目录/硬链、观察到的
文件/根替换、读后同inode修改、sidecar消失、错误诊断脱敏、真实CLI子进程及关闭失败资源清理。
联合重写payload和摘要仍可一致但不可信；错误run拒绝不是完整防重放。检查不是原子快照，
不验证源码存在/内容、实际执行、report/project语义、输入清单完整性或签名信任。

### D43 本轮实际验收

使用现成隔离Python `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python` 和
Node `/Users/zicheng/.workbuddy/binaries/node/versions/22.22.2/bin/node`；最小环境，无安装。
命令从项目root执行，完整命令/退出码见本轮validation.json。

| 实际命令 | 本轮结果 |
|---|---|
| `python -m pytest tests/test_local_consistency.py -q -p no:cacheprovider` | **69 passed，0.18s** |
| `python -m pytest tests/test_ui_report.py -q -p no:cacheprovider` | **437 passed，1.45s** |
| `python -m pytest -q --ignore=tests/test_execution_docker.py -p no:cacheprovider` | **1304 passed，28.50s**；明确排除真实Docker，非skip验收 |
| `python runs/ui-local-consistency-20261121-0911/check_inventory.py` | 真实Chromium **40项通过**；error=null，browser_closed/server_closed=true |
| `python -m ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | 通过，仅CI指定规则；D42全规则50项历史问题未修复/未重验 |
| `node --check ui/app.js` | 退出0 |
| `python scripts/robustness_check.py --strict` | 31 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过；文档收尾再检查 |

证据 `runs/ui-local-consistency-20261121-0911/`：独立validate.py、各检查日志、validation.json、
check_inventory.py、acceptance.json、safety.json与两张截图。真实浏览器重新执行D41既有矩阵，
不是新增40项：1440×1000/390×844六类无效清单拒绝、警告保留、完整/重排清单、任务passed、
无执行控件、无整页横溢出、三非白名单路由404及源码指纹。使用固定静态映射、内存合成报告、
独立session和空配置，只绑定127.0.0.1；没有私有报告读取，没有ui/report.json。
七项源码三类凭据模式零匹配，UI仅三个普通静态文件无软链；这不是全面秘密审计或完整源码证明。
截图读取未返回可视内容，不宣称已独立视觉审阅、完整WCAG、跨引擎或真机验收。

仅只读复核Docker测试门禁，未探测daemon或执行容器；批准digest镜像、可信后端配置、完整
执行许可仍未确认。凭据轮换确认及额外live许可仍缺；无模型/凭据操作、安装、拉镜像、提交、
推送、合并、部署或删除用户文件。生产sidecar、固定执行快照、受信启动器和签名渠道仍未实现。
下一安全切片：CLI输入边界/资源释放合成拒绝路径，或独立视觉审阅；不扩大至原始私有报告。
交付 `.workbuddy/outputs/overview-20261121-d43.md`、本轮validation.json及acceptance.json。

## 2026-11-21 D44：CLI重复参数拒绝（10:11轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty，未提交；先读自动化摘要、HANDBOOK、
plan及当日记录并核对任务/工作树。限定cwd/进程名快照未发现独立开发写入者（非全局锁）。
保留已有改动，仅修改 `scripts/verify_local_bundle.py` 和 `tests/test_local_consistency.py`，
同步六份主要文档。UI/exporter/schema/执行器不变。

原argparse允许后值覆盖前值，可能使记录的预期与实际使用值存在歧义。新增SingleValueAction，
三个必填参数root/expected-run-id/expected-commit分别唯一；同值重复也拒绝。在解析阶段返回
固定invalid JSON/退出1，stderr为空，不回显路径/哨兵，不进入open_root。12实例覆盖三个参数
×同值/异值×空格/等号语法，每个同时测试main及最小环境真实子进程。先写回归再修代码：
修复前 **12 failed，69 deselected，0.62s**，原失败日志保留；修复后结果如下。

### D44 本轮实际验收

使用现成隔离Python与managed Node，完整绝对路径/命令/退出码见本轮validation.json；无安装。

| 实际命令 | 本轮结果 |
|---|---|
| `python -m pytest tests/test_local_consistency.py -q -p no:cacheprovider` | **81 passed，0.79s** |
| `python -m pytest tests/test_ui_report.py -q -p no:cacheprovider` | **437 passed，1.74s** |
| `python -m pytest -q --ignore=tests/test_execution_docker.py -p no:cacheprovider` | **1316 passed，28.33s**；显式排除真实Docker，不以skip充当隔离验收 |
| `python runs/ui-cli-arguments-20261121-1011/check_inventory.py` | 真实Chromium两视口 **40项通过**；error=null，browser_closed/server_closed=true |
| `python -m ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | 通过；仅CI指定规则，D42全规则50项历史问题未修复/未重验 |
| `node --check ui/app.js` | 退出0 |
| `python scripts/robustness_check.py --strict` | 通过，无发现 |
| `git diff --check` | 通过 |

证据 `runs/ui-cli-arguments-20261121-1011/`：before-tests.txt、validate.py、各检查日志、
validation.json、check_inventory.py、空browser-config.json、acceptance.json和截图。
七项源码/测试指纹验收期间稳定。浏览器是本轮重新执行D41既有合成矩阵，不是新增40项，
也不是CLI/UI集成：1440×1000/390×844无效门禁清单拒绝、警告保留、完整/重排清单、任务passed、
整页不横溢出、三非白名单路由404。白名单静态服务仅绑定127.0.0.1，使用独立session/空配置；
浏览器与服务已关闭。本轮未做截图视觉审阅，不宣称完整WCAG、跨引擎或真机验收。

CLI始终trusted_origin=false/source_binding=unbound，仅合成字节一致性；生产sidecar、固定执行
快照、受信启动器及签名渠道未实现。Docker仅只读复核现有测试门禁，未探测daemon/运行容器；
获批准digest镜像及完整执行许可仍未确认，凭据轮换确认与额外live许可仍缺。不读取.env/密钥、
不运行模型、不安装/拉镜像、不提交/推送/合并/部署/删除用户文件。
下一安全增量优先资源释放拒绝路径专项或独立视觉审阅；不扩大至私有报告，运行门禁顺序不变。
交付 `.workbuddy/outputs/overview-20261121-d44.md` 及本轮validation.json/acceptance.json。

## 2026-11-21 D45：描述符所有权回归（11:08轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty，未提交；保留既有改动。
读取自动化/当日记录、HANDBOOK、最新plan并核对任务及cwd进程，只发现本会话进程树，
未发现明确独立开发写入者（不是全局写锁）。仅修改tests/test_local_consistency.py及六份主要
文档；CLI、UI、exporter和执行器均不变。不把既有dirty改动归为本轮新增。

新增13个真实FD故障注入/正常退出实例：正常、缺sidecar、根遍历打开失败、成员打开/读取/
fstat失败、清单解析/摘要拒绝、最终路径stat失败、根重开失败、读取/清单中断及成员关闭后报错。
跟踪FD所有权（允许编号复用）、精确关闭次数，并以真实fstat/EBADF复核无残留；测试finally兜底
清理，防止失败污染后续测试。普通拒绝诊断不泄露路径/哨兵，中断传播且不输出JSON。
首次运行 **13 passed、81 deselected，0.13s**；没有红测或生产泄漏修复，不虚构先红后绿。
独立只读审阅提醒不是“全部退出路径”，已将测试命名限定为selected；已有父目录关闭失败
清理子FD测试保留。关闭故障仅模拟已完成关闭后报错，不覆盖OS close/EINTR歧义或所有故障点。

### D45 本轮实际验收

现成隔离Python/managed Node与最小子进程环境；实际完整路径及命令见validation.json。

| 实际命令 | 本轮结果 |
|---|---|
| `python -B -m pytest tests/test_local_consistency.py -k descriptor_ownership -q -p no:cacheprovider` | **13 passed，81 deselected，0.04s**（记录复验） |
| `python -B -m pytest tests/test_local_consistency.py -q -p no:cacheprovider` | **94 passed，0.44s** |
| `python -B -m pytest tests/test_ui_report.py -q -p no:cacheprovider` | **437 passed，1.10s** |
| `python -B -m pytest -q --ignore=tests/test_execution_docker.py -p no:cacheprovider` | **1329 passed，20.91s**；显式排除真实Docker，不以skip充当验收 |
| `python -B -m ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | 通过；仅CI指定规则，D42历史全规则问题未修复/未重验 |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 31 Python files / 62 tracked files，无发现 |
| `git diff --check` | 通过 |

证据 `runs/cli-resource-20261121-1108/`：validate.py、validation.json及八项日志。七项源码/测试
指纹在验收期间稳定；除本轮修改的test_local_consistency.py外，六项与D44指纹一致。ui仅三个
普通静态文件，无符号链接或report.json。敏感文件只核对Git排除/未跟踪状态，不读取内容。
本轮**没有启动浏览器**；D44的40项仅历史，不作为本轮实测，不宣称CLI与UI已集成。

CLI仍永久trusted_origin=false/source_binding=unbound。合成故障注入不是隔离或生产可信绑定。
未探测Docker daemon或执行容器；批准本地digest镜像/完整执行许可、凭据轮换与额外live许可
仍未确认。未操作模型/凭据、安装/拉镜像、提交/推送/合并/部署或删除用户文件。
下一安全增量优先独立视觉/无障碍审阅；不要重复参数判重/同一释放矩阵或用展示测试代替运行gate。
交付 `.workbuddy/outputs/overview-20261121-d45.md` 与本轮validation.json。生产可信绑定、完整
视觉/无障碍、跨引擎/真机及运行门禁仍未完成。

## 2026-11-21 D46：指定重排与文字对比度（12:08轮次）

基点 `36338789f548dad8e514b3132ae8596dec7a2343` + dirty，未提交，保留全部既有改动。
核对自动化/项目日志、手册/计划、Git与cwd进程，仅见同一WorkBuddy进程树；不是全局写锁。
本轮不改产品源码/测试，只新增 `runs/ui-reflow-20261121-1208/` 的合成验收脚本/证据及同步六文档。

### D46 实际浏览器验收

现成managed Node/Chromium，独立session、空显式配置和最小环境；仅环回固定白名单服务，
报告由exporter在内存生成（fake、synthetic_fixture，两项任务），不读取私有报告、不生成ui/report.json。
最终 **46项断言通过，error=null**：
- 320×844、390×844、1440×1000，四视图共12组合：正确面板、无整页横向溢出、指定文本对比度，36项。
- 三视口Enter激活任务：详情焦点落点和标题外围7px几何空间，6项；程序聚焦只设置起点，不等于完整Tab序列。
- 私有报告/仓库文档/脚本3个路径返回404，1项七文件指纹稳定。
- 指定文字及其实际文本子节点共161样本（跨视口重复采样），最低计算对比度 **4.8237217727:1**。
  算法限定不透明sRGB实色，相关图片、透明合成/filter/blend不冒充受支持样本；不是完整页面文字/
  图表/非文字/焦点环/placeholder/所有交互态对比度审核。

初次运行320四视图12项通过后，视口外任务按钮的自动点击被拒绝；`acceptance-initial.json`
保留该中断，`browser-command-error.json`记录具体视口外原因。改用程序聚焦+真实Enter激活后
完成矩阵；不是生产缺陷红绿修复。独立只读审阅促使检查脚本限定sRGB并包含文本子节点。
浏览器和服务均已关闭。生成12张全页PNG，分别读取320/1440概览仍无可视内容，**视觉审阅未完成**；
只验证文件签名/尺寸，不宣称看过图像。窄屏是桌面浏览器viewport，不是400%真实缩放/真机。

### D46 实际本地验收

| 命令（完整绝对路径见validation.json） | 结果 |
|---|---|
| `python -B -m pytest tests/test_ui_report.py -q -p no:cacheprovider` | **437 passed，0.84s** |
| `python -B -m pytest -q --ignore=tests/test_execution_docker.py -p no:cacheprovider` | **1329 passed，19.45s**；明确排除Docker |
| `python -B -m ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | 通过，仅CI指定规则；D42全规则历史问题未修复/未重验 |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 无发现 |
| `git diff --check` | 通过，文档收尾后再复查 |

七项产品源码/测试指纹在浏览器和本地验证中一致，全部与D45相同；ui仅三个普通静态文件。
敏感文件仅检查Git排除/未跟踪状态，未读内容。不访问模型/凭据，不探测daemon、不运行容器，
不安装/拉镜像/提交/推送/合并/部署/删除用户文件。可信来源仍unbound；批准本地digest镜像/
完整执行许可、轮换确认与额外live许可仍缺。未完成屏幕阅读器、跨引擎、真机、完整WCAG及可信绑定。
下一切片优先真正可查看的视觉审阅或独立缩放/文本间距检查，不重复本轮重排或FD矩阵；
图像输入若仍不可用，应明确阻塞，不能反复生成截图当成视觉进展。
交付 `.workbuddy/outputs/overview-20261121-d46.md`、本轮acceptance.json/validation.json及两张概览截图。

## 2026-11-21 D47：文本间距专项（13:08轮次）

基点`36338789f548dad8e514b3132ae8596dec7a2343` + dirty，保留已有改动且未提交。
读自动化/当日记录、手册和最新计划；cwd/父子进程仅见当前WorkBuddy进程树，不视为全局锁。
不改产品UI/exporter/CLI/pytest测试/执行器；新增独立验收脚本及证据，同步六份主要文档。

### D47 浏览器实际结果

现成managed Node/Chromium，独立session、空显式配置、最小环境，环回服务仅提供UI三文件与
内存合成投影（fake/synthetic_fixture，两任务）。未读取私有报告、未生成ui/report.json或截图。
同时覆盖`line-height:1.5`、`p margin-bottom:2em`、`letter-spacing:.12em`、`word-spacing:.16em`。
审阅修订版`runs/ui-spacing-20261121-1308-verified/acceptance.json`：**89项通过，error=null**。
- 320×844、701×844、1440×1000：四视图×每组合5项=60项，含实际样式、面板、整页宽度、
  HTML文本Range裁剪、按钮/badge/tag含嵌套文本的框内几何；表格自身可横滚不当作页面溢出。
- 三视口每组8项=24项：搜索、状态筛选、详情Enter焦点/内容、标题外围7px空间、详情页面宽度、
  指定文本裁剪、详情样式覆盖及Enter返回任务。程序focus只设置起点，不宣称完整Tab路径。
- 人工裁剪负对照1项、私有报告/仓库文档/脚本路径404三项、七文件指纹稳定1项。
- 共15个布局采样组合，1570个HTML文本矩形、204个按钮/标签矩形样本（跨视口和状态重复采样）；
  全部组合无整页横滚，无指定裁剪/框外文本命中。不是1570个独立内容或完整可读性证明。

首轮`runs/ui-spacing-20261121-1308/`83项通过；只读审阅发现探针直接文本会漏嵌套span、框检查
可能空样本通过、border-box裁剪边界偏松及详情态覆盖不足。保留首轮原样，verified补closest所属
按钮/标签、非空样本、client边界、滚动轴限定、详情间距/宽度及finally HTTP清理，不是产品修复。
两轮浏览器/服务均关闭。当前探针明确不覆盖SVG/native input/select字形、clip-path、遮挡/重叠、
滚动祖先外层同轴嵌套裁剪、屏幕阅读器、跨引擎、实际缩放或视觉审阅；不能据此宣称完整WCAG。

### D47 本地实际结果

命令和退出码见`runs/ui-spacing-20261121-1308/validation.json`，输出同目录留存：

| 检查 | 结果 |
|---|---|
| `python -B -m pytest tests/test_ui_report.py -q -p no:cacheprovider` | **437 passed，0.81s** |
| `python -B -m pytest -q --ignore=tests/test_execution_docker.py -p no:cacheprovider` | **1329 passed，19.36s**；显式排除Docker |
| `ruff check --no-cache --select E4,E7,E9,F --line-length 100 mas bench scripts tests` | 通过，仅CI指定规则；D42全规则历史问题未修复/未重验 |
| `node --check ui/app.js` | 退出0 |
| `python -B scripts/robustness_check.py --strict` | 无发现 |
| `git diff --check` | 通过；文档收尾后另行复核 |

七项源码/测试在两轮浏览器、本地验证与收尾一致，全部与D46一致；ui仅三普通静态文件，无符号链接。
仅核对.env的Git忽略/未跟踪状态，不读内容。未探测daemon或运行容器/模型，未操作凭据，未安装、
拉镜像、提交、推送、合并、部署或删除用户文件。Docker批准digest镜像/完整执行许可、凭据轮换、
额外live许可未确认；CLI永久unbound，生产可信绑定未实现，baseline→隔离审批→多Agent→memory顺序不变。
下一安全增量优先原生筛选控件/图表的独立可读性审阅；须具备可查看图像或对应可靠检查，不重复本轮
矩阵，不生成未审阅截图充数。如无安全且可靠的新检查，报告阻塞停止。交付overview-20261121-d47.md、
verified/acceptance.json及本轮validation.json。

## 历史并行推进计划 — 2026-11-19

| 工作线 | 下一步 | 验收边界 |
|---|---|---|
| PR2 隔离与审批 | 补显式 opt-in 的真实 Docker 测试入口；daemon 可用且获得授权后再执行 | 目前 **BLOCKED / daemon unavailable**；新增测试、mock 通过或 skip 都不是实际 Docker 验收 |
| 只读 UI | `ui/` 原生 HTML/CSS/JS，零第三方依赖；overview / task 筛选与详情 / gates / design | 离线验证四视图、空值/错误、筛选与安全文本渲染；无执行/审批 HTTP API |
| 数据投影 | `scripts/export_ui_report.py` 将 runner schema 2 报告投影到白名单 `ui/report.json` | 嵌套字段白名单、类型/长度校验、来源 commit、null 与 token 来源；不输出凭据、转录或工具输出 |
| 主设计手册 | 同步 README、HANDBOOK、architecture、plan、decisions、DEV_PROMPT | 实现/目标矩阵、浅色/深色文字/teal、focus/reduced motion/responsive、数据安全边界及 checklist 与代码一致 |
| 后续实验 | baseline 受控反馈对比；前置 gate 通过后再 live multi-agent，再 memory/evolution | multi-agent 保持默认关闭且串行，memory 未实现；不得把 UI 或离线回放当作解锁证据 |

以上 UI 与导出器是本轮实现目标，不表示本次文档编辑已完成代码或联合验收。验收时记录真实
命令和结果；历史 `edf2508` 的 **19/45、231 calls、485,621 tokens、636.43 s** 不变，
不得标为当前新验收。视觉检查包括键盘可见 focus、reduced motion 与窄屏布局。

导出器完成后的命令约定（项目 root）：

```bash
python scripts/export_ui_report.py --report <report.json> --out ui/report.json --commit <SHA>
# 推荐：只 serve ui/，先审核其中的文件和符号链接
python -m http.server 8765 --bind 127.0.0.1 --directory ui
```

如需开发本地联查源码相对文档入口，可临时从项目 root 使用：

```bash
python -m http.server 8765 --bind 127.0.0.1
```

此时 UI 入口为 `/ui/`。root 服务可能暴露私有仓库文件，**不推荐托管项目 root**；正式只发布
审核后的 `ui/`。`../docs/HANDBOOK.md` 等是本地源码入口，仅 serve `ui/` 不会提供这些文件；
手册须单独发布并配置链接，不通过扩大服务根目录解决。详细契约见 architecture §18，
同步 checklist 见 HANDBOOK §0.4。本次只同步六份既有文档，不读 `.env`、不提交、
不预写 pytest/Docker/live/CI 的新结果。

## Standing rules

- Two people, broad shared ownership — no fine-grained directory split. Only avoid editing the
  same file simultaneously.
- **Both** people commit daily from day 1 — the commit history must show significant
  contributions from every member, and it cannot be reconstructed later.
- Any number in the report must come from `report.json`, never from memory.
- CI must be green on `main` before a phase is called done (see `.github/workflows/ci.yml`).
