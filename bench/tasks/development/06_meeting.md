```json
{
  "id": "development_06_meeting",
  "goal": "阅读 meeting_agenda.txt 和 meeting_attendance.txt，将两份资料整合为 meeting.md。用中文写出会议名称、日期、起止时间、地点、主持人、议题和参会人数（含正式成员与列席人数）；保留两类人员各自的人数。只使用输入资料，不补充外部信息。",
  "artifact": "meeting.md",
  "split": "development",
  "family": "information_integration",
  "seconds": 60,
  "inputs": {
    "meeting_agenda.txt": "会议名称：季度技术评审\n日期：2026-12-05\n时间：14:00-16:30\n地点：三楼会议室\n主持人：陈薇\n议题：架构回顾、性能瓶颈分析、下季度规划\n",
    "meeting_attendance.txt": "正式成员：8人\n列席人员：4人\n投票权仅限正式成员，列席人员不参与投票。\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "meeting.md"},
    {"kind": "file_contains", "path": "meeting.md", "text": "季度技术评审"},
    {"kind": "file_contains", "path": "meeting.md", "text": "2026-12-05"},
    {"kind": "file_contains", "path": "meeting.md", "text": "14:00-16:30"},
    {"kind": "file_contains", "path": "meeting.md", "text": "三楼会议室"},
    {"kind": "file_contains", "path": "meeting.md", "text": "主持人：陈薇"},
    {"kind": "file_contains", "path": "meeting.md", "text": "参会人数：12人（正式成员8人、列席4人）"},
    {"kind": "file_contains", "path": "meeting.md", "text": "架构回顾、性能瓶颈分析、下季度规划"},
    {"kind": "no_conflict_marker", "path": "meeting.md"}
  ]
}
```
