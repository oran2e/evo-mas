"""Deterministic within-family stratified splits; splitting public development tasks is not an independent generalization evaluation.

Record coverage completeness, task-ID disjointness, and family disjointness separately.
Without template metadata, do not claim template disjointness; empty splits are not evidence of a valid holdout.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

SPLIT_NAMES = ("development", "selection", "heldout")
DEFAULT_RATIOS = (0.6, 0.2, 0.2)
MANIFEST_KIND = "evaluation_split_manifest"
MAX_MANIFEST_BYTES = 1_000_000
MAX_TASKS = 1000
_SCHEMA_VERSION = 2
_STRATEGY = "within_family_stratified"
_METADATA_KEYS = {
    "counts", "family_coverage", "underpopulated_families", "task_disjoint",
    "family_disjoint", "template_disjoint", "all_splits_nonempty", "empty_splits",
    "family_overlap", "warnings",
}
_MANIFEST_KEYS = {
    "schema_version", "kind", "strategy", "seed", "ratios", "names", "tasks",
    "digest",
} | _METADATA_KEYS


class SplitError(ValueError):
    """Invalid split configuration or manifest (no execution)."""


def _canonical(manifest: Any) -> str:
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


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


def _validate_names(names: Any) -> None:
    if (not isinstance(names, (tuple, list)) or len(names) < 2
            or any(not isinstance(name, str) or not name.strip() for name in names)
            or len(set(names)) != len(names)):
        raise SplitError("invalid_split_names")


def _validate_config(seed: Any, names: Any, ratios: Any) -> None:
    if type(seed) is not int or not 0 <= seed <= 2**31 - 1:
        raise SplitError("invalid_seed")
    _validate_names(names)
    if (not isinstance(ratios, (tuple, list)) or len(ratios) != len(names)
            or any(type(r) not in (int, float) or not 0 < r <= 1
                   or not math.isfinite(r) for r in ratios)):
        raise SplitError("invalid_ratios")
    if abs(sum(ratios) - 1.0) > 1e-9:
        raise SplitError("ratios_must_sum_to_one")


def _is_sha256(value: Any) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(char in "0123456789abcdef" for char in value))


def _valid_task(task: Any, *, assigned: bool = False) -> bool:
    keys = {"id", "family", "sha256"} | ({"split"} if assigned else set())
    return (isinstance(task, dict) and set(task) == keys
            and isinstance(task["id"], str) and bool(task["id"].strip())
            and isinstance(task["family"], str) and bool(task["family"].strip())
            and _is_sha256(task["sha256"]))


def _derived_metadata(tasks: list[dict[str, str]], names: list[str] | tuple[str, ...]) -> dict[str, Any]:
    counts = {name: 0 for name in names}
    coverage = {family: dict.fromkeys(names, 0)
                for family in sorted({task["family"] for task in tasks})}
    for task in tasks:
        counts[task["split"]] += 1
        coverage[task["family"]][task["split"]] += 1
    family_sets = {name: {family for family, row in coverage.items() if row[name]}
                   for name in names}
    # Record actual pairwise family intersections so an empty three-way intersection cannot hide pairwise overlap.
    overlap = {left: {right: sorted(family_sets[left] & family_sets[right])
                      for right in names[index + 1:]}
               for index, left in enumerate(names[:-1])}
    underpopulated = [family for family, row in coverage.items() if not all(row.values())]
    empty_splits = [name for name in names if counts[name] == 0]
    family_disjoint = not any(shared for row in overlap.values() for shared in row.values())
    warnings = [
        "Public development tasks are not an independent holdout; coverage does not establish generalization.",
        "Template metadata is unavailable; template disjointness is unknown.",
    ]
    if not family_disjoint:
        warnings.append("Families overlap across splits; this is not a family-disjoint evaluation.")
    if underpopulated:
        warnings.append("Incomplete split coverage for families: " + ", ".join(underpopulated))
    if empty_splits:
        warnings.append("Empty splits: " + ", ".join(empty_splits))
    return {
        "counts": counts,
        "family_coverage": coverage,
        "underpopulated_families": underpopulated,
        "task_disjoint": len({task["id"] for task in tasks}) == len(tasks),
        "family_disjoint": family_disjoint,
        "template_disjoint": None,
        "all_splits_nonempty": not empty_splits,
        "empty_splits": empty_splits,
        "family_overlap": overlap,
        "warnings": warnings,
    }


def build_manifest(tasks: list[dict[str, str]], *, seed: int = 20261116,
                   ratios: tuple[float, ...] = DEFAULT_RATIOS,
                   names: tuple[str, ...] = SPLIT_NAMES) -> dict[str, Any]:
    """Allocate within each family using the largest-remainder method, ordered by seed and unique ID; do not split by family groups."""
    _validate_config(seed, names, ratios)
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= MAX_TASKS:
        raise SplitError("invalid_task_pool")
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    seen_ids: set[str] = set()
    for task in tasks:
        if not _valid_task(task):
            raise SplitError("invalid_pool_entry")
        if task["id"] in seen_ids:
            raise SplitError("duplicate_pool_id")
        seen_ids.add(task["id"])
        groups[task["family"]].append(task)

    buckets: dict[str, list[dict[str, str]]] = {name: [] for name in names}
    for family in sorted(groups):
        members = sorted(groups[family], key=lambda t: (_rank(seed, t["id"]), t["id"]))
        counts = _allocation(len(members), ratios)
        cursor = 0
        for name, count in zip(names, counts):
            buckets[name].extend(members[cursor:cursor + count])
            cursor += count

    entries = [{**task, "split": name} for name in names for task in buckets[name]]
    manifest: dict[str, Any] = {
        "schema_version": _SCHEMA_VERSION,
        "kind": MANIFEST_KIND,
        "strategy": _STRATEGY,
        "seed": seed,
        "ratios": dict(zip(names, ratios)),
        "names": list(names),
        "tasks": entries,
        **_derived_metadata(entries, names),
    }
    manifest["digest"] = manifest_digest(manifest)
    return manifest


def validate_manifest(manifest: Any) -> dict[str, Any]:
    """Validate the v2 structure and recompute derived metadata; a digest does not replace semantic validation."""
    if (not isinstance(manifest, dict)
            or type(manifest.get("schema_version")) is not int
            or manifest["schema_version"] != _SCHEMA_VERSION):
        raise SplitError("invalid_manifest_version")
    if set(manifest) != _MANIFEST_KEYS:
        raise SplitError("invalid_manifest_fields")
    if manifest["kind"] != MANIFEST_KIND:
        raise SplitError("invalid_manifest_kind")
    if manifest["strategy"] != _STRATEGY:
        raise SplitError("invalid_manifest_strategy")
    names = manifest["names"]
    if not isinstance(names, list):
        raise SplitError("invalid_manifest_names")
    ratios = manifest["ratios"]
    # Validate names first to prevent non-string elements from raising non-protocol errors in set or dictionary operations.
    _validate_names(names)
    if not isinstance(ratios, dict) or set(ratios) != set(names):
        raise SplitError("invalid_manifest_ratios")
    _validate_config(manifest["seed"], names, [ratios[name] for name in names])
    if not _is_sha256(manifest["digest"]):
        raise SplitError("invalid_manifest_digest")
    try:
        digest = manifest_digest(manifest)
    except (ValueError, TypeError, OverflowError) as exc:
        raise SplitError("invalid_manifest_json") from exc
    if digest != manifest["digest"]:
        raise SplitError("manifest_digest_mismatch")
    tasks = manifest["tasks"]
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= MAX_TASKS:
        raise SplitError("invalid_manifest_tasks")
    ids: set[str] = set()
    for task in tasks:
        if (not _valid_task(task, assigned=True)
                or not isinstance(task["split"], str) or task["split"] not in names):
            raise SplitError("invalid_manifest_entry")
        if task["id"] in ids:
            raise SplitError("manifest_duplicate_id")
        ids.add(task["id"])
    for key, expected in _derived_metadata(tasks, names).items():
        # Comparing JSON representations also rejects booleans masquerading as 0/1 and counts changed to floats.
        if _canonical(manifest[key]) != _canonical(expected):
            raise SplitError("manifest_" + key + "_mismatch")
    return manifest


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SplitError("duplicate_manifest_json_key")
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise SplitError("invalid_manifest_json_constant")


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.is_file() or path.stat().st_size > MAX_MANIFEST_BYTES:
        raise SplitError("invalid_manifest_file")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"),
                              object_pairs_hook=_unique_object,
                              parse_constant=_reject_constant)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise SplitError("invalid_manifest_json") from exc
    return validate_manifest(manifest)


def split_ids(manifest: dict[str, Any], name: str) -> set[str]:
    if name not in manifest["names"]:
        raise SplitError("unknown_split")
    return {task["id"] for task in manifest["tasks"] if task["split"] == name}
