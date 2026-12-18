"""Check an explicitly supplied synthetic bundle, not execution provenance.

This experimental format is NOT the production D42 sidecar. No signing, source
snapshot verification, freshness proof, UI integration, or gate approval occurs.
Only fixed logical members are read. Payloads are opaque bytes, not report schemas.
"""
import argparse
import hashlib
import json
import os
import re
import stat
from contextlib import ExitStack

MAX_SIDECAR_BYTES = 16 * 1024
MAX_FILE_BYTES = 16 * 1024 * 1024
MEMBERS = ("report.json", "projection.json", "inputs.json")
ENVELOPE = {"schema_version", "kind", "run_id", "source", "scope", "files"}


class InvalidBundle(ValueError):
    """Details must never be printed to the caller."""


def require(condition):
    if not condition:
        raise InvalidBundle()


def exact_keys(value, keys):
    require(type(value) is dict and set(value) == set(keys))


def matches(value, pattern):
    require(type(value) is str and re.fullmatch(pattern, value) is not None)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_constant(_value):
    raise InvalidBundle()


def fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def open_root(path):
    # Walk every component using directory descriptors: no ancestor symlinks.
    # Do not resolve/normalize away '..' before checking the caller's spelling.
    require(type(path) is str and path.startswith("/"))
    components = path.split("/")[1:]
    require(all(component not in {"", ".", ".."} for component in components))
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK
    descriptor = os.open("/", flags)
    try:
        for component in components:
            child = os.open(component, flags, dir_fd=descriptor)
            parent, descriptor = descriptor, child
            # Retain ownership of the child if closing the parent raises.
            os.close(parent)
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def read_member(directory, name, limit):
    require(name in (*MEMBERS, "sidecar.json"))
    before = os.stat(name, dir_fd=directory, follow_symlinks=False)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 <= before.st_size <= limit)
    descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                         dir_fd=directory)
    try:
        opened = os.fstat(descriptor)
        require(fingerprint(before) == fingerprint(opened))
        chunks = []
        size = 0
        while size <= limit:
            chunk = os.read(descriptor, min(65536, limit + 1 - size))
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
        require(size <= limit and size == opened.st_size)
        require(fingerprint(opened) == fingerprint(os.fstat(descriptor)))
        return b"".join(chunks), descriptor, fingerprint(opened)
    except BaseException:
        os.close(descriptor)
        raise


def validate_manifest(raw, expected_run, expected_commit):
    manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=reject_constant)
    exact_keys(manifest, ENVELOPE)
    require(type(manifest["schema_version"]) is int and manifest["schema_version"] == 1)
    require(manifest["kind"] == "synthetic_local_bundle")
    require(manifest["scope"] == "synthetic_fixture")
    matches(manifest["run_id"], r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
    require(manifest["run_id"] == expected_run)
    exact_keys(manifest["source"], {"repository", "commit"})
    require(manifest["source"]["repository"] == "oran2e/evo-mas")
    require(manifest["source"]["commit"] == expected_commit)
    exact_keys(manifest["files"], MEMBERS)
    for entry in manifest["files"].values():
        exact_keys(entry, {"bytes", "sha256"})
        require(type(entry["bytes"]) is int and 0 <= entry["bytes"] <= MAX_FILE_BYTES)
        matches(entry["sha256"], r"[0-9a-f]{64}")
    return manifest


def verify(root, expected_run, expected_commit):
    matches(expected_run, r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
    matches(expected_commit, r"[0-9a-f]{40}")
    with ExitStack() as stack:
        directory = open_root(root)
        stack.callback(os.close, directory)
        try:
            os.stat("sidecar.json", dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return "unbound"
        # Once observed, a sidecar disappearing is invalid, never a downgrade.
        raw, descriptor, stamp = read_member(directory, "sidecar.json", MAX_SIDECAR_BYTES)
        stack.callback(os.close, descriptor)
        observed = [("sidecar.json", descriptor, stamp)]
        manifest = validate_manifest(raw, expected_run, expected_commit)
        for name in MEMBERS:
            content, descriptor, stamp = read_member(directory, name, MAX_FILE_BYTES)
            stack.callback(os.close, descriptor)
            observed.append((name, descriptor, stamp))
            entry = manifest["files"][name]
            require(len(content) == entry["bytes"])
            require(hashlib.sha256(content).hexdigest() == entry["sha256"])
        # Catch observed in-place writes and path replacement, including sidecar.
        # This is NOT an atomic snapshot or protection from a hostile writer.
        for name, descriptor, stamp in observed:
            require(fingerprint(os.fstat(descriptor)) == stamp)
            require(fingerprint(os.stat(name, dir_fd=directory, follow_symlinks=False)) == stamp)
        reopened = open_root(root)
        stack.callback(os.close, reopened)
        old_root, new_root = os.fstat(directory), os.fstat(reopened)
        require((old_root.st_dev, old_root.st_ino) == (new_root.st_dev, new_root.st_ino))
    return "local_consistent"


class SingleValueAction(argparse.Action):
    """Reject ambiguous repeated expectations before opening any directory."""

    def __call__(self, parser, namespace, values, option_string=None):
        if hasattr(namespace, self.dest):
            raise InvalidBundle()
        setattr(namespace, self.dest, values)


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise InvalidBundle()


def main(argv=None):
    parser = SafeArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", required=True, action=SingleValueAction, default=argparse.SUPPRESS, help="Absolute controlled synthetic directory; no symlinks")
    parser.add_argument("--expected-run-id", required=True, action=SingleValueAction, default=argparse.SUPPRESS, help="External expectation, not a trusted clock")
    parser.add_argument("--expected-commit", required=True, action=SingleValueAction, default=argparse.SUPPRESS, help="Expected lowercase SHA; not source verification")
    try:
        args = parser.parse_args(argv)
        status = verify(args.root, args.expected_run_id, args.expected_commit)
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        status = "invalid"
    print(json.dumps({"status": status, "trusted_origin": False,
                      "source_binding": "unbound", "scope": "synthetic_fixture"}))
    return {"local_consistent": 0, "invalid": 1, "unbound": 2}[status]


if __name__ == "__main__":
    raise SystemExit(main())
