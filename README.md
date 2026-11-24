# EVO-MAS — Evolutionary Multi-Agent Collaboration System

[![CI/CD](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml/badge.svg)](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml)

EVO-MAS 让四个智能体协作完成一个目标，并把交接、审阅和验收过程留成可核对的证据。

课程期末项目 · 仓库 https://github.com/oran2e/evo-mas · 2 人团队 · 最后核对 2026-11-25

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

本地工作树在 2026-11-25 00:08 后新增导出目录描述符设计与证据，尚未提交。旧只读导出器的生产竞态未修复；macOS 原语探针 7 项、安全投影 468 项通过且无跳过，53 个源码仍有 9 项 MEDIUM 告警，strict 未通过。详见 [plan 记录](docs/plan.md#2026-11-25-0008-导出目录描述符设计)。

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

最后一次核对：2026-11-25。历史日志见 [README_ARCHIVE.md](docs/README_ARCHIVE.md)，状态口径以原始记录为准。
