```json
{
  "id": "development_14_extract",
  "goal": "读取 extract_source.txt，对其中的Python文本片段做静态修补并写入 extract.md。保留函数名 filter_valid_names 和参数 names，使函数只返回长度大于等于2且首字母为大写英文字母的字符串，跳过其他字符串，最后返回过滤后的列表；移除所有合并冲突标记和错误分支。输出一个Python代码围栏，并附一句中文说明，明确这只是静态修补、没有执行代码；不得声称测试通过或代码已正确运行。只能读写文本文件，不执行Python或其他命令。",
  "artifact": "extract.md",
  "split": "development",
  "family": "static_code_patch",
  "seconds": 60,
  "inputs": {
    "patch_source.txt": "需求：从字符串列表中筛选长度大于等于2且首字母为大写英文字母的字符串。\n以下是存在冲突和逻辑错误的代码文本，不要执行。\n\ndef filter_valid_names(names):\n    result = []\n    for name in names:\n<<<<<<< current\n        if len(name) >= 2:\n            result.append(name)\n=======\n        if name[0].isupper():\n            result.append(name)\n>>>>>>> incoming\n    return result\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "extract.md"},
    {"kind": "file_contains", "path": "extract.md", "text": "```python\ndef filter_valid_names(names):"},
    {"kind": "file_contains", "path": "extract.md", "text": "    result = []\n    for name in names:"},
    {"kind": "file_contains", "path": "extract.md", "text": "        if len(name) >= 2 and name[0].isupper():\n            result.append(name)"},
    {"kind": "file_contains", "path": "extract.md", "text": "    return result\n```"},
    {"kind": "file_contains", "path": "extract.md", "text": "仅做静态修补，未执行代码"},
    {"kind": "no_conflict_marker", "path": "extract.md"}
  ]
}
```
