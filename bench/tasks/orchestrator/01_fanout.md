# 离线编排回归任务

仅用于工程链路验证；脚本回复不代表模型能力。顶层只发布 report.md，中间笔记保留在独立 staging 工作区。

```json
{
  "id": "orchestrator_01_fanout",
  "split": "development",
  "family": "orchestrator_integration",
  "seconds": 10,
  "goal": "分别整理输入条目笔记和统计输入的非空行数；最终只提交 report.md，以 items: 数量 的格式记录行数。",
  "artifact": "report.md",
  "inputs": {"source.txt": "alpha\nbeta\n"},
  "done_when": [
    {"kind": "file_contains", "path": "report.md", "text": "items: 2"},
    {"kind": "no_conflict_marker", "path": "report.md"}
  ]
}
```
