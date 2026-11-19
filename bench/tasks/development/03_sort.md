```json
{
  "id": "development_03_sort",
  "goal": "读取 names_raw.txt，将每行英文名去除首尾空白，忽略空行，按大小写敏感的完整姓名去重，再按英文字母升序排列。结果写入 names_sorted.txt，姓名每行一个，不添加项目符号；最后一行写“总人数：”并紧接去重后的实际人数。",
  "artifact": "names_sorted.txt",
  "split": "development",
  "family": "deduplication_sorting",
  "seconds": 60,
  "inputs": {
    "names_raw.txt": "Zoe\nAda\nMina\nAda\nLiam\n Zoe \n\nMina\nBo\nLiam\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "names_sorted.txt"},
    {"kind": "file_contains", "path": "names_sorted.txt", "text": "Ada\nBo\nLiam\nMina\nZoe\n"},
    {"kind": "file_contains", "path": "names_sorted.txt", "text": "Zoe\n总人数：5"},
    {"kind": "no_conflict_marker", "path": "names_sorted.txt"}
  ]
}
```
