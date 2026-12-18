# EVO-MAS — Evolutionary Multi-Agent Collaboration System

[![CI/CD](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml/badge.svg)](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml)

EVO-MAS 让四个智能体协作完成一个目标，并把交接、审阅和验收过程留成可核对的证据。

课程期末项目 · 仓库 https://github.com/oran2e/evo-mas · 2 人团队 · 最后核对 2026-12-07

2026-12-07 19:08 状态复核：保留基点 `4641ce3` 和现有未提交修改；本轮复跑只读报告专项与本地检查，没有满足启动 Docker 隔离验收的条件。Docker daemon 当前不可用；539 项 UI 专项、指定 Ruff、两份 UI JS 语法和 diff-check 通过。code-only strict 仍有六条 R8 MEDIUM 并退出 1，hygiene 未运行。未改产品代码/测试，也未安装、拉取镜像、运行 live 或操作凭据。详见[本轮记录](docs/plan.md#2026-12-07-1908-docker门禁复核与只读回归)。

2026-12-07 18:08 增量：对只读报告页执行真实 Chromium 静态链路补验，覆盖有效快照、摘要总数冲突、摘要通过数冲突、任务判定冲突和恢复有效快照 5 个场景，共 59 组断言通过；冲突均失败关闭，恢复后可重新导入。仅访问同源静态资源与 `report.json`，未出现工作台 `/api/...` 请求。`tests/test_ui_report.py` 539 passed；指定 Ruff、两份 UI JS 语法与 diff-check 通过。code-only strict 仍有六条 R8 MEDIUM，退出 1；未做后端、Docker/live 或付费实验验收。见 [当前验收记录](docs/plan.md#2026-12-07-1808-矛盾报告浏览器失败关闭复验)。

2026-12-07 17:08 增量：只读报告页现在拒绝摘要总数或通过数与任务列表不一致的静态快照。新增三项合成回归，`tests/test_ui_report.py` 539 passed；指定 Ruff、两份 UI JS 语法与 diff-check 通过。code-only strict 仍有六条 R8 MEDIUM，退出 1；本轮未做浏览器、后端、Docker/live 验收。见 [当前验收记录](docs/plan.md#2026-12-07-1708-报告摘要一致性校验)。

2026-12-07 当前增量：在只读报告页使用合成数据完成导出器与真实浏览器渲染验收，覆盖概览、任务详情、门禁、键盘标签导航、缺报告失败关闭和 axe 检查（40 passes / 0 violations）。`tests/test_ui_report.py` 536 passed；指定 Ruff、JS 语法与 diff-check 通过。code-only strict 仍被6条R8 MEDIUM阻断，hygiene未运行；不构成后端/Docker/live验收。见 [本轮证据](docs/plan.md#2026-12-07-只读报告-ui-与导出器浏览器验收)。

2026-12-04 当前增量：逐项登记异常/返回stderr两个脱敏canary，六处用途绑定全部完成；原六条R8及strict阻断保留。新增6项绑定失效实例，精确检查同文件/函数的变更范围；本轮 **817 passed / 0 skipped（1.35s）**，指定Ruff、旧UI JS和diff通过。57源码code-only普通0、strict1，完整hygiene未运行；浏览器视觉、可信来源与Docker/live门禁保持，本轮未执行这些验收。见 [本轮证据](docs/plan.md#2026-12-04-脱敏canary用途登记收尾)。下方为历史时点。

2026-12-03 前序增量：独立登记MarkdownTools路径拒绝用途，累计四项，余两个脱敏canary待审阅；六条R8保持。新增3项失效回归，并修正内容变异测试以保持装饰器语法有效；最终 **810 passed / 0 skipped（1.16s）**，指定Ruff、旧UI JS及diff通过。57源码code-only普通0、strict1，完整hygiene未运行；本轮没有浏览器或Docker/live验收，相关门禁保持。见 [本轮证据](docs/plan.md#2026-12-03-markdowntools路径拒绝用途登记)。下方为历史时点。

2026-12-03 前序增量：独立审阅并登记Workspace路径拒绝样本，累计三项用途绑定，余三处待审阅；六条R8保留。新增3项绑定失效回归，保护同文件未登记告警；本轮离线集合 **798 passed / 0 skipped（1.16s）**，指定Ruff、旧UI JS及diff通过。57源码code-only普通退出0、strict退出1，完整hygiene未运行；浏览器视觉、可信来源与Docker/live门禁保持，本轮未执行这些验收。见 [当前证据](docs/plan.md#2026-12-03-workspace路径拒绝用途登记)。下方为历史时点。

2026-12-03 前序增量：独立审阅并登记manifest绝对路径拒绝样本，累计两项用途绑定，余四处待审阅；六条R8仍保留。新增3项绑定失效回归，本轮离线集合 **695 passed / 0 skipped（1.12s）**，指定Ruff、旧UI JS及diff通过。57源码code-only普通退出0、strict退出1，完整hygiene未运行；本轮无浏览器/Docker/live验收，视觉、来源及真实执行门禁保持。见 [当前证据](docs/plan.md#2026-12-03-manifest拒绝样本用途登记)。

2026-12-03 前序增量：逐项审阅后登记首个Git remote拒绝负例用途，原R8 MEDIUM保留，其余五处待登记。绑定真实源码并验证内容/行号/函数变化使登记失效；离线集合 **677 passed / 0 skipped（1.15s）**，指定Ruff、旧UI JS及diff通过。57源码仍六条R8，普通code-only退出0、strict退出1；完整hygiene、浏览器视觉、Docker/live未验收。见 [当前证据](docs/plan.md#2026-12-03-git-remote-首项用途登记)。下方空表描述为历史状态。

2026-12-03 前序增量：R8用途审计已接入CLI，无效声明产生独立HIGH并阻断普通/strict；合法注记保留原R8。审阅常量表为空，六处样本尚未登记。新增17项回归先红后绿，最终两模块 **659 passed / 0 skipped（0.98s）**；指定Ruff、旧UI JS和diff通过。57源码六条R8保留，code-only普通退出0、strict退出1，完整hygiene未运行；本轮无浏览器/Docker/live或凭据操作，视觉、来源及真实执行门禁保持。见 [验收与下一步](docs/plan.md#2026-12-03-r8声明cli接入)。下方结果为历史时点。

2026-12-03 前序增量：已实现R8用途声明纯解析器及59项合成回归；合法声明保留原告警，CLI HIGH接入和生产审阅清单尚未实现。两模块 **642 passed / 0 skipped（0.96s）**，Ruff、旧UI JS及diff通过；57源码仍六条R8，code-only strict退出1，hygiene未运行。本轮未运行浏览器、Docker/live或凭据操作，视觉、来源与真实执行门禁保持。见 [验收与下一步](docs/plan.md#2026-12-03-r8用途声明纯解析器)。下方条目保留历史时点。

2026-12-03：完成 [R8 用途声明契约设计](docs/robustness.md#2026-12-03-r8-用途声明与拒绝契约设计完成尚未实现)，限定为可审计注记，保留原告警；解析器和声明清单尚未实现。本轮仅改文档，两模块离线复验 583 passed / 0 skipped（1.12s），Ruff、旧 UI JS 与 diff 通过；57 源码仍六条 R8，code-only strict 退出 1。截图读取仍为空，浏览器视觉及真实执行门禁保持。见 [本轮记录](docs/plan.md#2026-12-03-r8用途声明契约设计)；下方日期条目均为历史结果。

2026-11-30 文档收尾复验：补齐凌晨未完成的五主文档同步及报告引用。已有注释豁免修复只承认真正的同一行 COMMENT token；本轮未改代码、测试或 UI。重新运行扫描规则和只读导出测试，583 passed / 0 skipped（1.10s）；Ruff、旧 UI JS 语法及 diff 通过。57 份源码仍有六条 R8 MEDIUM，code-only strict 退出 1，完整 hygiene 未运行。浏览器视觉、可信来源、Docker/live、额度和凭据轮换门禁保持。见 [本轮证据与限制](docs/plan.md#2026-11-30-文档同步补齐与独立复验)；以下日期条目为历史结果。

2026-11-28 23:33：新增 `python scripts/robustness_check.py --code-only --strict`，只检查源码规则，输出明确hygiene未运行；默认完整扫描和CI保持。新增13项回归，7模块1147 passed / 0 skipped（2.36s），Ruff、旧UI JS及diff通过。当前57源码仍六项R8，局部严格检查实际退出1，完整门禁未通过。旧截图仍无法可视复核，本轮无浏览器、Docker/live或凭据操作。见 [当前证据与范围](docs/plan.md#2026-11-28-2333-仅源码安全检查入口)；以下日期条目为历史结果。

2026-11-28 16:08：R8补AST字面量解码检测，修复转义和相邻拼接等漏报，保留原正则及测试样本告警。22项新增回归先红后绿，联合7模块1134 passed / 0 skipped（2.30s），仓库Ruff、旧UI JS及diff通过；57源码仍6项R8 MEDIUM，完整strict/hygiene未运行。运行时/UI/HTTP未改，本轮无浏览器、Docker/live或凭据操作，来源、视觉和真实执行门禁保留。见 [本轮证据](docs/plan.md#2026-11-28-1608-r8字面量漏报修复)；下方带日期条目为历史结果。

2026-11-28 路径负例访问守卫：补强现有manifest与MarkdownTools用例，核对拒绝前的指定访问/dispatch边界；生产代码与安全扫描规则不变。指定5模块1018 passed / 0 skipped（2.15s），仓库Ruff、旧只读UI JS及diff通过；56源码仍6项R8 MEDIUM，完整strict/hygiene未运行。浏览器、来源及真实隔离验收仍待完成，本轮无HTTP、Docker/live或凭据操作。见 [本轮证据](docs/plan.md#2026-11-28-路径负例访问守卫)；以下均为历史轮次结果，集合不同不可直接比较测试数量。

2026-11-28 14:33：人工等待循环显式检查deadline，保留锁内复查、超时优先级和清理；新增4项边界回归。本轮指定离线集合853 passed / 0 skipped（1.77s），仓库Ruff、旧UI JS及diff通过；56源码剩6 MEDIUM（均R8），strict仍未通过。未运行浏览器、HTTP、Docker/live或凭据操作；来源与视觉验收仍待完成。详见 [当前范围与证据](docs/plan.md#2026-11-28-1433-人工等待显式截止)。以下带日期条目为历史结果，测试数量因选择范围不同不可直接比较。

2026-11-28 09:11：21文件的23项导入lint问题已修复，仓库Ruff E4/E7/E9/F/I全部通过；当前指定离线集合994 passed / 0 skipped（4.17s），旧UI JS与diff通过。56源码仍7 MEDIUM，整体strict门禁未通过；本轮未运行浏览器、HTTP、Docker/live或凭据操作。详见 [本轮范围与证据](docs/plan.md#2026-11-28-0911-导入-lint-存量收敛)。以下带日期条目保留历史结果。

2026-11-28 08:11：人工等待入口在发布前拒绝非法类型、非有限timeout及deadline，保留有限非正值立即超时。新增18项回归，指定离线集合755 passed / 0 skipped（1.37s），旧UI JS与diff通过；56源码仍7 MEDIUM、仓库Ruff23项失败，整体strict门禁未通过。未运行浏览器、Docker/live，可信来源与完整视觉/无障碍仍待完成。详见 [当前实现与证据](docs/plan.md#2026-11-28-0811-人工等待超时入口校验)。

2026-11-28：尾队列在同锁接收截止时固定处理预算，最多N次出队加一次终态检查；新增4项边界回归。当前指定离线集合737 passed / 0 skipped（2.75s），旧UI JS和diff通过。56源码剩7 MEDIUM，仓库Ruff仍23项失败，strict未满足；浏览器视觉、Docker/live及可信来源门禁不变。详见 [本轮实现与验收范围](docs/plan.md#2026-11-28-尾队列显式迭代上界)。下方日期记录为历史结果。

2026-11-27 18:24：上下文压缩已改为显式有限迭代，元数据超出6000字符且文本耗尽时固定失败；新增4项边界回归。当前离线联合测试737 passed / 0 skipped（1.15s），含旧只读UI/导出器536项；旧UI JS与diff通过。56源码剩8 MEDIUM、仓库范围Ruff仍23项失败，strict未满足；浏览器视觉、Docker/live和可信来源状态不变。详见 [本轮实现与验收边界](docs/plan.md#2026-11-27-1824-上下文压缩有限迭代)。下方带日期结果保留为历史记录。

2026-11-27 17:22 R7/R8审查：定向离线测试197 passed / 0 skipped（0.16s），旧UI JS与diff通过；扩大范围Ruff发现23项问题（21 I001、2 F401），56源码仍9 MEDIUM，strict未满足。完成三处循环终止条件及六处路径负例/脱敏用途核对，未修改生产、UI、正式测试或扫描规则。详见 [当前审查结论与下一步](docs/plan.md#2026-11-27-1722-r7r8适用性审查)。

2026-11-27 16:08 历史验收清单收敛：本轮536 passed / 0 skipped（0.94s），限定lint、旧UI JS及diff通过；生产/UI/正式测试未改。56源码仍9 MEDIUM，strict代码阈值未满足。浏览器34项流程为11月26日历史证据，当前产品四文件与其快照相同；截图视觉复核未完成，Docker/live未复验。详见 [当前验收清单与限制](docs/plan.md#2026-11-27-1608-只读导出验收收敛)。

2026-11-26 23:08 联合复验：当前导出器与旧只读UI独立快照的516项回归通过、0跳过，真实Chromium桌面/移动视口34项流程检查通过；限定lint与JS语法通过。生产/UI未改，8项证据一致性核对通过，截图已保存但未完成可视人工审阅。56个Python文件仍9项MEDIUM，strict阈值未满足；来源绑定、完整视觉/无障碍及真实Docker/live门禁不变。详见 [验收范围与证据](docs/plan.md#2026-11-26-2308-当前目录实现与只读-ui-联合复验)。

## 为什么做这个

多智能体演示常常停在"几个角色轮流发言"。EVO-MAS 要把一次协作做成**可追溯的交付**：谁产出了文件、谁审阅、宿主按什么规则验收，都能逐项查。角色在各自工作区工作，通过显式文件交接串起任务；敏感动作由宿主限制并逐次人工审批。四个角色共用一个 HKGAI 模型，差异来自提示词、上下文和工具权限。

## 核心能力

- 四个角色：coordinator 统筹委派、coder 写文件、reviewer 独立审阅、researcher 检索与文档
- 显式文件交接：`finish.artifact/files` → 宿主映射 → `delegate.files`，不靠猜目录
- 人工审批：执行代码或发布 Git 需单独配置后端，审批绑定输入快照且只对一次操作生效
- 角色独立记忆：JSON 存储 + 关键词检索，与模型训练无关
- 宿主验收：checks 按角色、路径、词串做字面 smoke，候选完成与验收通过分开显示
- automation 与 followup：周期任务可暂停并手动运行一次；后续任务新建 session，不继承旧 checks

```
目标 → 队列/Worker → Session
                      ├ coordinator → delegate → coder / reviewer / researcher
                      └ 宿主：受控工具 · 私有工作区 · 角色记忆 · checks 验收
```

## 30 秒上手

需要 Python 3.11+、Git、启用 JS 的浏览器。文件锁依赖 POSIX，Windows 用 Linux 环境。

```bash
git clone https://github.com/oran2e/evo-mas.git evo-mas-next
cd evo-mas-next
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p runs
python -m mas.web --root runs/web-demo --port 8873 --no-memory
```

打开终端输出的地址（默认 `http://127.0.0.1:8873/`）。离线上门只写固定的 `result.md`，用来检查入口；要跑真模型，用下面的 LIVE 配置。

从零安装的完整步骤、界面模板、主 Demo 目标与现场顺序见 [操作手册](docs/OPERATOR_GUIDE.md)。第一次做演示，直接看 [产品指南](docs/PRODUCT_GUIDE.md) 里三种可复制的 Demo 脚本。

## 模型配置（HKGAI）

宿主在仓库和角色工作区之外准备私有 `.env`。把凭据写进仓库、任务目标或截图会泄露密钥。

| 变量 | 含义 |
|---|---|
| `HKGAI_API_KEY` | 服务凭据 |
| `HKGAI_BASE_URL` | HKGAI HTTPS 端点；代码只接受 `hkgai.net` 或其子域、443 端口 |
| `HKGAI_MODEL` | 实际可用的模型标识 |
| `DEFAULT_TIMEOUT_S` | 可选，请求超时，默认 60 |

配置在运行时显式读取，import 时不自动加载 `.env`。Web 必须同时传 `--allow-live` 和 `--env-file`；CLI 可用显式 live 加进程环境；评测入口只从指定文件读取。三种入口的配置方式不同，不要混用。

## 三种运行入口

```bash
# 离线工作台：无需密钥，固定写 result.md
python -m mas.web --root runs/web-offline-guide --port 8873 --no-memory

# 在线工作台：文档协作演示，Python/Git 默认不可用
python -m mas.web --root runs/web-live-guide --port 8873 \
  --allow-live --env-file /absolute/path/.env --no-memory

# 单角色 CLI：离线 smoke，无需密钥
python -m mas.chat --root ./mvp-guide-offline-01 --goal '检查离线入口' --no-memory
```

按启动程序输出的 `url` 打开页面。服务绑定 `127.0.0.1`，校验 Host、Origin 和 CSRF；不要直接双击 `index.html`。

开发评测入口 `python -m bench.platform_eval` 支持 `single / multi / memory` 三种模式。它是 development harness，不是官方闭集；checks 没有 agent 字段，只验收最终提交的平面 Markdown。命令与 manifest 示例见 [操作手册 §12](docs/OPERATOR_GUIDE.md)。

## 当前状态

远端 `main` 为 `2489700`。PR #1–#11 全部合并；PR #11 的检查中 Verify（hygiene/robustness/lint/tests/smoke）通过，Package 为 skip。CI 状态按具体 HEAD 查，历史徽章不能替代当前检查。

Mid-test 已跑完三个场景（软件团队、新闻编辑部、证券基金），每个场景两个任务、四个角色：**6/6 完成，无 runtime error**，合计 111 calls、611,579 tokens、443 秒。新闻场景的 fact-checker 在没有真实来源时拒绝确认论断，判定 `NOT PUBLISHABLE`。这是单次 development 运行，没有配置 checks，也没有联网；完成不等于语义正确或官方成绩。原始记录见 [Mid-test 证据](../outputs/mid-test-2026/midtest_evidence.md) 与 `outputs/mid-test-2026/live-run/`。

本地基点为 `4641ce3`，工作树仍有未提交修改。只读报告页已用合成输入完成导出器到静态浏览器验收；12 月 7 日浏览器复验覆盖 5 个有效/矛盾/恢复场景，共 59 组断言。`tests/test_ui_report.py` 本轮重跑 539 passed，axe 自动检查为 40 passes、0 violations、0 incomplete。该结果不涵盖工作台后端、真实运行记录、Docker/live 实验或完整人工视觉审阅。Docker daemon 在 19:08 检查时不可用，故没有执行 Docker 测试。旧只读导出器使用固定父目录描述符执行创建、替换和清理，并按实际读取的输入身份拒绝硬链接别名；目录内写入者仍须可信，unlink 失败可能残留投影，close 失败不保证文件描述符释放，CLI 失败也不能证明未发布。来源绑定、跨平台和断电持久性尚未验收；57 个源码的 code-only strict 仍被 6 条 R8 MEDIUM 阻断，hygiene 未运行。详见 [最新验收与边界](docs/plan.md#2026-12-07-1908-docker门禁复核与只读回归)。

课程完成度和证据边界逐项列在 [COURSE_READINESS.md](docs/COURSE_READINESS.md)。记忆收益、真实 Git 发布、完整沙箱证据、官方闭集评测和团队贡献材料仍缺充分证据。离线测试数、界面完成度和文本 smoke 通过率不能替代这些缺口。

## 文档

| 文档 | 内容 |
|---|---|
| [操作手册](docs/OPERATOR_GUIDE.md) | 安装、启动、模板、主/备 Demo、automation、审批、故障排查 |
| [产品指南](docs/PRODUCT_GUIDE.md) | Demo 脚本、适用场景、前端简化建议、系统优化点 |
| [课程完成度](docs/COURSE_READINESS.md) | 题面对照、证据边界、非官方估分与补齐门槛 |
| [架构](docs/architecture.md) | 路由逻辑、记忆机制、沙箱实现与契约 |
| [MVP 契约](docs/MVP.md) | 协作 MVP 详细接口 |
| [项目手册](docs/HANDBOOK.md) | proposal、roadmap、交付物、报告骨架 |
| [开发 prompt](docs/DEV_PROMPT.md) | 启动开发阶段的 prompt |
| [执行记录](docs/plan.md) | 各阶段证据与状态 |
| [鲁棒性检查](docs/robustness.md) | 检查项与规则 |
| [历史日志](docs/README_ARCHIVE.md) | 从 README 移出的每日进度记录 |

## 边界与已知限制

- 单 session 内角色同步串行、共享预算；不同 job 可并发。默认 24 calls / 200,000 tokens / 300 秒 / 每 frame 12 turns，Web 最多并发 4 个 job。
- 时间预算在同步调用边界检查，不是阻塞调用的硬终止。长任务、人工等待和反复消息会耗尽预算。
- 工作区隔离的是目录、权限和上下文，不是独立 OS 沙箱；运行时仍共享宿主进程。
- 服务是本地原型。回环与 CSRF 不构成多租户认证；重启不恢复会话、工具和审批。
- JSON 记忆与关键词检索是存储经验，不是参数训练。现有证据不支持"系统越用越强"的结论。
- Web checks 最多 16 项，只做字面子串匹配。未配置或空 checks 时，正常结束也可能 `passed=false / verification=unverified`。
- 尚无官方闭集成绩；开发评测不是课程分数。

最后一次本地核对：2026-12-07 19:08；远端与历史 live 结果未在本轮复核。历史日志见 [README_ARCHIVE.md](docs/README_ARCHIVE.md)，状态口径以原始记录为准。
