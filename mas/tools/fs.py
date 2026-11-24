"""Read and write text only within the working directory; provides neither an OS sandbox nor a TOCTOU security boundary."""
from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from time import perf_counter


_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
        *(f"COM{digit}" for digit in "123456789¹²³"),
        *(f"LPT{digit}" for digit in "123456789¹²³"),
    }
)


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    stdout: str
    stderr: str
    artifacts: tuple[str, ...]
    elapsed_ms: float


FS_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "fs_read",
            "description": "读取工作目录内的 UTF-8 文本文件。",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fs_write",
            "description": "写入工作目录内的 .md 或 .txt 文本文件；父目录必须存在。",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fs_list",
            "description": "列出工作目录内的相对文件和目录条目；使用 . 表示根目录。",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
]


class FileTools:
    def __init__(
        self, root: Path, max_bytes: int = 1_000_000, max_output: int = 8000,
        *, writable_paths: tuple[str, ...] | None = None,
    ) -> None:
        self.root: Path | None = None
        self.max_bytes = 1_000_000
        self.max_output = 8000
        self._init_error = ""
        self._writable_paths = None
        if writable_paths is not None:
            if (not isinstance(writable_paths, tuple)
                    or not all(isinstance(path, str) for path in writable_paths)):
                self._init_error = "INVALID_CONFIG: writable paths must be a tuple of strings"
                return
            self._writable_paths = frozenset(path.replace("\\", "/") for path in writable_paths)
        if (
            type(max_bytes) is not int
            or max_bytes <= 0
            or type(max_output) is not int
            or max_output <= 0
        ):
            self._init_error = "INVALID_CONFIG: limits must be positive integers"
            return
        self.max_bytes = max_bytes
        self.max_output = max_output
        if not isinstance(root, Path):
            self._init_error = "INVALID_ROOT: root must be a Path"
            return
        try:
            absolute = root.absolute()
            error = self._components_error(absolute)
            if error:
                self._init_error = error
                return
            if not absolute.is_dir():
                self._init_error = "INVALID_ROOT: root must be an existing directory"
                return
            self.root = absolute.resolve(strict=True)
        except Exception:
            self._init_error = "INVALID_ROOT: root is unavailable"

    def _result(
        self,
        started: float,
        error: str = "",
        stdout: str = "",
        artifacts: tuple[str, ...] = (),
    ) -> ToolResult:
        return ToolResult(
            ok=not error,
            stdout=stdout[: self.max_output],
            stderr=error[: self.max_output],
            artifacts=artifacts if not error else (),
            elapsed_ms=(perf_counter() - started) * 1000,
        )

    @staticmethod
    def _components_error(path: Path, allow_missing: bool = False) -> str:
        for component in (*reversed(path.parents), path):
            try:
                info = component.lstat()
            except FileNotFoundError:
                if allow_missing and component == path:
                    return ""
                return "NOT_FOUND: path or parent does not exist"
            if stat.S_ISLNK(info.st_mode) or (
                getattr(info, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
            ):
                return "UNSAFE_PATH: links and reparse points are forbidden"
            if component != path and not stat.S_ISDIR(info.st_mode):
                return "NOT_DIRECTORY: parent must be a directory"
        return ""

    def _path(self, path: str, allow_missing: bool = False) -> tuple[Path | None, str]:
        if self._init_error:
            return None, self._init_error
        if not isinstance(path, str):
            return None, "INVALID_ARGUMENTS: path must be a string"
        if not path or "\x00" in path or ":" in path:
            return None, "INVALID_PATH: path must be a safe relative path"
        windows = PureWindowsPath(path)
        if windows.drive or windows.root or path.startswith("/"):
            return None, "INVALID_PATH: absolute and drive paths are forbidden"
        parts = path.replace("\\", "/").split("/")
        if path != "." and any(
            part in {"", ".", ".."}
            or part.endswith((" ", "."))
            or part.split(".", 1)[0].strip().upper() in _WINDOWS_RESERVED_NAMES
            or any(
                character in '<>"|?*' or ord(character) < 32 or ord(character) == 127
                for character in part
            )
            for part in parts
        ):
            return None, "INVALID_PATH: unsafe path component"
        if self.root is None:
            return None, "INVALID_ROOT: root is unavailable"
        candidate = self.root.joinpath(*parts)
        error = self._components_error(candidate, allow_missing=allow_missing)
        if error:
            return None, error
        resolved = candidate.resolve(strict=False)
        if not resolved.is_relative_to(self.root):
            return None, "UNSAFE_PATH: path escapes the workspace"
        return resolved, ""

    def read(self, path: str) -> ToolResult:
        started = perf_counter()
        try:
            target, error = self._path(path)
            if error:
                return self._result(started, error)
            if target is None or not stat.S_ISREG(target.lstat().st_mode):
                return self._result(started, "NOT_FILE: target must be a regular file")
            with target.open("rb") as handle:
                info = os.fstat(handle.fileno())
                if not stat.S_ISREG(info.st_mode):
                    return self._result(started, "NOT_FILE: target must be a regular file")
                if info.st_size > self.max_bytes:
                    return self._result(started, "SIZE_LIMIT: file exceeds the byte limit")
                data = handle.read(self.max_bytes + 1)
            if len(data) > self.max_bytes:
                return self._result(started, "SIZE_LIMIT: file exceeds the byte limit")
            text = data.decode("utf-8")
            return self._result(started, stdout=text)
        except UnicodeError:
            return self._result(started, "INVALID_UTF8: file must contain UTF-8 text")
        except Exception:
            return self._result(started, "IO_ERROR: unable to read the file")

    def write(self, path: str, content: str) -> ToolResult:
        started = perf_counter()
        try:
            if not isinstance(content, str):
                return self._result(started, "INVALID_ARGUMENTS: content must be a string")
            target, error = self._path(path, allow_missing=True)
            if error:
                return self._result(started, error)
            if target is None or target.suffix.lower() not in {".md", ".txt"}:
                return self._result(started, "WRITE_REFUSED: only .md and .txt are writable")
            if (self._writable_paths is not None and self.root is not None
                    and target.relative_to(self.root).as_posix() not in self._writable_paths):
                return self._result(started, "WRITE_REFUSED: path is not a declared artifact")
            if target.exists() and not stat.S_ISREG(target.lstat().st_mode):
                return self._result(started, "NOT_FILE: target must be a regular file")
            if len(content) > self.max_bytes:
                return self._result(started, "SIZE_LIMIT: content exceeds the byte limit")
            data = content.encode("utf-8")
            if len(data) > self.max_bytes:
                return self._result(started, "SIZE_LIMIT: content exceeds the byte limit")
            with target.open("wb") as handle:
                handle.write(data)
            if not stat.S_ISREG(target.lstat().st_mode):
                return self._result(started, "NOT_FILE: artifact must be a regular file")
            if self.root is None:
                return self._result(started, "INVALID_ROOT: root is unavailable")
            artifact = target.relative_to(self.root).as_posix()
            return self._result(started, stdout=artifact, artifacts=(artifact,))
        except UnicodeError:
            return self._result(started, "INVALID_UTF8: content must be valid UTF-8 text")
        except Exception:
            return self._result(started, "IO_ERROR: unable to write the file")

    def list(self, path: str) -> ToolResult:
        started = perf_counter()
        try:
            target, error = self._path(path)
            if error:
                return self._result(started, error)
            if target is None or not target.is_dir():
                return self._result(started, "NOT_DIRECTORY: target must be a directory")
            entries = []
            for child in sorted(target.iterdir(), key=lambda entry: entry.name):
                if self._components_error(child):
                    continue
                info = child.lstat()
                if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
                    continue
                if self.root is None:
                    return self._result(started, "INVALID_ROOT: root is unavailable")
                relative = child.relative_to(self.root).as_posix()
                entries.append(relative + ("/" if stat.S_ISDIR(info.st_mode) else ""))
            return self._result(started, stdout="\n".join(entries))
        except Exception:
            return self._result(started, "IO_ERROR: unable to list the directory")

    def call(self, name: str, arguments: str) -> ToolResult:
        started = perf_counter()
        try:
            handlers = {"fs_read": self.read, "fs_write": self.write, "fs_list": self.list}
            if not isinstance(name, str) or name not in handlers:
                return self._result(started, "UNKNOWN_TOOL: unsupported filesystem tool")
            if not isinstance(arguments, str):
                return self._result(started, "INVALID_ARGUMENTS: arguments must be JSON text")
            pairs = json.loads(arguments, object_pairs_hook=lambda items: items)
            expected = {"path", "content"} if name == "fs_write" else {"path"}
            if (
                not isinstance(pairs, list)
                or not all(isinstance(pair, tuple) and len(pair) == 2 for pair in pairs)
                or len(pairs) != len(expected)
                or {key for key, _ in pairs} != expected
                or not all(isinstance(value, str) for _, value in pairs)
            ):
                return self._result(started, "INVALID_ARGUMENTS: exact string parameters required")
            return handlers[name](**dict(pairs))
        except (json.JSONDecodeError, RecursionError):
            return self._result(started, "INVALID_JSON: arguments must be valid JSON")
        except Exception:
            return self._result(started, "INVALID_ARGUMENTS: invalid tool parameters")
