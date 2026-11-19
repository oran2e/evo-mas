```json
{
  "id": "development_02_totals",
  "goal": "阅读 supplies_initial.txt 和 supplies_moves.txt，计算每种物资的结余（期初加入库减领用），并将结果写入 totals.md。使用中文Markdown表格，列为物资、期初、入库、领用、结余；每种物资单独一行。在表格后给出全部物资的结余合计，单位为件。不得使用外部资料或执行脚本。",
  "artifact": "totals.md",
  "split": "development",
  "family": "quantity_arithmetic",
  "seconds": 60,
  "inputs": {
    "supplies_initial.txt": "物资期初数量（单位：件）\n卡片：120\n夹子：80\n贴纸：50\n",
    "supplies_moves.txt": "物资变动（单位：件）\n卡片：入库45，领用38\n夹子：入库30，领用26\n贴纸：入库20，领用17\n本次无其他库存变动。\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "totals.md"},
    {"kind": "file_contains", "path": "totals.md", "text": "| 物资 | 期初 | 入库 | 领用 | 结余 |"},
    {"kind": "file_contains", "path": "totals.md", "text": "| 卡片 | 120 | 45 | 38 | 127 |"},
    {"kind": "file_contains", "path": "totals.md", "text": "| 夹子 | 80 | 30 | 26 | 84 |"},
    {"kind": "file_contains", "path": "totals.md", "text": "| 贴纸 | 50 | 20 | 17 | 53 |"},
    {"kind": "file_contains", "path": "totals.md", "text": "结余合计：264件"},
    {"kind": "no_conflict_marker", "path": "totals.md"}
  ]
}
```
