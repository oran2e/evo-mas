# Mid-test 三场景真实运行证据（2026-11-24）

## 运行条件（三场景完全一致）

- 后端：真实 HKGAI live，`t2_hkgai-v3_fp8_1m_e7`；凭据来自历史私有 `.env`，未写入仓库、未打印。
- 题目：Mid-test 三个场景，每场景 4 角色、Task 1 + Task 2。
- 角色映射：`coder`=主产物角色、`reviewer`=独立核查、`researcher`=支持/文档、`coordinator`=组长汇总。
- 边界：**无 web search、无 Python 执行、无 Git 发布**（符合老师 in-class 说明；serp key 只用于联网检索，本次未用）。
- 每个文件要求一次 `fs_write` 写完、≤500 词；`max_turns=40`，预算 240 calls / 1.2M tokens / 1800 s。
- Task 2 用**新 session + Task 1 有界文本摘录**（平台的 followup 正确边界，不复用已结束 session）。
- 原始目录、逐事件 `audit.jsonl` 和消息记录全部保留在 `live-run/`。

## 汇总结果（真实）

| 场景 | 任务 | 状态 | calls | tokens | 秒 | 子任务候选 | error |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| S1 软件团队 | Task 1 会议室预订 | completed | 22 | 99,706 | 68.3 | 4 | 无 |
| S1 软件团队 | Task 2 使用看板 | completed | 15 | 90,670 | 79.2 | 4 | 无 |
| S2 新闻编辑部 | Task 1 AI-on-HKUST 报道 | completed | 17 | 77,093 | 73.5 | 4 | 无 |
| S2 新闻编辑部 | Task 2 AI 检测事实核查 | completed | 19 | 121,663 | 63.2 | 4 | 无 |
| S3 证券基金 | Task 1 模拟投资提案 | completed | 18 | 87,483 | 76.3 | 4 | 无 |
| S3 证券基金 | Task 2 半导体 HTML slides | completed | 20 | 134,964 | 82.0 | 4 | 无 |
| **合计** | **6 个任务** | **6 / 6 completed** | **111** | **611,579** | **442.6** | **全部 4/4** | **无** |

`passed=false / verification=unverified`：未配置 checks，属于“候选完成未独立验收”，**不是崩溃**，也不等于语义正确率。

## 各场景产物（真实文件）

- **S1 Task 1**：`meeting_room_booking.md`（数据模型、重叠冲突 `start < other.end AND end > other.start`、5 步示例）、`review.md`（10 测试 + 9 边界 + 6 缺口）、`release_notes.md`、`final.md`。
- **S1 Task 2**：`dashboard_spec.md`（指标定义、Markdown 表格/图表、小样本计算结果）、`dashboard_review.md`（空区间/零预订/并列边界）、`release_notes_v2.md`、`final_v2.md`。
- **S2 Task 1**：`report_draft.md`（选题与报道，因无联网明确标注为占位/假设）、`factcheck.md`、`edited_report.md`（含渠道版本）、`final.md`（编辑决策）。
- **S2 Task 2**：`detector_evidence.md`、`detector_factcheck.md`、`detector_article.md`、`final_v2.md`。**亮点**：fact-checker 在无真实来源时明确拒绝确认“AI 检测器能可靠判定学生作业是否由 AI 完成”，标注全部子论断为 UNVERIFIED / NEEDS-SOURCE，判定 **NOT PUBLISHABLE as-is**，并指出任何事后插入的署名研究或百分比都应视为可能捏造。这是独立审阅机制真实起作用的强证据。
- **S3 Task 1**：`investment_proposal.md`（配置与理由，明确 SIMULATED、非投资建议）、`risk_review.md`、`client_intro.md`、`final.md`。
- **S3 Task 2**：`semiconductor_slides.md`（编号幻灯片、Markdown 表格、ASCII 条形图、假设前置）、`semiconductor_risk.md`（含台湾/TSMC 集中尾部风险）、`semiconductor_summary.md`、`final_v2.md`。

## 关键观察（用于 presentation 的 Reflection）

1. **有效**：显式文件交接 + 独立审阅在三场景六个任务上都稳定产出 4/4 份可追溯文件；审阅者多次发现主产物角色遗漏的问题（S1 的 6 项上线缺口、S2 拒绝无来源结论、S3 的尾部风险）。
2. **有效**：统一配置下六任务全部无 error、无 TURN_LIMIT；6 次运行合计 111 calls / 61 万 tokens / 443 秒，可作为成本与耗时的量级参考。
3. **失败与修复**：早期一次运行因 coder 分段 16 次 `fs_write` 触发 `TURN_LIMIT`（17 calls / 91,541 tokens / 229 s，仅半截文件；目录 `live-run/scenario1-1795531520`，失败记录保留）。加入“每个文件一次写完”约束后同类失败消失。
4. **修复的边界**：Task 2 最初用同一 session 的 `human_message + _drive()` 复用已结束 frame，未产出新文件。改为**新建 session + 有界文本摘录**后，三个场景的 Task 2 全部 4/4 完成。观察：跨任务连续性受 session 边界限制，followup 的正确实现是文本摘录而非工作区复制。
5. **诚实限制**：单次 development 运行，未配 checks，未做官方闭集、重复实验或记忆消融；无联网导致涉及事实/市场的内容只能声明假设，S2 的核查结论因此是“无法证实”而非负面发现。`completed` 不等于语义正确或官方成绩。

## 文件索引

- 运行脚本：`run_midtest.py`（S1）、`run_midtest_all.py`（S2/S3，已加 `__main__` 保护）。
- 结果 JSON：`live-run/scenario1_result.json`、`scenario1_task2_result.json`、`scenario2_newsroom_result.json`、`scenario3_securities_result.json`。
- 运行目录：`live-run/scenario1-1795531770`、`scenario1-t2-correct-1795532573`、`scenario2_newsroom-t1/t2-*`、`scenario3_securities-t1/t2-*`；失败目录 `scenario1-1795531520` 保留。
