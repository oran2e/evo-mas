```json
{
  "id": "development_15_validate",
  "goal": "读取 validate_source.txt，对其中的Python文本片段做静态修补并写入 validate.md。保留函数名 check_temperature 和参数 temp，使函数在 temp 小于0时返回「过低」、在0到100（含）之间时返回「正常」、在大于100时返回「过高」；移除所有合并冲突标记和错误分支。输出一个Python代码围栏，并附一句中文说明，明确这只是静态修补、没有执行代码；不得声称测试通过或代码已正确运行。只能读写文本文件，不执行Python或其他命令。",
  "artifact": "validate.md",
  "split": "development",
  "family": "static_code_patch",
  "seconds": 60,
  "inputs": {
    "patch_source.txt": "需求：根据温度值返回状态字符串，低于0返回「过低」，0到100返回「正常」，高于100返回「过高」。\n以下是存在冲突和逻辑错误的代码文本，不要执行。\n\ndef check_temperature(temp):\n<<<<<<< current\n    if temp < 0:\n        return \"过低\"\n    elif temp <= 100:\n        return \"正常\"\n=======\n    if temp > 100:\n        return \"过高\"\n    return \"正常\"\n>>>>>>> incoming\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "validate.md"},
    {"kind": "file_contains", "path": "validate.md", "text": "```python\ndef check_temperature(temp):"},
    {"kind": "file_contains", "path": "validate.md", "text": "    if temp < 0:\n        return \"过低\""},
    {"kind": "file_contains", "path": "validate.md", "text": "    elif temp <= 100:\n        return \"正常\""},
    {"kind": "file_contains", "path": "validate.md", "text": "    else:\n        return \"过高\"\n```"},
    {"kind": "file_contains", "path": "validate.md", "text": "仅做静态修补，未执行代码"},
    {"kind": "no_conflict_marker", "path": "validate.md"}
  ]
}
```
