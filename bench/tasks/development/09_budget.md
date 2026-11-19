```json
{
  "id": "development_09_budget",
  "goal": "阅读 budget_planned.txt 和 budget_actual.txt，计算各部门的预算执行率（实际支出除以预算金额，以百分比表示，保留一位小数），并将结果写入 budget.md。使用中文Markdown表格，列为部门、预算、实际支出、执行率；每个部门单独一行。在表格后给出全部部门的预算合计与实际支出合计。单位为元。不得使用外部资料或执行脚本。",
  "artifact": "budget.md",
  "split": "development",
  "family": "quantity_arithmetic",
  "seconds": 60,
  "inputs": {
    "budget_planned.txt": "部门预算金额（单位：元）\n研发部：50000\n市场部：30000\n行政部：20000\n",
    "budget_actual.txt": "部门实际支出（单位：元）\n研发部：42000\n市场部：28500\n行政部：18000\n本次无其他预算调整。\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "budget.md"},
    {"kind": "file_contains", "path": "budget.md", "text": "| 部门 | 预算 | 实际支出 | 执行率 |"},
    {"kind": "file_contains", "path": "budget.md", "text": "| 研发部 | 50000 | 42000 | 84.0% |"},
    {"kind": "file_contains", "path": "budget.md", "text": "| 市场部 | 30000 | 28500 | 95.0% |"},
    {"kind": "file_contains", "path": "budget.md", "text": "| 行政部 | 20000 | 18000 | 90.0% |"},
    {"kind": "file_contains", "path": "budget.md", "text": "预算合计：100000元"},
    {"kind": "file_contains", "path": "budget.md", "text": "实际支出合计：88500元"},
    {"kind": "no_conflict_marker", "path": "budget.md"}
  ]
}
```
