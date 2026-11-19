```json
{
  "id": "development_11_merge",
  "goal": "读取 emails_raw.txt，将每行英文名去除首尾空白，忽略空行，按大小写敏感的完整姓名去重，再按英文字母降序排列。结果写入 emails_sorted.txt，姓名每行一个，不添加项目符号；最后一行写「去重人数：」并紧接去重后的实际人数。",
  "artifact": "emails_sorted.txt",
  "split": "development",
  "family": "deduplication_sorting",
  "seconds": 60,
  "inputs": {
    "emails_raw.txt": "Sara\nTom\nMia\n Sara\n\nLeo\nTom\nIvy\nMia\nNina\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "emails_sorted.txt"},
    {"kind": "file_contains", "path": "emails_sorted.txt", "text": "Tom\nSara\nNina\nMia\nLeo\nIvy\n"},
    {"kind": "file_contains", "path": "emails_sorted.txt", "text": "Ivy\n去重人数：6"},
    {"kind": "no_conflict_marker", "path": "emails_sorted.txt"}
  ]
}
```
