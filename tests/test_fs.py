import json
import os
import stat
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from mas.tools.fs import FS_TOOL_SCHEMAS, FileTools, ToolResult


def assert_error(result, code=None):
    assert isinstance(result, ToolResult)
    assert result.ok is False
    assert result.stdout == ""
    assert result.stderr
    assert "\n" not in result.stderr
    assert result.artifacts == ()
    assert result.elapsed_ms >= 0
    if code is not None:
        assert result.stderr.startswith(code)


def test_utf8_write_read_and_relative_listing(tmp_path):
    (tmp_path / "notes").mkdir()
    tools = FileTools(tmp_path)
    written = tools.write("notes/成果.md", "中文结果\n第二行")
    assert written.ok
    assert written.artifacts == ("notes/成果.md",)
    assert written.stdout == "notes/成果.md"
    assert written.elapsed_ms >= 0
    assert (tmp_path / "notes" / "成果.md").read_bytes() == "中文结果\n第二行".encode("utf-8")
    read = tools.read("notes/成果.md")
    assert read.ok and read.stdout == "中文结果\n第二行"
    assert read.stderr == "" and read.artifacts == ()
    assert tools.list(".").stdout == "notes/"
    assert tools.list("notes").stdout == "notes/成果.md"
    assert str(tmp_path) not in tools.list("notes").stdout


def test_result_is_frozen():
    result = ToolResult(True, "", "", (), 0.0)
    with pytest.raises(FrozenInstanceError):
        result.ok = False


def test_overwrite_and_cross_platform_relative_separator(tmp_path):
    (tmp_path / "notes").mkdir()
    tools = FileTools(tmp_path)
    assert tools.write("notes\\a.TXT", "old").ok
    assert tools.write("notes/a.TXT", "new").ok
    assert tools.read("notes\\a.TXT").stdout == "new"


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "notes/../../outside.txt",
        "..\\outside.txt",
        "notes\\..\\outside.txt",
        "/outside.txt",
        "\\outside.txt",
        "C:/outside.txt",
        "C:\\outside.txt",
        "C:outside.txt",
        "//server/share/outside.txt",
        "\\\\server\\share\\outside.txt",
        "file.txt:hidden",
        "notes/file.txt:stream",
        "bad\x00.txt",
        "",
        "notes//a.txt",
        "notes/./a.txt",
        "notes/../a.txt",
        ".. /outside.txt",
        "CON.txt",
        "NUL.txt",
        "file.txt.",
        "file.txt ",
    ],
)
def test_unsafe_paths_are_errors_for_all_operations(tmp_path, path):
    tools = FileTools(tmp_path)
    assert_error(tools.read(path), "INVALID_PATH")
    assert_error(tools.write(path, "blocked"), "INVALID_PATH")
    assert_error(tools.list(path), "INVALID_PATH")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "name",
    [
        "CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
        *(f"COM{digit}" for digit in "123456789¹²³"),
        *(f"LPT{digit}" for digit in "123456789¹²³"),
    ],
)
@pytest.mark.parametrize("suffix", ["", ".txt", " .txt", ".more.txt"])
def test_windows_device_names_are_rejected_cross_platform(tmp_path, name, suffix):
    tools = FileTools(tmp_path)
    for path in [name + suffix, "notes/" + name.lower() + suffix]:
        assert_error(tools.read(path), "INVALID_PATH")
        assert_error(tools.write(path, "blocked"), "INVALID_PATH")
        assert_error(tools.list(path), "INVALID_PATH")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("character", list('<>"|?*') + [chr(code) for code in range(32)] + [chr(127)])
def test_windows_invalid_characters_are_rejected_cross_platform(tmp_path, character):
    tools = FileTools(tmp_path)
    path = "prefix" + character + "suffix.txt"
    assert_error(tools.read(path), "INVALID_PATH")
    assert_error(tools.write(path, "blocked"), "INVALID_PATH")
    assert_error(tools.list(path), "INVALID_PATH")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", ["COM0.txt", "COM10.txt", "LPT0.txt", "LPT10.txt", "CONSOLE.txt"])
