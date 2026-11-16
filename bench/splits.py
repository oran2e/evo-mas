"""Deterministic, stratified evaluation-split manifests.

Protocol infrastructure only. A manifest records which public task id belongs to
development / selection / heldout so that a later comparison cannot quietly reuse
the final evaluation set for reflection or memory. It does not measure model quality.

A family with fewer tasks than split names cannot be split into three disjoint sets.
That condition is reported explicitly; it is never silently turned into a
"family-disjoint held-out" claim.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

SPLIT_NAMES = ("development", "selection", "heldout")
DEFAULT_RATIOS = (0.6, 0.2, 0.2)
MANIFEST_KIND = "evaluation_split_manifest"
MAX_MANIFEST_BYTES = 1_000_000
MAX_TASKS = 1000
_SCHEMA_VERSION = 1


class SplitError(ValueError):
    """Invalid split configuration or manifest (no execution)."""


def _canonical(manifest: dict[str, Any]) -> str:
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def manifest_digest(manifest: dict[str, Any]) -> str:
    body = {key: value for key, value in manifest.items() if key != "digest"}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _rank(seed: int, task_id: str) -> str:
    return hashlib.sha256(f"{seed}|{task_id}".encode("utf-8")).hexdigest()


def _allocation(total: int, ratios: tuple[float, ...]) -> list[int]:
    raw = [total * ratio for ratio in ratios]
    base = [int(value) for value in raw]
    order = sorted(range(len(ratios)), key=lambda i: (-(raw[i] - base[i]), i))
    for index in range(total - sum(base)):
        base[order[index]] += 1
    return base


def build_manifest(tasks: list[dict[str, str]], *, seed: int = 20261116,
                   ratios: tuple[float, ...] = DEFAULT_RATIOS,
                   names: tuple[str, ...] = SPLIT_NAMES) -> dict[str, Any]:
    """Split a task pool by family with a deterministic seed.

    ``tasks`` items must carry ``id``, ``family`` and ``sha256``. Allocation is
    largest-remainder within each family, ordered by a seed-hash of the id, so the
    same input always yields the same manifest and no task lands in two splits.
    """
    if type(seed) is not int or seed < 0 or seed > 2**31 - 1:
        raise SplitError("invalid_seed")
    if not 1 <= len(tasks) <= MAX_TASKS:
        raise SplitError("invalid_task_pool")
    if len(names) < 2 or len(set(names)) != len(names):
        raise SplitError("invalid_split_names")
    if len(ratios) != len(names) or any(not isinstance(r, (int, float)) or r <= 0
                                        or isinstance(r, bool) for r in ratios):
        raise SplitError("invalid_ratios")
    if abs(sum(ratios) - 1.0) > 1e-9:
        raise SplitError("ratios_must_sum_to_one")

    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    seen_ids: set[str] = set()
    for task in tasks:
        if (not isinstance(task, dict)
                or set(task) != {"id", "family", "sha256"}
                or not isinstance(task["id"], str) or not task["id"]
                or not isinstance(task["family"], str) or not task["family"].strip()
                or not isinstance(task["sha256"], str)
                or len(task["sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in task["sha256"])):
            raise SplitError("invalid_pool_entry")
        if task["id"] in seen_ids:
            raise SplitError("duplicate_pool_id")
        seen_ids.add(task["id"])
        groups[task["family"]].append(task)

    buckets: dict[str, list[dict[str, str]]] = {name: [] for name in names}
    coverage: dict[str, dict[str, int]] = {}
    underpopulated: list[str] = []
    for family in sorted(groups):
        members = sorted(groups[family], key=lambda t: (_rank(seed, t["id"]), t["id"]))
        counts = _allocation(len(members), ratios)
        coverage[family] = dict(zip(names, counts))
        if any(count == 0 for count in counts):
            underpopulated.append(family)
        cursor = 0
        for name, count in zip(names, counts):
            buckets[name].extend(members[cursor:cursor + count])
            cursor += count

    entries = []
    for name in names:
        for task in buckets[name]:
            entries.append({**task, "split": name})

    warnings = []
    if underpopulated:
        warnings.append(
            "Families with fewer tasks than split names cannot be family-disjoint; "
            "underpopulated families: " + ", ".join(sorted(underpopulated))
        )
    manifest: dict[str, Any] = {
        "schema_version": _SCHEMA_VERSION,
        "kind": MANIFEST_KIND,
        "seed": seed,
        "ratios": dict(zip(names, ratios)),
        "names": list(names),
        "tasks": entries,
        "counts": {name: len(buckets[name]) for name in names},
        "family_coverage": coverage,
        "underpopulated_families": sorted(underpopulated),
        "family_disjoint": not underpopulated,
        "warnings": warnings,
    }
    manifest["digest"] = manifest_digest(manifest)
    return manifest


def validate_manifest(manifest: Any) -> dict[str, Any]:
    """Return a structurally valid manifest or raise SplitError."""
    if not isinstance(manifest, dict) or manifest.get("schema_version") != _SCHEMA_VERSION:
        raise SplitError("invalid_manifest_version")
    if manifest.get("kind") != MANIFEST_KIND:
        raise SplitError("invalid_manifest_kind")
    names = manifest.get("names")
    if (not isinstance(names, list) or len(names) < 2
            or any(not isinstance(name, str) or not name for name in names)
            or len(set(names)) != len(names)):
        raise SplitError("invalid_manifest_names")
    if not isinstance(manifest.get("digest"), str):
        raise SplitError("missing_manifest_digest")
    if manifest_digest(manifest) != manifest["digest"]:
        raise SplitError("manifest_digest_mismatch")
    tasks = manifest.get("tasks")
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= MAX_TASKS:
        raise SplitError("invalid_manifest_tasks")
    ids: set[str] = set()
    for task in tasks:
        if (not isinstance(task, dict)
                or set(task) != {"id", "family", "sha256", "split"}
                or not isinstance(task["id"], str) or not task["id"]
                or not isinstance(task["family"], str) or not task["family"].strip()
                or not isinstance(task["sha256"], str) or len(task["sha256"]) != 64
                or task["split"] not in names):
            raise SplitError("invalid_manifest_entry")
        if task["id"] in ids:
            raise SplitError("manifest_duplicate_id")
        ids.add(task["id"])
    counts = manifest.get("counts")
    if not isinstance(counts, dict):
        raise SplitError("invalid_manifest_counts")
    for name in names:
        expected = sum(task["split"] == name for task in tasks)
        if counts.get(name) != expected:
            raise SplitError("manifest_count_mismatch")
    return manifest


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.is_file() or path.stat().st_size > MAX_MANIFEST_BYTES:
        raise SplitError("invalid_manifest_file")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    return validate_manifest(manifest)


def split_ids(manifest: dict[str, Any], name: str) -> set[str]:
    if name not in manifest["names"]:
        raise SplitError("unknown_split")
    return {task["id"] for task in manifest["tasks"] if task["split"] == name}
