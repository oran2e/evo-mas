```json
{
  "id": "development_08_inventory",
  "goal": "阅读 inventory_initial.txt 和 inventory_changes.txt，计算每种物资的结余（期初加入库减出库），并将结果写入 inventory.md。使用中文Markdown表格，列为物资、期初、入库、出库、结余；每种物资单独一行。在表格后给出全部物资的结余合计，单位为件。不得使用外部资料或执行脚本。",
  "artifact": "inventory.md",
  "split": "development",
  "family": "quantity_arithmetic",
  "seconds": 60,
  "inputs": {
    "inventory_initial.txt": "物资期初数量（单位：件）\n笔记本：200\n文件夹：150\n签字笔：300\n",
    "inventory_changes.txt": "物资变动（单位：件）\n笔记本：入库60，出库45\n文件夹：入库25，出库30\n签字笔：入库100，出库80\n本次无其他库存变动。\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "inventory.md"},
    {"kind": "file_contains", "path": "inventory.md", "text": "| 物资 | 期初 | 入库 | 出库 | 结余 |"},
    {"kind": "file_contains", "path": "inventory.md", "text": "| 笔记本 | 200 | 60 | 45 | 215 |"},
    {"kind": "file_contains", "path": "inventory.md", "text": "| 文件夹 | 150 | 25 | 30 | 145 |"},
    {"kind": "file_contains", "path": "inventory.md", "text": "| 签字笔 | 300 | 100 | 80 | 320 |"},
    {"kind": "file_contains", "path": "inventory.md", "text": "结余合计：680件"},
    {"kind": "no_conflict_marker", "path": "inventory.md"}
  ]
}
```
