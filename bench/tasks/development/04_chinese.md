```json
{
  "id": "development_04_chinese",
  "goal": "阅读 exchange_info.txt，用中文写一份阅读交换日通知到 notice.md。标题应为“阅读交换日通知”；正文按“活动安排”“参与提醒”“联系信息”三个中文小标题组织。活动安排写明日期、时间与地点；参与提醒写明每人携带的书本数量、书籍清洁要求及禁止出售的规则；联系信息写明资料中的咨询地点。通知只使用提供的信息，语气简洁友好，不加入英文说明或虚构联系方式。",
  "artifact": "notice.md",
  "split": "development",
  "family": "chinese_constrained_writing",
  "seconds": 60,
  "inputs": {
    "exchange_info.txt": "活动：阅读交换日\n日期：2026年11月22日\n时间：14:00-16:00\n地点：一楼阅览室\n携带要求：每人带2本书，书籍须干净整洁。\n交换规则：仅供交换，不得出售。\n咨询地点：图书角服务台\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "notice.md"},
    {"kind": "file_contains", "path": "notice.md", "text": "# 阅读交换日通知"},
    {"kind": "file_contains", "path": "notice.md", "text": "## 活动安排"},
    {"kind": "file_contains", "path": "notice.md", "text": "2026年11月22日14:00-16:00"},
    {"kind": "file_contains", "path": "notice.md", "text": "一楼阅览室"},
    {"kind": "file_contains", "path": "notice.md", "text": "## 参与提醒"},
    {"kind": "file_contains", "path": "notice.md", "text": "每人带2本书"},
    {"kind": "file_contains", "path": "notice.md", "text": "干净整洁"},
    {"kind": "file_contains", "path": "notice.md", "text": "仅供交换，不得出售"},
    {"kind": "file_contains", "path": "notice.md", "text": "## 联系信息"},
    {"kind": "file_contains", "path": "notice.md", "text": "图书角服务台"},
    {"kind": "no_conflict_marker", "path": "notice.md"}
  ]
}
```