def test_device_like_normal_names_remain_allowed(tmp_path, name):
    tools = FileTools(tmp_path)
    assert tools.write(name, "text").ok
    assert tools.read(name).stdout == "text"


@pytest.mark.parametrize("path", [None, 17, False, [], {}])
def test_direct_path_type_validation(tmp_path, path):
    tools = FileTools(tmp_path)
    assert_error(tools.read(path), "INVALID_ARGUMENTS")
    assert_error(tools.write(path, "text"), "INVALID_ARGUMENTS")
    assert_error(tools.list(path), "INVALID_ARGUMENTS")


@pytest.mark.parametrize("content", [None, 17, False, [], {}])
def test_direct_content_type_validation(tmp_path, content):
    assert_error(FileTools(tmp_path).write("a.txt", content), "INVALID_ARGUMENTS")
    assert not (tmp_path / "a.txt").exists()


@pytest.mark.parametrize("path", ["script.py", "config.json", "page.html", "no_suffix"])
def test_write_only_allows_text_suffixes(tmp_path, path):
    tools = FileTools(tmp_path)
    assert_error(tools.write(path, "text"), "WRITE_REFUSED")
    assert not (tmp_path / path).exists()


def test_read_existing_non_text_suffix_is_allowed(tmp_path):
    (tmp_path / "source.py").write_text("print('中文')", encoding="utf-8")
    result = FileTools(tmp_path).read("source.py")
    assert result.ok and result.stdout == "print('中文')"


def test_missing_wrong_kind_and_missing_parent(tmp_path):
    tools = FileTools(tmp_path)
    assert_error(tools.read("missing.txt"), "NOT_FOUND")
    assert_error(tools.list("missing"), "NOT_FOUND")
    assert_error(tools.write("missing/a.txt", "text"), "NOT_FOUND")
    assert not (tmp_path / "missing").exists()
    (tmp_path / "directory.txt").mkdir()
    (tmp_path / "a.txt").write_text("text", encoding="utf-8")
    assert_error(tools.read("directory.txt"), "NOT_FILE")
    assert_error(tools.write("directory.txt", "text"), "NOT_FILE")
    assert_error(tools.list("a.txt"), "NOT_DIRECTORY")
    assert_error(tools.write("a.txt/nested.txt", "text"), "NOT_DIRECTORY")


def test_byte_limits_and_no_truncation_on_rejected_write(tmp_path):
    tools = FileTools(tmp_path, max_bytes=6)
    assert tools.write("a.txt", "中文").ok
    assert tools.read("a.txt").stdout == "中文"
    assert_error(tools.write("a.txt", "中文额"), "SIZE_LIMIT")
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "中文"
    assert_error(tools.write("b.txt", "1234567"), "SIZE_LIMIT")
    assert not (tmp_path / "b.txt").exists()
    (tmp_path / "large.txt").write_bytes(b"1234567")
    assert_error(tools.read("large.txt"), "SIZE_LIMIT")


def test_utf8_errors_are_data(tmp_path):
    tools = FileTools(tmp_path)
    (tmp_path / "binary.txt").write_bytes(b"\xff\xfe")
    assert_error(tools.read("binary.txt"), "INVALID_UTF8")
    assert_error(tools.write("bad.txt", "\ud800"), "INVALID_UTF8")
    assert not (tmp_path / "bad.txt").exists()


def test_verifier_output_preserves_full_bounded_utf8_file(tmp_path):
    text = "中" * 3000 + "x" * 10000 + "<<<<<<< conflict\n"
    (tmp_path / "artifact.txt").write_bytes(text.encode("utf-8"))
    assert "<<<<<<<" not in FileTools(tmp_path).read("artifact.txt").stdout
    full = FileTools(tmp_path, max_output=1_000_000).read("artifact.txt")
    assert full.ok and full.stdout == text
    assert "<<<<<<<" in full.stdout
    maximum = "x" * 1_000_000
    (tmp_path / "maximum.txt").write_bytes(maximum.encode("utf-8"))
    assert FileTools(tmp_path, max_output=1_000_000).read("maximum.txt").stdout == maximum


