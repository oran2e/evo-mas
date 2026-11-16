"""Evaluation protocol: deterministic splits, repeat statistics and runner gating.

These are protocol/plumbing tests. They do not claim that any switch improves a
live model, and no network request is made.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from bench import splits, stats
from bench.runner import run
from bench.splits import (SplitError, build_manifest, manifest_digest, split_ids,
                          validate_manifest)

ROOT = Path(__file__).resolve().parents[1]
DEV_TASKS = ROOT / "bench" / "tasks" / "development"
DEV_FIXTURE = ROOT / "bench" / "fixtures" / "development.json"
NAMES = ("development", "selection", "heldout")


def pool(count: int, *, families: int = 1) -> list[dict[str, str]]:
    return [
        {"id": f"task_{i:03d}", "family": f"family_{i % families}",
         "sha256": f"{i:064x}"}
        for i in range(count)
    ]


def write_manifest(path: Path, assignments: dict[str, str], *, seed: int = 7,
                   families: dict[str, str] | None = None) -> Path:
    tasks = [
        {"id": task_id, "family": (families or {}).get(task_id, "family_a"),
         "sha256": f"{index + 1:064x}", "split": split}
        for index, (task_id, split) in enumerate(assignments.items())
    ]
    body = {
        "schema_version": 1, "kind": splits.MANIFEST_KIND, "seed": seed,
        "ratios": dict(zip(NAMES, (0.6, 0.2, 0.2))), "names": list(NAMES),
        "tasks": tasks,
        "counts": {name: sum(task["split"] == name for task in tasks) for name in NAMES},
        "family_coverage": {}, "underpopulated_families": [], "family_disjoint": True,
        "warnings": [],
    }
    body["digest"] = manifest_digest(body)
    path.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    return path


class TestStratifiedSplits:
    def test_manifest_is_deterministic_for_a_seed(self):
        first = build_manifest(pool(30, families=3), seed=42)
        second = build_manifest(pool(30, families=3), seed=42)
        assert first["digest"] == second["digest"]
        assert first["tasks"] == second["tasks"]

    def test_different_seed_changes_allocation(self):
        assert build_manifest(pool(30, families=3), seed=1)["digest"] != \
               build_manifest(pool(30, families=3), seed=2)["digest"]

    def test_every_task_in_exactly_one_split(self):
        manifest = build_manifest(pool(31, families=4), seed=9)
        ids = [task["id"] for task in manifest["tasks"]]
        assert len(ids) == len(set(ids)) == 31
        membership = [sum(task["id"] == task_id for task in manifest["tasks"])
                      for task_id in ids]
        assert set(membership) == {1}

    def test_largest_remainder_respects_ratio_within_family(self):
        manifest = build_manifest(pool(10, families=1), seed=0)
        assert [manifest["counts"][name] for name in NAMES] == [6, 2, 2]

    def test_underpopulated_family_is_reported_not_disguised(self):
        # Five families, one task each: no family can appear in all three splits.
        manifest = build_manifest(pool(5, families=5), seed=3)
        assert manifest["family_disjoint"] is False
        assert len(manifest["underpopulated_families"]) == 5
        assert manifest["warnings"]
        assert validate_manifest(manifest) is manifest

    def test_digest_tampering_is_rejected(self):
        manifest = build_manifest(pool(12), seed=0)
        manifest["tasks"][0]["id"] = "rewritten"
        with pytest.raises(SplitError) as error:
            validate_manifest(manifest)
        assert error.value.args[0] == "manifest_digest_mismatch"

    def test_duplicate_id_is_rejected(self):
        manifest = build_manifest(pool(12), seed=0)
        manifest["tasks"][1]["id"] = manifest["tasks"][0]["id"]
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError) as error:
            validate_manifest(manifest)
        assert error.value.args[0] == "manifest_duplicate_id"

    def test_roundtrip_and_split_ids(self):
        manifest = build_manifest(pool(12), seed=0)
        assert validate_manifest(manifest) is manifest
        assert set(split_ids(manifest, "development")) <= {t["id"] for t in manifest["tasks"]}
        assert split_ids(manifest, "development").isdisjoint(split_ids(manifest, "heldout"))


class TestRepeatStatistics:
    def test_bootstrap_is_reproducible_with_fixed_seed(self):
        values = [0.2, 0.4, 0.6, 0.8]
        first = stats.bootstrap_ci(values, n_boot=300, seed=11)
        second = stats.bootstrap_ci(values, n_boot=300, seed=11)
        assert first == second

    def test_interval_covers_known_mean(self):
        result = stats.bootstrap_ci(list(range(10)), n_boot=3000, seed=5)
        assert result["mean"] == 4.5
        assert result["ci_low"] < 4.5 < result["ci_high"]

    def test_single_repeat_has_no_interval(self):
        result = stats.bootstrap_ci([0.7])
        assert result["n"] == 1
        assert result["ci_low"] is None and result["ci_high"] is None
        assert result["note"] == "insufficient_repeats_for_interval"

    def test_paired_delta_direction(self):
        positive = stats.paired_delta([0.5] * 10, [0.8] * 10, seed=0)
        assert positive["direction"] == "positive"
        assert positive["ci_low"] > 0
        assert positive["positive_prob"] == 1.0
        negative = stats.paired_delta([0.8] * 10, [0.5] * 10, seed=0)
        assert negative["direction"] == "negative"
        assert negative["ci_high"] < 0
        mixed = stats.paired_delta([0.0, 1.0] * 5, [1.0, 0.0] * 5, seed=0)
        assert mixed["direction"] == "inconclusive"

    def test_misaligned_paired_samples_rejected(self):
        with pytest.raises(ValueError):
            stats.paired_delta([0.1, 0.2], [0.3])


def _run_fake(tmp_path: Path, tasks_dir: Path, manifest: Path | None = None,
              split: str | None = None) -> dict:
    return run(tasks_dir, tmp_path / "report.json", run_seconds=60, backend="fake",
               fixture=DEV_FIXTURE, repeats=1, split_manifest=manifest, split=split)


class TestRunnerProtocolGating:
    def test_default_run_has_no_protocol_block(self, tmp_path):
        report = _run_fake(tmp_path, DEV_TASKS)
        assert report["status"] == "completed"
        assert "evaluation_protocol" not in report
        assert report["schema_version"] == 2

    def test_manifest_filters_to_listed_tasks(self, tmp_path):
        ids = ["development_01_brief", "development_03_sort"]
        manifest = write_manifest(tmp_path / "manifest.json", {i: "development" for i in ids})
        report = _run_fake(tmp_path, DEV_TASKS, manifest, "development")
        assert report["status"] == "completed"
        assert {row["id"] for row in report["tasks"]} == set(ids)
        protocol = report["evaluation_protocol"]
        assert protocol["split"] == "development"
        assert protocol["split_task_count"] == 2
        assert protocol["manifest_sha256"] == manifest_digest(json.loads(
            manifest.read_text(encoding="utf-8")))
        assert protocol["heldout_locked"] is False

    def test_missing_manifest_task_aborts(self, tmp_path):
        manifest = write_manifest(tmp_path / "manifest.json",
                                  {"development_01_brief": "development",
                                   "not_a_real_task": "development"})
        report = _run_fake(tmp_path, DEV_TASKS, manifest, "development")
        assert report["status"] == "aborted"
        assert report["errors"][0]["error_type"] == "TaskError"

    def test_fake_backend_cannot_touch_heldout(self, tmp_path):
        manifest = write_manifest(tmp_path / "manifest.json",
                                  {"development_01_brief": "heldout"})
        report = _run_fake(tmp_path, DEV_TASKS, manifest, "heldout")
        assert report["status"] == "aborted"
        assert report["errors"][0]["error_type"] == "TaskError"

    def test_split_without_manifest_aborts(self, tmp_path):
        report = _run_fake(tmp_path, DEV_TASKS, None, "development")
        assert report["status"] == "aborted"

    def test_tampered_manifest_aborts(self, tmp_path):
        manifest = write_manifest(tmp_path / "manifest.json",
                                  {"development_01_brief": "development"})
        body = json.loads(manifest.read_text(encoding="utf-8"))
        body["warnings"] = ["tampered"]
        manifest.write_text(json.dumps(body), encoding="utf-8")
        report = _run_fake(tmp_path, DEV_TASKS, manifest, "development")
        assert report["status"] == "aborted"

    def test_manifest_split_mismatch_aborts(self, tmp_path):
        source = DEV_TASKS / "01_brief.md"
        text = source.read_text(encoding="utf-8")
        text = text.replace('"id": "development_01_brief"', '"id": "frozen_task"')
        text = text.replace('"split": "development"', '"split": "heldout"')
        tasks = tmp_path / "tasks"
        tasks.mkdir()
        (tasks / "01_frozen.md").write_text(text, encoding="utf-8")
        fixture = json.loads(DEV_FIXTURE.read_text(encoding="utf-8"))
        fixture["frozen_task"] = fixture["development_01_brief"]
        local_fixture = tmp_path / "fixture.json"
        local_fixture.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
        manifest = write_manifest(tmp_path / "manifest.json", {"frozen_task": "development"})
        report = run(tasks, tmp_path / "report.json", run_seconds=60, backend="fake",
                     fixture=local_fixture, repeats=1,
                     split_manifest=manifest, split="development")
        # Per-task containment: a manifest/task disagreement invalidates that
        # task rather than aborting the whole batch.
        assert report["status"] == "failed"
        row = report["tasks"][0]
        assert row["failure_class"] == "invalid_task"
        assert row["error_type"] == "TaskError"
