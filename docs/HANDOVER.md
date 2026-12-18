# HANDOVER — EVO-MAS 期末项目交接

更新：2026-12-18。写给接手继续推进的人。先读本文，再按「阅读顺序」看文档。

## 1. 当前状态一句话

多 Agent 协作平台可运行、可演示、测试全绿：**2651 passed / 4 skipped**（4 项是需显式开启的真实 Docker 测试）。
有真实运行证据（mid-test 6/6、课内 Task 10 一次完成），也有可现场操作的演示模式（showcase）。
课程要求尚未闭环的部分集中在「真实 Git 发布验收、记忆收益对照实验、团队贡献记录」三处，详见 §6。

## 2. Git 与远端

| 项 | 值 |
|---|---|
| 仓库 | https://github.com/oran2e/evo-mas |
| 已合并到 main 的基点 | `4641ce3`（PR #12，docs/operator-course-delivery） |
| 本次交接分支 | `feat/showcase-demo-handover`（基于上述基点，含 11/25–12/05 全部未提交工作 + 交付物归档） |

11 月 25 日那轮工作此前**没有**推送：showcase 模式、课内任务工具、web 重启恢复、前端 showcase 适配、文档更新。
本次已整理进 `feat/showcase-demo-handover` 一个提交。

## 3. 目录结构

```
evo-mas-next/                    仓库根
├─ mas/                          平台代码
│   ├─ platform.py               会话、调度、权限、交接、验收、记忆接入
│   ├─ web.py                    本地 Web 服务 + HTTP API + CLI
│   ├─ showcase.py               完整 Mock 演示：场景定义 + 脚本模型 + 模拟后端
│   ├─ platform_tools.py         受控文件工具、ApprovedPythonRunner
│   ├─ git_publish.py            固定宿主目标的 Git 发布器
│   ├─ memory/                   角色记忆存储
│   └─ study.py                  课程复习助手（暂放，未完成）
├─ ui/app/                       交互工作台（原生 HTML/CSS/JS，无构建）
├─ tests/                        pytest：2651 项
├─ docs/                         设计文档、操作手册、验收记录
├─ deliverables/                 本轮归档的交付物（见 §4）
└─ bench/                        开发评测（triage / platform_eval）
```

## 4. 交付物在哪（deliverables/）

| 目录 | 内容 |
|---|---|
| `presentation/EVO-MAS_Final_5min.pptx` | 6 页英文汇报稿成稿（首页/设计/泳道图/柱状图/课内结果/反思） |
| `presentation/EVO-MAS_MASTER_RUNBOOK_5min.txt` | 单一执行稿：上台前清单 + 时间轴 + 逐页词 + 两段 demo 操作 + 备答 + 故障分支 |
| `presentation/EVO-MAS_Slides_Script_5min.txt` / `EVO-MAS_Demo_Script_5min.txt` | 主稿拆开的两份（只讲 PPT / 只演示） |
| `presentation/fig_*.png` | 流程图、泳道图、mid-test 柱状图（图表为 Times 衬线） |
| `presentation/build_final_5min.py` | 以前用的 editor_sdk 构建脚本（注意：它写 outputs 路径，不在本仓库布局内） |
| `inclass-task10/task10-replay.html` | 课内任务离线演示页（可直接双击打开） |
| `inclass-task10/*.md` | 课内 Task 10 四个角色的真实产物 |
| `midtest-2026/midtest_evidence.md` | mid-test 三场景真实运行证据表 |
| `midtest-2026/*_result.json` | 每次运行的原始结果 JSON |
| `notes/` | 历史核对记录 |

原始产物另在仓库外：`WorkBuddy/2026-11-19-13-46-17/outputs/`（含 mid-test 完整 audit、live-run 目录）。`deliverables/` 是摘录归档，不替代原始目录。

## 5. 怎么跑

依赖：Python 3.13，隔离 venv 在 `/Users/zicheng/.workbuddy/binaries/python/envs/default`（matplotlib 已装）；真实模型凭据在仓库外
`/Users/zicheng/WorkBuddy/2026-10-27-15-39-08/.env`（含 `HKGAI_API_KEY` / `HKGAI_BASE_URL` / `HKGAI_MODEL`，**不要入库、不要打印**）。

三种模式：

