# EVO-MAS — Evolutionary Multi-Agent Collaboration System

[![CI/CD](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml/badge.svg)](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml)

NLP final project · 面向**可验证、可追溯交付**的多智能体协作平台
Repository: https://github.com/oran2e/evo-mas · Team of 2

> 四个角色（coordinator / coder / reviewer / researcher）在各自私有工作区协作，通过**显式文件交接**串起任务，敏感动作由宿主限制并逐次人工审批。角色共用同一个 HKGAI 模型，差异来自提示词、上下文与工具权限。

---

## 快速导航（先看这里）

| 想做什么 | 去哪里 |
|---|---|
| 从零安装、启动、跑一次 Demo | [`docs/OPERATOR_GUIDE.md`](docs/OPERATOR_GUIDE.md) |
| 模型 / 平台怎么用（配置、CLI、Web、评测） | 本文 [「如何使用本系统」](#如何使用本系统) |
| 产品视角：Demo 怎么做、适用场景、前端简化建议 | [`docs/PRODUCT_GUIDE.md`](docs/PRODUCT_GUIDE.md) |
| 老师要求对照、完成度与证据边界 | [`docs/COURSE_READINESS.md`](docs/COURSE_READINESS.md) |
| 5 分钟期末汇报 PPT 与讲稿 | `outputs/EVO-MAS_期末项目汇报版/EVO-MAS_Final_5min.pptx` |
| 系统架构 / 契约 / 记忆 / 沙箱 | [`docs/architecture.md`](docs/architecture.md) |
| 项目手册、路线图、交付物 | [`docs/HANDBOOK.md`](docs/HANDBOOK.md) |

当前功能工作台位于 `ui/app`，用 `python -m mas.web` 启动；旧 `ui/` 根目录的只读实验控制台是独立历史视图，其验收**不能替代**当前工作台。

---

## 项目当前状态（2026-11-24）

**代码与 PR**
- GitHub 上 **PR #1–#10 全部已合并**；#10 于 2026-11-24 集成进 `main`（远端 SHA `e03b7ac3e9aea96efeff16e5b744e85cf00aa1f6`），无未合并的开放 PR。
- PR #10 的检查：Verify（hygiene/robustness/lint/tests/smoke）**pass**；Package deliverables 为 skip（非失败）。
- 注意：本地工作树仍有未提交改动，主要是中文注释/docstring 英译与新增测试（功能代码基本未变）；这些改动**尚未推送到 GitHub**，本 README 的更新也在其中。以远端 main 为准判断已交付内容。

**Mid-test 真实结果（本次新跑，非官方成绩）**
- 三个场景（软件团队 / 新闻编辑部 / 证券基金）× 2 任务 = **6 次真实 HKGAI live 运行**，每次 4 角色。
- 结果：**6/6 completed、每次 4/4 角色提交文件、无 runtime error**；合计 **111 calls / 611,579 tokens / 443 秒**。
- 亮点：新闻场景 fact-checker 在无真实来源时拒绝确认论断，判定 `NOT PUBLISHABLE`——独立审阅机制真实生效。
- 边界：单次 development 运行、未配 checks（`verification=unverified`）、无联网；完成 ≠ 语义正确 ≠ 官方成绩。
- 原始证据见 `outputs/mid-test-2026/midtest_evidence.md` 与 `outputs/mid-test-2026/live-run/`。

**课程完成度（诚实口径）**
- 已实现并可展示：异构角色、委派、私聊/群聊、HITL 审批、角色独立记忆、受限文件工具、宿主验收、automation、followup、三模式开发评测。
- 仍缺充分证据：记忆带来的实际收益、当前 Web 的多角色自主协商、真实 Git 发布、完整沙箱边界、官方闭集评测、每位成员的持续贡献材料。
- 不要把离线测试数、界面完成度、文本 smoke 通过率或历史 live 摘要当成上述缺口的替代证据。

---

## 如何使用本系统

### 1. 环境

- Python 3.11+（可创建 venv）、Git、启用 JS 的浏览器。
- 文件安全与锁实现依赖 POSIX；Windows 建议用 Linux 环境。
- 依赖：`openai>=1.40,<2`、`python-dotenv>=1.0,<2`、`pytest>=8.0,<9`、`ruff>=0.6,<1`。无需前端构建步骤。

```bash
git clone https://github.com/oran2e/evo-mas.git evo-mas-next
cd evo-mas-next
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p runs
```

### 2. 模型配置（HKGAI）

宿主在仓库与角色工作区**之外**准备私有 `.env`。变量名（**不要写进仓库、目标文本或截图**）：

| 变量 | 含义 |
|---|---|
| `HKGAI_API_KEY` | 服务凭据 |
| `HKGAI_BASE_URL` | HKGAI HTTPS 端点，代码校验仅允许 `hkgai.net` 或其子域、443 端口 |
| `HKGAI_MODEL` | 实际可用的模型标识 |
| `DEFAULT_TIMEOUT_S` | 可选，请求超时，默认 60 |

配置只在运行时显式读取，不在 import 时自动发现 `.env`。Web 必须同时传 `--allow-live` 与 `--env-file`；CLI 可用显式 live + 进程环境；评测入口只从指定文件读取，不合并进程环境——三种入口的配置习惯不要混用。

### 3. 三种运行入口

```bash
# A. 离线工作台（无需密钥；固定写入 result.md，只做入口检查）
python -m mas.web --root runs/web-offline-guide --port 8873 --no-memory

# B. 在线工作台（文档协作演示；Python/Git 默认不可用）
python -m mas.web --root runs/web-live-guide --port 8873 \
  --allow-live --env-file /absolute/path/.env --no-memory

# C. 单角色 CLI（离线 smoke，不需要密钥）
python -m mas.chat --root ./mvp-guide-offline-01 --goal '检查离线入口' --no-memory
```

按启动程序实际输出的 `url` 打开页面（默认 `127.0.0.1`，严格校验 Host/Origin/CSRF），不要直接双击 `index.html`。

### 4. 开发评测（single / multi / memory）

`python -m bench.platform_eval` 是独立的 development harness，不是官方闭集：checks **没有 agent 字段**，只验收最终提交的平面 Markdown；fake 结果标记为 `synthetic`；每个 memory eval 使用独立训练记忆副本。训练成本单列。

```bash
python -m bench.platform_eval --manifest /absolute/path/dev-manifest.json \
  --output runs/platform-eval-guide --modes single multi memory --backend fake \
  --max-calls 24 --max-tokens 200000 --seconds 120
```

完整命令、checks 示例、主 Demo 目标和现场顺序见 [`docs/OPERATOR_GUIDE.md`](docs/OPERATOR_GUIDE.md)。

---

## 文档索引

- [`docs/OPERATOR_GUIDE.md`](docs/OPERATOR_GUIDE.md) — 从零安装、启动、模板、主/备 Demo、automation、审批、故障排查（操作手册）
- [`docs/PRODUCT_GUIDE.md`](docs/PRODUCT_GUIDE.md) — 产品指南：最小 Demo 脚本、应用场景、前端可用性审计与简化路线、系统优化点
- [`docs/COURSE_READINESS.md`](docs/COURSE_READINESS.md) — 教师题面逐项对照、证据边界、非官方估分与补齐门槛
- [`docs/architecture.md`](docs/architecture.md) — 路由逻辑、记忆机制、沙箱实现与契约
- [`docs/MVP.md`](docs/MVP.md) — 协作 MVP 详细契约
- [`docs/HANDBOOK.md`](docs/HANDBOOK.md) — 项目手册（proposal / roadmap / 交付物 / 报告骨架）
- [`docs/DEV_PROMPT.md`](docs/DEV_PROMPT.md) — 启动开发阶段的 prompt
- [`docs/plan.md`](docs/plan.md) — 各阶段执行记录与证据（含下方历史日志）
- [`docs/robustness.md`](docs/robustness.md) — 鲁棒性检查说明
- 历史每日进度日志已归档至 [`docs/README_ARCHIVE.md`](docs/README_ARCHIVE.md)

---

## 边界与已知限制

- 单 session 内角色**同步串行**并共享预算；不同 job 可并发。默认预算 24 calls / 200,000 tokens / 300 秒 / 每 frame 12 turns；Web 最多并发 4 个 job。
- 时间预算在同步调用边界检查，不是阻塞调用的硬终止；长任务、人工等待或反复消息会耗尽预算。
- 工作区隔离是目录、权限与上下文隔离，**不是每个角色独立 OS 沙箱**；运行时仍共享宿主进程。
- 服务是本地原型，回环与 CSRF 约束不构成多租户认证；重启只保留配置与部分历史，不恢复会话、工具或审批。
- JSON 记忆与关键词检索是存储经验，**不是模型参数训练**，不能据此声称系统越用越强。
- Web checks 是最多 16 项的字面子串 smoke；未配置或空 checks 时正常结束也可能 `passed=false / verification=unverified`。
- 未取得官方闭集成绩；任何开发评测结果都不是课程官方分数。

---

*本 README 更新于 2026-11-24。历史进度日志见 [`docs/README_ARCHIVE.md`](docs/README_ARCHIVE.md)；状态口径以原始记录为准。*
