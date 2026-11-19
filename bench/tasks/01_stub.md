# Phase 1 smoke task

This task deliberately supplies scripted actions. It measures harness plumbing,
not general task-solving ability. No model or network is required.

```json
{
  "id": "01_stub",
  "goal": "Write a nonempty completion artifact with a verified status line.",
  "split": "smoke",
  "artifact": "result.md",
  "seconds": 5,
  "actions": [
    {"tool": "fs_write", "arguments": {"path": "result.md", "content": "# Result\nStatus: complete\n"}}
  ],
  "done_when": [
    {"kind": "file_exists", "path": "result.md"},
    {"kind": "file_contains", "path": "result.md", "text": "Status: complete"},
    {"kind": "no_conflict_marker", "path": "result.md"}
  ]
}
```