```bash
cd evo-mas-next

# A. showcase：现场演示（模型/搜索/python/git 返回是脚本；调度、文件、审批、预算、验收是真的）
python -m mas.web --root runs/web-demo --port 8874 --showcase --seconds 1800 --approval-timeout 1800

# B. live：真实模型（会消耗额度）
python -m mas.web --root runs/inclass --port 8876 --allow-live \
  --env-file /Users/zicheng/WorkBuddy/2026-10-27-15-39-08/.env --no-memory --seconds 1800

# C. 离线最小示例（不调模型）
python -m mas.web --root runs/web-offline --port 8873 --no-memory
```

`--showcase` 与 live/Docker/Git 配置互斥。启动要放后台常驻（`run_in_background` 或 `nohup`+disown），否则会被父 shell 回收。
本机若走代理，curl 本机端口需 `--noproxy '*'`。

测试：`python -m pytest -q`；Docker 真实验收另需 `EVO_DOCKER_TEST=1` 与三个后端变量。

## 6. 已验证 vs 未完成（接手第一件事是认清这条线）

**有真实证据**
- mid-test 三场景 × 2 任务：6/6 completed、0 运行时错误、111 calls、611,579 tokens、442.6 s（2026-11-24，真实 HKGAI）。
- 课内 Task 10（校园诊所费用）：真实 HKGAI 跑完，20 calls / 102,654 tokens / ~108 s，`verified (smoke)`；fact-checker 抓到 MOCK 3「免费」与 MOCK 1 收费 $60 的矛盾并拒绝采信。产物见 `deliverables/inclass-task10/`。
- showcase 主线（8874）：4 角色、1 次澄清 + 4 次审批、故障→修复→通过、`verified (smoke)`；另含验收失败/权限拦截/预算耗尽/自动化 5 个场景，`tests/test_showcase.py` 9 项覆盖。
- web 重启后可从 `audit.jsonl` 恢复事件与产物预览（`_restore_finished`）；`followup` 仍按设计在重启后不可用。

**未完成（不要宣称已完成）**
1. 真实 Git 发布验收：`git_publish` 只有离线测试与批准路径，agent 侧没有一次「批准 → 真 push → 远端 SHA 独立核对」的记录。
2. 记忆收益：有独立 JSON 记忆与检索，但没有同预算对照/消融实验，不能说"越用越强"。
3. 官方闭集评测：mid-test 是老师发的 Mid-Test 包，final 闭集未见发布，磁盘上没有。
4. 团队贡献记录：git 历史几乎全是 Zhang Zicheng 一人，课程要求每位成员持续提交的截图。
5. 课内/正式报告与架构文档的终稿化：docs 内是一致的状态，但正式 Test & Performance Report 尚未单独成文。

## 7. 已知限制与坑

- showcase 的 `permission` 场景里 coder/reviewer 批准后返回 `UNSAFE_PATH`（模拟脚本的粗糙处），上台不要演该场景。
- `docs/COURSE_READINESS.md` §7.3 记录了 showcase 的证据边界；§1 有指引。第 7.2 是 11/24 历史记录，别当当前状态。
- Web 工作台界面为中文；汇报稿与讲稿为英文。
- `mas/study.py` 课程复习助手只做到半程（任务 #177/#180/#183 仍 in_progress），主线已切回通用平台。
- 前端 DOM 测试在 Node `vm` 沙箱中运行，已补 `TextEncoder/Blob/URL`；改动 `ui/app/app.js` 后跑 `tests/test_web.py` 可早期发现契约漂移。
- `deliverables/presentation/build_final_5min.py` 的 OUT 指向 `EVO-MAS_Final_5min.pptx`，路径假定在 `outputs/EVO-MAS_期末项目汇报版/`；在仓库里跑需要改路径。

## 8. 阅读顺序

1. `README.md` — 项目入口
2. `docs/COURSE_READINESS.md` — 逐条对照课程题面 + 未完成项
3. `docs/OPERATOR_GUIDE.md` — 启动、演示、证据收集（§11 有功能↔源码对照）
4. `docs/architecture.md` — 设计取舍
5. `deliverables/presentation/EVO-MAS_MASTER_RUNBOOK_5min.txt` — 若要做演示，照着这份走

## 9. 接手后建议的前三步

1. 拉 `feat/showcase-demo-handover`，跑一次 `pytest -q` 确认 2651 绿，再开 8874 点一遍主线，熟悉界面与事件流。
2. 决定是否把本分支合入 `main`（当前 main 停在 PR #12）。
3. 补 §6 的第 1 项（真实 Git 发布验收）——它最接近可闭环，且已经在代码里留好固定宿主目标的发布器。