def test_all_output_is_capped(tmp_path):
    tools = FileTools(tmp_path, max_output=4)
    written = tools.write("abcdefgh.txt", "中文结果输出")
    assert written.ok and written.stdout == "abcd"
    assert written.artifacts == ("abcdefgh.txt",)
    assert tools.read("abcdefgh.txt").stdout == "中文结果"
    assert len(tools.list(".").stdout) <= 4
    assert len(tools.read("missing.txt").stderr) <= 4
    assert len(tools.call("unknown", "{}").stderr) <= 4


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_bytes": 0},
        {"max_bytes": -1},
        {"max_bytes": True},
        {"max_bytes": "8"},
        {"max_bytes": 1.5},
        {"max_output": 0},
        {"max_output": None},
        {"max_output": False},
    ],
)
def test_invalid_limits_are_retained_as_errors(tmp_path, kwargs):
    tools = FileTools(tmp_path, **kwargs)
    assert_error(tools.read("a.txt"), "INVALID_CONFIG")
    assert_error(tools.write("a.txt", "text"), "INVALID_CONFIG")
    assert_error(tools.list("."), "INVALID_CONFIG")


def test_invalid_roots_do_not_escape_as_exceptions(tmp_path):
    (tmp_path / "a.txt").write_text("text", encoding="utf-8")
    for root in [None, str(tmp_path), tmp_path / "missing", tmp_path / "a.txt", Path("bad\x00")]:
        tools = FileTools(root)
        assert_error(tools.read("a.txt"))
        assert_error(tools.write("a.txt", "text"))
        assert_error(tools.list("."))
    assert not (tmp_path / "missing").exists()


def test_native_schemas_are_small_flat_and_strict():
    assert {schema["function"]["name"] for schema in FS_TOOL_SCHEMAS} == {
        "fs_read", "fs_write", "fs_list"
    }
    for schema in FS_TOOL_SCHEMAS:
        assert schema["type"] == "function"
        function = schema["function"]
        assert function["strict"] is True
        params = function["parameters"]
        assert params["type"] == "object"
        assert params["additionalProperties"] is False
        assert len(params["properties"]) <= 3
        assert set(params["required"]) == set(params["properties"])
        assert all(value == {"type": "string"} for value in params["properties"].values())


def test_call_dispatch_round_trip(tmp_path):
    tools = FileTools(tmp_path)
    written = tools.call("fs_write", json.dumps({"path": "a.txt", "content": "中文"}))
    assert written.ok and written.artifacts == ("a.txt",)
    assert tools.call("fs_read", '{"path":"a.txt"}').stdout == "中文"
    assert tools.call("fs_list", '{"path":"."}').stdout == "a.txt"


@pytest.mark.parametrize("arguments", ["{", "not json", '{"path":"a.txt",}', "[", '"unterminated'])
def test_malformed_call_json_is_an_error(tmp_path, arguments):
    assert_error(FileTools(tmp_path).call("fs_read", arguments), "INVALID_JSON")


@pytest.mark.parametrize(
    "name, arguments",
    [
        ("fs_read", "{}"),
        ("fs_read", '{"path":"a.txt","extra":"x"}'),
        ("fs_read", '{"path":1}'),
        ("fs_read", '{"path":true}'),
        ("fs_read", '{"path":null}'),
        ("fs_read", '{"path":[]}'),
        ("fs_read", '{"path":{}}'),
        ("fs_read", '{"path":"a.txt","path":"b.txt"}'),
        ("fs_read", '[{"path":"a.txt"}]'),
        ("fs_read", '[["path","a.txt"]]'),
        ("fs_read", "[]"),
        ("fs_read", "null"),
        ("fs_read", "42"),
        ("fs_read", '"a.txt"'),
        ("fs_read", None),
        ("fs_read", {}),
        ("fs_write", '{"path":"a.txt"}'),
        ("fs_write", '{"path":"a.txt","content":7}'),
        ("fs_write", '{"path":"a.txt","content":"x","extra":"y"}'),
        ("fs_write", '{"path":"a.txt","content":"x","content":"y"}'),
    ],
)
def test_call_strict_keys_and_types(tmp_path, name, arguments):
    assert_error(FileTools(tmp_path).call(name, arguments), "INVALID_ARGUMENTS")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", ["fs_delete", "shell_exec", "", None, [], {}])
