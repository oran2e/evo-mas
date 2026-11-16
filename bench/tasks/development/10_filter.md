```json
{
  "id": "development_10_filter",
  "goal": "读取 candidates_raw.txt，将每行英文名去除首尾空白，忽略空行，按大小写敏感的完整姓名去重，再按英文字母升序排列，仅保留以字母 A 到 F（含）开头的姓名。结果写入 candidates_filtered.txt，姓名每行一个，不添加项目符号；最后一行写「筛选人数：」并紧接筛选后的实际人数。",
  "artifact": "candidates_filtered.txt",
  "split": "development",
  "family": "deduplication_sorting",
  "seconds": 60,
  "inputs": {
    "candidates_raw.txt": "Alice\nBob\nDavid\nAlice\nFrank\nCathy\n Bob\n\nGrace\nEve\nDavid\nAnna\nHenry\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "candidates_filtered.txt"},
    {"kind": "file_contains", "path": "candidates_filtered.txt", "text": "Alice\nAnna\nBob\nCathy\nDavid\nEve\nFrank\n"},
    {"kind": "file_contains", "path": "candidates_filtered.txt", "text": "Frank\n筛选人数：7"},
    {"kind": "no_conflict_marker", "path": "candidates_filtered.txt"}
  ]
}
```
