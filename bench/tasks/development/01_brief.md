```json
{
  "id": "development_01_brief",
  "goal": "阅读 brief_schedule.txt 和 brief_resources.txt，将两份资料整合为 brief.md。用中文写出活动名称、日期、起止时间、场地、负责人、活动环节和两类物资的数量；按报名者与志愿者的人数计算参与总人数，并保留两类人员各自的人数。只使用输入资料，不补充外部信息。",
  "artifact": "brief.md",
  "split": "development",
  "family": "information_integration",
  "seconds": 60,
  "inputs": {
    "brief_schedule.txt": "活动名称：工具整理工作坊\n日期：2026-11-21\n时间：09:30-11:00\n场地：阅读室B\n负责人：林青\n活动环节：安全提醒、工具分类、标签制作\n",
    "brief_resources.txt": "报名者：12人\n志愿者：3人\n标签纸：18张\n记号笔：6支\n人数统计包含报名者和志愿者，两类人员不重叠。\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "brief.md"},
    {"kind": "file_contains", "path": "brief.md", "text": "工具整理工作坊"},
    {"kind": "file_contains", "path": "brief.md", "text": "2026-11-21"},
    {"kind": "file_contains", "path": "brief.md", "text": "09:30-11:00"},
    {"kind": "file_contains", "path": "brief.md", "text": "阅读室B"},
    {"kind": "file_contains", "path": "brief.md", "text": "负责人：林青"},
    {"kind": "file_contains", "path": "brief.md", "text": "参与人数：15人（报名者12人、志愿者3人）"},
    {"kind": "file_contains", "path": "brief.md", "text": "安全提醒、工具分类、标签制作"},
    {"kind": "file_contains", "path": "brief.md", "text": "标签纸18张、记号笔6支"},
    {"kind": "no_conflict_marker", "path": "brief.md"}
  ]
}
```