def test_unknown_tools_are_errors(tmp_path, name):
    assert_error(FileTools(tmp_path).call(name, "{}"), "UNKNOWN_TOOL")


def make_symlink(link, target, is_directory=False):
    try:
        link.symlink_to(target, target_is_directory=is_directory)
    except (OSError, NotImplementedError) as error:
        pytest.skip(f"当前环境无法创建符号链接：{type(error).__name__}")


def test_file_links_and_broken_links_are_forbidden(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    external = tmp_path / "external.txt"
    external.write_text("private", encoding="utf-8")
    make_symlink(workspace / "linked.txt", external)
    make_symlink(workspace / "broken.txt", tmp_path / "missing.txt")
    tools = FileTools(workspace)
    for path in ["linked.txt", "broken.txt"]:
        assert_error(tools.read(path), "UNSAFE_PATH")
        assert_error(tools.write(path, "blocked"), "UNSAFE_PATH")
        assert_error(tools.list(path), "UNSAFE_PATH")
    assert external.read_text(encoding="utf-8") == "private"
    assert tools.list(".").stdout == ""


def test_directory_link_components_and_link_roots_are_forbidden(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    external = tmp_path / "external"
    external.mkdir()
    (external / "private.txt").write_text("private", encoding="utf-8")
    make_symlink(workspace / "linked", external, is_directory=True)
    tools = FileTools(workspace)
    assert_error(tools.read("linked/private.txt"), "UNSAFE_PATH")
    assert_error(tools.write("linked/new.txt", "blocked"), "UNSAFE_PATH")
    assert_error(tools.list("linked"), "UNSAFE_PATH")
    assert not (external / "new.txt").exists()
    linked_root = FileTools(workspace / "linked")
    assert_error(linked_root.list("."), "UNSAFE_PATH")
    assert_error(FileTools(workspace / "linked" / "child").list("."), "UNSAFE_PATH")


def test_links_inside_workspace_are_also_forbidden(tmp_path):
    (tmp_path / "real.txt").write_text("text", encoding="utf-8")
    make_symlink(tmp_path / "alias.txt", tmp_path / "real.txt")
    assert_error(FileTools(tmp_path).read("alias.txt"), "UNSAFE_PATH")


def test_reparse_points_are_rejected_without_windows_permissions(tmp_path, monkeypatch):
    target = tmp_path / "a.txt"
    target.write_text("text", encoding="utf-8")
    real_lstat = Path.lstat

    class ReparseStat:
        st_mode = stat.S_IFREG | 0o600
        st_file_attributes = 0x400

    def simulated_lstat(path, *args, **kwargs):
        if path == target:
            return ReparseStat()
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", simulated_lstat)
    tools = FileTools(tmp_path)
    assert_error(tools.read("a.txt"), "UNSAFE_PATH")
    assert_error(tools.write("a.txt", "blocked"), "UNSAFE_PATH")
    assert tools.list(".").stdout == ""


def test_io_failures_do_not_disclose_external_paths(tmp_path, monkeypatch):
    target = tmp_path / "a.txt"
    target.write_text("text", encoding="utf-8")

    def denied_open(*args, **kwargs):
        raise PermissionError(f"private data at {tmp_path.parent}")

    monkeypatch.setattr(Path, "open", denied_open)
    tools = FileTools(tmp_path)
    for result in [tools.read("a.txt"), tools.write("a.txt", "text")]:
        assert_error(result, "IO_ERROR")
        assert str(tmp_path.parent) not in result.stderr
        assert "private data" not in result.stderr


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="当前平台不支持 FIFO")
def test_special_files_are_not_read_or_written(tmp_path):
    os.mkfifo(tmp_path / "pipe.txt")
    tools = FileTools(tmp_path)
    assert_error(tools.read("pipe.txt"), "NOT_FILE")
    assert_error(tools.write("pipe.txt", "text"), "NOT_FILE")
    assert tools.list(".").stdout == ""
