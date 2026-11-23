"""D43: synthetic bundles only; byte consistency is never trusted origin."""
from contextlib import contextmanager
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/verify_local_bundle.py"
SPEC = importlib.util.spec_from_file_location("local_bundle", SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
COMMIT = "a" * 40
RUN = "synthetic-run-001"
NAMES = ("report.json", "projection.json", "inputs.json")


def write_sidecar(root, manifest):
    (root / "sidecar.json").write_text(json.dumps(manifest), encoding="utf-8")


@pytest.fixture
def bundle(tmp_path):
    root = tmp_path / "bundle"
    root.mkdir()
    entries = {}
    for name in NAMES:
        content = json.dumps({"synthetic": name}).encode()
        (root / name).write_bytes(content)
        entries[name] = {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
    manifest = {
        "schema_version": 1,
        "kind": "synthetic_local_bundle",
        "run_id": RUN,
        "source": {"repository": "oran2e/evo-mas", "commit": COMMIT},
        "scope": "synthetic_fixture",
        "files": entries,
    }
    write_sidecar(root, manifest)
    return root, manifest


def invoke(root, *extra):
    return checker.main(["--root", str(root), "--expected-run-id", RUN,
                         "--expected-commit", COMMIT, *extra])


def test_local_consistent_is_not_trusted(bundle, capsys):
    root, _ = bundle
    assert invoke(root) == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {"status": "local_consistent", "trusted_origin": False,
                      "source_binding": "unbound", "scope": "synthetic_fixture"}


def test_missing_sidecar_is_unbound(bundle, capsys):
    root, _ = bundle
    (root / "sidecar.json").unlink()
    assert invoke(root) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "unbound"


@pytest.mark.parametrize("name", NAMES)
def test_byte_tampering_invalid(bundle, name, capsys):
    root, _ = bundle
    content = (root / name).read_bytes()
    (root / name).write_bytes(content[:-1] + b" ")
    assert invoke(root) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "invalid"


def test_joint_rewrite_can_be_consistent_but_never_trusted(bundle, capsys):
    root, manifest = bundle
    content = b'{"forged":true}'
    (root / "report.json").write_bytes(content)
    manifest["files"]["report.json"] = {
        "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
    write_sidecar(root, manifest)
    assert invoke(root) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["trusted_origin"] is False
    assert result["source_binding"] == "unbound"


@pytest.mark.parametrize("change", [
    "run", "commit", "repository", "scope", "kind", "version", "bool_version",
    "extra", "missing", "path", "url", "extra_file", "missing_file", "hash",
    "size", "bool_size", "negative_size", "huge_size", "entry_extra", "source_extra",
])
def test_strict_manifest_and_external_expectations(bundle, change):
    root, manifest = bundle
    if change == "run":
        manifest["run_id"] = "old-run"
    elif change == "commit":
        manifest["source"]["commit"] = "b" * 40
    elif change == "repository":
        manifest["source"]["repository"] = "other/repo"
    elif change in {"scope", "kind"}:
        manifest[change] = "live"
    elif change in {"version", "bool_version"}:
        manifest["schema_version"] = True if change == "bool_version" else 2
    elif change == "extra":
        manifest["trusted_origin"] = True
    elif change == "missing":
        del manifest["run_id"]
    elif change in {"path", "url", "extra_file"}:
        name = {"path": "../outside", "url": "https://example.invalid/x",
                "extra_file": ".env"}[change]
        manifest["files"][name] = manifest["files"]["report.json"]
    elif change == "missing_file":
        del manifest["files"]["inputs.json"]
    elif change == "source_extra":
        manifest["source"]["tree"] = "b" * 40
    else:
        entry = manifest["files"]["report.json"]
        if change == "entry_extra":
            entry["path"] = "/private/secret"
        elif change == "hash":
            entry["sha256"] = "X" * 64
        else:
            entry["bytes"] = {"size": 0, "bool_size": True,
                              "negative_size": -1, "huge_size": 2**60}[change]
    write_sidecar(root, manifest)
    assert invoke(root) == 1


@pytest.mark.parametrize("raw", [b"{", b"[]", b"null", b'{"x":NaN}',
                                    b'{"schema_version":1,"schema_version":1}', b"\xff"])
def test_malformed_sidecar_never_downgrades(bundle, raw, capsys):
    root, _ = bundle
    (root / "sidecar.json").write_bytes(raw)
    assert invoke(root) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "invalid"


@pytest.mark.parametrize("name", (*NAMES, "sidecar.json"))
@pytest.mark.parametrize("kind", ["symlink", "fifo", "directory", "hardlink"])
def test_non_regular_or_aliased_file_rejected(bundle, name, kind):
    root, _ = bundle
    path = root / name
    content = path.read_bytes()
    path.unlink()
    outside = root.parent / "outside"
    outside.write_bytes(content)
    if kind == "symlink":
        path.symlink_to(outside)
    elif kind == "fifo":
        os.mkfifo(path)
    elif kind == "directory":
        path.mkdir()
    else:
        os.link(outside, path)
    assert invoke(root) == 1


def test_parent_symlink_rejected(bundle):
    root, _ = bundle
    link = root.parent / "alias"
    link.symlink_to(root, target_is_directory=True)
    assert invoke(link) == 1


def test_ancestor_symlink_rejected(bundle):
    root, _ = bundle
    link = root.parent / "alias-parent"
    link.symlink_to(root.parent, target_is_directory=True)
    assert invoke(link / "bundle") == 1


def test_parent_traversal_rejected(bundle):
    root, _ = bundle
    assert invoke(str(root) + "/../bundle") == 1


def test_bounded_sidecar(bundle):
    root, _ = bundle
    (root / "sidecar.json").write_bytes(b" " * (checker.MAX_SIDECAR_BYTES + 1))
    assert invoke(root) == 1


def test_bounded_payload(bundle):
    root, _ = bundle
    with (root / "report.json").open("wb") as stream:
        stream.truncate(checker.MAX_FILE_BYTES + 1)
    assert invoke(root) == 1


def test_safe_errors_do_not_echo_arguments_or_contents(bundle, capsys):
    root, _ = bundle
    assert invoke(root, "--unknown-secret", "SENSITIVE_SENTINEL") == 1
    output = capsys.readouterr()
    assert "SENSITIVE_SENTINEL" not in output.out + output.err
    assert str(root) not in output.out + output.err
    assert output.err == ""


def test_unlisted_files_not_read(bundle, monkeypatch):
    root, _ = bundle
    actual = checker.os.open
    opened = []

    def recording(path, *args, **kwargs):
        if not args[0] & os.O_DIRECTORY:
            opened.append((str(path), kwargs.get("dir_fd")))
        return actual(path, *args, **kwargs)

    monkeypatch.setattr(checker.os, "open", recording)
    assert invoke(root) == 0
    assert [name for name, _ in opened] == ["sidecar.json", *NAMES]
    assert len({descriptor for _, descriptor in opened}) == 1
    assert opened[0][1] is not None


def test_replacement_after_read_detected(bundle, monkeypatch):
    root, _ = bundle
    original = checker.read_member

    def replace_after_read(directory, name, limit):
        result = original(directory, name, limit)
        if name == "report.json":
            replacement = root / "replacement"
            replacement.write_bytes((root / name).read_bytes())
            replacement.replace(root / name)
        return result

    monkeypatch.setattr(checker, "read_member", replace_after_read)
    assert invoke(root) == 1


def test_same_inode_mutation_after_read_detected(bundle, monkeypatch):
    root, _ = bundle
    original = checker.read_member

    def mutate_after_read(directory, name, limit):
        result = original(directory, name, limit)
        if name == "projection.json":
            (root / "report.json").write_bytes(b"changed")
        return result

    monkeypatch.setattr(checker, "read_member", mutate_after_read)
    assert invoke(root) == 1


def test_observed_sidecar_disappearance_invalid(bundle, monkeypatch, capsys):
    root, _ = bundle
    original = checker.read_member

    def disappear(directory, name, limit):
        if name == "sidecar.json":
            (root / name).unlink()
        return original(directory, name, limit)

    monkeypatch.setattr(checker, "read_member", disappear)
    assert invoke(root) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "invalid"


def test_root_replacement_invalid(bundle, monkeypatch):
    root, _ = bundle
    original = checker.read_member

    def replace_root(directory, name, limit):
        result = original(directory, name, limit)
        if name == "inputs.json":
            root.rename(root.parent / "old-bundle")
            root.mkdir()
        return result

    monkeypatch.setattr(checker, "read_member", replace_root)
    assert invoke(root) == 1


@pytest.mark.parametrize("name", ("sidecar.json", *NAMES))
@pytest.mark.parametrize("kind", ["regular", "symlink"])
def test_final_path_check_detects_replacement_after_fstat(bundle, monkeypatch, name, kind):
    root, _ = bundle
    original_stat = checker.os.stat
    original_read = checker.read_member
    ready = False
    replaced = False

    def mark_ready(directory, member, limit):
        nonlocal ready
        result = original_read(directory, member, limit)
        if member == "inputs.json":
            ready = True
        return result

    def swap_before_stat(path, *args, **kwargs):
        nonlocal replaced
        if ready and not replaced and path == name and kwargs.get("dir_fd") is not None:
            replaced = True
            replacement = root / "replacement"
            if kind == "regular":
                replacement.write_bytes((root / name).read_bytes())
            else:
                replacement.symlink_to("inputs.json")
            replacement.replace(root / name)
        return original_stat(path, *args, **kwargs)

    monkeypatch.setattr(checker, "read_member", mark_ready)
    monkeypatch.setattr(checker.os, "stat", swap_before_stat)
    assert invoke(root) == 1
    assert replaced


def test_open_root_close_error_cleans_child(bundle, monkeypatch):
    root, _ = bundle
    real_open, real_close = checker.os.open, checker.os.close
    opened, closed = [], []

    def recording_open(*args, **kwargs):
        descriptor = real_open(*args, **kwargs)
        opened.append(descriptor)
        return descriptor

    def fail_once(descriptor):
        real_close(descriptor)
        closed.append(descriptor)
        if len(closed) == 1:
            raise OSError("injected close failure")

    monkeypatch.setattr(checker.os, "open", recording_open)
    monkeypatch.setattr(checker.os, "close", fail_once)
    with pytest.raises(OSError):
        checker.open_root(str(root))
    assert len(opened) == 2
    assert closed == opened


@pytest.mark.parametrize("option", ["--root", "--expected-run-id", "--expected-commit"])
@pytest.mark.parametrize("same_value", [True, False])
@pytest.mark.parametrize("equals_form", [True, False])
def test_duplicate_cli_options_rejected_before_filesystem_access(
        bundle, monkeypatch, capsys, option, same_value, equals_form):
    root, _ = bundle
    correct = {"--root": str(root), "--expected-run-id": RUN, "--expected-commit": COMMIT}
    earlier = correct[option] if same_value else {
        "--root": str(root.parent / "SYNTHETIC_SENTINEL"),
        "--expected-run-id": "SYNTHETIC_SENTINEL",
        "--expected-commit": "b" * 40,
    }[option]
    # A correct final value must not silently override an earlier expectation.
    argv = []
    for flag, value in correct.items():
        first = earlier if flag == option else value
        argv.extend([flag + "=" + first] if equals_form else [flag, first])
    argv.extend([option + "=" + correct[option]] if equals_form else [option, correct[option]])
    accessed = []
    real_open_root = checker.open_root

    def record_access(path):
        accessed.append(path)
        return real_open_root(path)

    monkeypatch.setattr(checker, "open_root", record_access)
    code = checker.main(argv)
    captured = capsys.readouterr()
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *argv],
        capture_output=True, text=True, timeout=10, check=False,
        env={"PATH": str(Path(sys.executable).parent), "LANG": "C.UTF-8"},
    )
    expected = {"status": "invalid", "trusted_origin": False,
                "source_binding": "unbound", "scope": "synthetic_fixture"}
    assert code == result.returncode == 1
    assert json.loads(captured.out) == json.loads(result.stdout) == expected
    assert captured.err == result.stderr == ""
    assert not accessed
    assert "SYNTHETIC_SENTINEL" not in captured.out + result.stdout
    assert str(root) not in captured.out + result.stdout


@contextmanager
def tracked_descriptors(monkeypatch):
    """Track ownership, including descriptor reuse, then clean up failed tests."""
    real_open, real_close, real_fstat = os.open, os.close, os.fstat
    active, opened, closed = set(), [], []

    def record_open(*args, **kwargs):
        descriptor = real_open(*args, **kwargs)
        assert descriptor not in active
        active.add(descriptor)
        opened.append(descriptor)
        return descriptor

    def record_close(descriptor):
        assert descriptor in active, "unexpected or duplicate descriptor close"
        real_close(descriptor)
        active.remove(descriptor)
        closed.append(descriptor)

    monkeypatch.setattr(checker.os, "open", record_open)
    monkeypatch.setattr(checker.os, "close", record_close)
    try:
        yield active, opened, closed, real_fstat
    finally:
        # Do not leave leaked descriptors in pytest if an assertion fails.
        for descriptor in tuple(active):
            real_close(descriptor)
            active.remove(descriptor)


@pytest.mark.parametrize("failure", [
    "none", "missing_sidecar", "root_open", "member_open", "member_read",
    "member_fstat", "manifest", "digest", "final_stat", "root_reopen",
    "read_interrupt", "manifest_interrupt", "cleanup_error",
])
def test_descriptor_ownership_on_selected_exit_paths(bundle, monkeypatch, capsys, failure):
    root, _ = bundle
    sentinel = "SYNTHETIC_FAILURE_NOT_FOR_OUTPUT"
    if failure == "missing_sidecar":
        (root / "sidecar.json").unlink()
    elif failure == "manifest":
        (root / "sidecar.json").write_bytes(b"{")
    elif failure == "digest":
        content = (root / "projection.json").read_bytes()
        (root / "projection.json").write_bytes(content[:-1] + b" ")

    with tracked_descriptors(monkeypatch) as (active, opened, closed, real_fstat):
        tracked_open, tracked_close = checker.os.open, checker.os.close
        real_read, real_stat = checker.os.read, checker.os.stat
        real_manifest = checker.validate_manifest
        fired = False
        roots = 0
        target = None
        stat_calls = 0

        def open_with_failure(path, *args, **kwargs):
            nonlocal fired, roots, target
            if path == "/":
                roots += 1
            if ((failure == "root_open" and path == root.name)
                    or (failure == "member_open" and path == "projection.json")
                    or (failure == "root_reopen" and roots == 2 and path == "/")):
                fired = True
                raise OSError(sentinel)
            descriptor = tracked_open(path, *args, **kwargs)
            if path == "projection.json":
                target = descriptor
            return descriptor

        def read_with_failure(descriptor, size):
            nonlocal fired
            if not fired and descriptor == target and failure in {"member_read", "read_interrupt"}:
                fired = True
                if failure == "read_interrupt":
                    raise KeyboardInterrupt(sentinel)
                raise OSError(sentinel)
            return real_read(descriptor, size)

        def fstat_with_failure(descriptor):
            nonlocal fired
            if not fired and descriptor == target and failure == "member_fstat":
                fired = True
                raise OSError(sentinel)
            return real_fstat(descriptor)

        def stat_with_failure(path, *args, **kwargs):
            nonlocal fired, stat_calls
            if path == "report.json" and kwargs.get("dir_fd") is not None:
                stat_calls += 1
                if failure == "final_stat" and stat_calls == 2:
                    fired = True
                    raise OSError(sentinel)
            return real_stat(path, *args, **kwargs)

        def manifest_with_failure(*args):
            nonlocal fired
            if failure == "manifest_interrupt":
                fired = True
                raise KeyboardInterrupt(sentinel)
            return real_manifest(*args)

        def close_with_failure(descriptor):
            nonlocal fired
            tracked_close(descriptor)
            # Model a close that completed but reported an error. Do not claim
            # coverage of OS-dependent ambiguous close/EINTR semantics.
            if failure == "cleanup_error" and descriptor == target and not fired:
                fired = True
                raise OSError(sentinel)

        monkeypatch.setattr(checker.os, "open", open_with_failure)
        monkeypatch.setattr(checker.os, "read", read_with_failure)
        monkeypatch.setattr(checker.os, "fstat", fstat_with_failure)
        monkeypatch.setattr(checker.os, "stat", stat_with_failure)
        monkeypatch.setattr(checker.os, "close", close_with_failure)
        monkeypatch.setattr(checker, "validate_manifest", manifest_with_failure)
        if failure in {"read_interrupt", "manifest_interrupt"}:
            with pytest.raises(KeyboardInterrupt, match=sentinel):
                invoke(root)
            captured = capsys.readouterr()
            assert captured.out == captured.err == ""
        else:
            expected = {"none": (0, "local_consistent"), "missing_sidecar": (2, "unbound")}
            code, status = expected.get(failure, (1, "invalid"))
            assert invoke(root) == code
            captured = capsys.readouterr()
            assert json.loads(captured.out) == {
                "status": status, "trusted_origin": False,
                "source_binding": "unbound", "scope": "synthetic_fixture"}
            assert captured.err == ""
            assert sentinel not in captured.out and str(root) not in captured.out
        if failure not in {"none", "missing_sidecar", "manifest", "digest"}:
            assert fired, "fault injection must reach the intended path"
        assert opened and not active
        assert len(opened) == len(closed)
        for descriptor in set(opened):
            with pytest.raises(OSError) as error:
                real_fstat(descriptor)
            assert error.value.errno == errno.EBADF


def test_real_cli_process_with_minimal_environment(bundle):
    root, _ = bundle
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root),
         "--expected-run-id", RUN, "--expected-commit", COMMIT],
        capture_output=True, text=True, timeout=10, check=False,
        env={"PATH": str(Path(sys.executable).parent), "LANG": "C.UTF-8"},
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["status"] == "local_consistent"
    assert result.stderr == ""
