```json
{
  "id": "development_13_notice",
  "goal": "阅读 volunteer_info.txt，用中文写一份志愿者招募通知到 volunteer.md。标题应为「志愿者招募通知」；正文按「活动介绍」「招募要求」「报名方式」三个中文小标题组织。活动介绍写明活动名称、日期与地点；招募要求写明年龄限制、技能要求和人数上限；报名方式写明资料中的报名地点和截止时间。通知只使用提供的信息，语气简洁友好，不加入英文说明或虚构联系方式。",
  "artifact": "volunteer.md",
  "split": "development",
  "family": "chinese_constrained_writing",
  "seconds": 60,
  "inputs": {
    "volunteer_info.txt": "活动：社区环保行动\n日期：2026年11月30日\n地点：社区文化广场\n年龄要求：18岁以上\n技能要求：能使用基本办公软件\n招募人数：上限15人\n报名地点：社区服务中心一楼窗口\n报名截止：2026年11月27日\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "volunteer.md"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "# 志愿者招募通知"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "## 活动介绍"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "社区环保行动"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "2026年11月30日"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "社区文化广场"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "## 招募要求"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "18岁以上"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "能使用基本办公软件"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "上限15人"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "## 报名方式"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "社区服务中心一楼窗口"},
    {"kind": "file_contains", "path": "volunteer.md", "text": "2026年11月27日"},
    {"kind": "no_conflict_marker", "path": "volunteer.md"}
  ]
}
```
