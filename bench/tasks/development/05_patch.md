```json
{
  "id": "development_05_patch",
  "goal": "读取 patch_source.txt，对其中的Python文本片段做静态修补并写入 patch.md。保留函数名 sum_positive_even 和参数 numbers，使函数只累加严格大于零的偶数，跳过其他整数，最后返回累加总数；移除所有合并冲突标记和错误分支。输出一个Python代码围栏，并附一句中文说明，明确这只是静态修补、没有执行代码；不得声称测试通过或代码已正确运行。只能读写文本文件，不执行Python或其他命令。",
  "artifact": "patch.md",
  "split": "development",
  "family": "static_code_patch",
  "seconds": 60,
  "inputs": {
    "patch_source.txt": "需求：对输入整数列表中的严格正偶数求和；零、负数和奇数不计入。\n以下是存在冲突和逻辑错误的代码文本，不要执行。\n\ndef sum_positive_even(numbers):\n    total = 0\n    for n in numbers:\n<<<<<<< current\n        if n >= 0 and n % 2 == 1:\n            total -= n\n=======\n        if n > 0:\n            total += n\n>>>>>>> incoming\n    return total\n"
  },
  "done_when": [
    {"kind": "file_exists", "path": "patch.md"},
    {"kind": "file_contains", "path": "patch.md", "text": "```python\ndef sum_positive_even(numbers):"},
    {"kind": "file_contains", "path": "patch.md", "text": "    total = 0\n    for n in numbers:"},
    {"kind": "file_contains", "path": "patch.md", "text": "        if n > 0 and n % 2 == 0:\n            total += n"},
    {"kind": "file_contains", "path": "patch.md", "text": "    return total\n```"},
    {"kind": "file_contains", "path": "patch.md", "text": "仅做静态修补，未执行代码"},
    {"kind": "no_conflict_marker", "path": "patch.md"}
  ]
}
```
