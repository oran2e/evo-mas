```json
{
  "id": "development_07_training",
  "goal": "阅读 training_schedule.txt 和 training_materials.txt，将两份资料整合为 training.md。用中文写出培训名称、日期、起止时间、教室、讲师、培训内容和两种教具的数量；按学员与助教的人数计算参与总人数，并保留两类人员各自的人数。只使用输入资料，不补充外部信息。",
  "artifact": "training.md",
  "split": "development",
  "family": "information_integration",
  "seconds": 60,
  "inputs": {
    "training_schedule.txt": "培训名称：数据分析入门\n日期：2026-11-28\n时间：13:00-15:30\n教室：实训室C\n讲师：赵磊\n培训内容：数据清洗、可视化基础、统计概要\n",
    "training_materials.txt": "学员：20人\n助教：2人\n教材包：22份\n练习数据集：22份\n每位参与培训的人员各领一份教材包和一份练习数据集。\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "training.md"},
    {"kind": "file_contains", "path": "training.md", "text": "数据分析入门"},
    {"kind": "file_contains", "path": "training.md", "text": "2026-11-28"},
    {"kind": "file_contains", "path": "training.md", "text": "13:00-15:30"},
    {"kind": "file_contains", "path": "training.md", "text": "实训室C"},
    {"kind": "file_contains", "path": "training.md", "text": "讲师：赵磊"},
    {"kind": "file_contains", "path": "training.md", "text": "参与人数：22人（学员20人、助教2人）"},
    {"kind": "file_contains", "path": "training.md", "text": "教材包22份、练习数据集22份"},
    {"kind": "no_conflict_marker", "path": "training.md"}
  ]
}
```
