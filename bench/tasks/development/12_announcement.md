```json
{
  "id": "development_12_announcement",
  "goal": "阅读 seminar_info.txt，用中文写一份学术讲座通知到 seminar.md。标题应为「学术讲座通知」；正文按「讲座安排」「报名须知」「交通指引」三个中文小标题组织。讲座安排写明日期、时间与地点；报名须知写明报名截止时间、名额限制及是否需要预约；交通指引写明资料中提到的出行方式。通知只使用提供的信息，语气简洁友好，不加入英文说明或虚构联系方式。",
  "artifact": "seminar.md",
  "split": "development",
  "family": "chinese_constrained_writing",
  "seconds": 60,
  "inputs": {
    "seminar_info.txt": "活动：学术讲座——大语言模型的前沿\n日期：2026年12月10日\n时间：15:00-17:00\n地点：二栋报告厅\n报名截止：2026年12月8日\n名额：80人，需提前预约\n交通：可乘地铁3号线至大学城站B口出，步行5分钟到达\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "seminar.md"},
    {"kind": "file_contains", "path": "seminar.md", "text": "# 学术讲座通知"},
    {"kind": "file_contains", "path": "seminar.md", "text": "## 讲座安排"},
    {"kind": "file_contains", "path": "seminar.md", "text": "2026年12月10日15:00-17:00"},
    {"kind": "file_contains", "path": "seminar.md", "text": "二栋报告厅"},
    {"kind": "file_contains", "path": "seminar.md", "text": "## 报名须知"},
    {"kind": "file_contains", "path": "seminar.md", "text": "报名截止：2026年12月8日"},
    {"kind": "file_contains", "path": "seminar.md", "text": "名额80人"},
    {"kind": "file_contains", "path": "seminar.md", "text": "需提前预约"},
    {"kind": "file_contains", "path": "seminar.md", "text": "## 交通指引"},
    {"kind": "file_contains", "path": "seminar.md", "text": "地铁3号线至大学城站B口"},
    {"kind": "no_conflict_marker", "path": "seminar.md"}
  ]
}
```
