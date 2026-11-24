# HKGAI bounded collaboration smoke

One public task for control-flow inspection, not a multi-agent effectiveness benchmark.

```json
{
  "id": "collaboration_demo_01",
  "split": "development",
  "family": "orchestrator_demo",
  "seconds": 180,
  "goal": "分别完成两个互不依赖的子任务：第一项把 source.txt 的条目整理为 notes.md；第二项统计 source.txt 非空行数并写入 report.md，格式为 items: 数量。两个子任务都只读取 source.txt，不读取彼此产物。最终对外只提交 report.md。",
  "artifact": "report.md",
  "inputs": {"source.txt": "alpha\nbeta\n"},
  "done_when": [
    {"kind": "file_contains", "path": "report.md", "text": "items: 2"},
    {"kind": "no_conflict_marker", "path": "report.md"}
  ]
}
```
