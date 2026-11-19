"""Evaluation protocol: deterministic splits, repeat statistics and runner gating.

These are protocol/plumbing tests. They do not claim that any switch improves a
live model, and no network request is made.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from bench import splits, stats
from bench.runner import read_task_object, run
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
                   tasks_dir: Path = DEV_TASKS) -> Path:
    sources = {}
    for source in tasks_dir.glob("*.md"):
        task = read_task_object(source)
        sources[task["id"]] = {
            "id": task["id"], "family": task["family"],
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        }
    body = build_manifest([sources[task_id] for task_id in assignments], seed=seed)
    for task in body["tasks"]:
        task["split"] = assignments[task["id"]]
    body.update(splits._derived_metadata(body["tasks"], body["names"]))
    body["digest"] = manifest_digest(body)
    validate_manifest(body)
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
        assert manifest["family_disjoint"] is True
        assert manifest["all_splits_nonempty"] is False
        assert manifest["empty_splits"] == ["selection", "heldout"]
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

    def test_input_order_does_not_change_manifest(self):
        tasks = pool(31, families=5)
        assert build_manifest(tasks, seed=42) == build_manifest(tasks[::-1], seed=42)

    def test_equal_ratios_share_all_families_not_tasks(self):
        manifest = build_manifest(pool(15, families=5), ratios=(1 / 3,) * 3)
        assert manifest["schema_version"] == 2
        assert manifest["strategy"] == "within_family_stratified"
        assert manifest["counts"] == dict.fromkeys(NAMES, 5)
        assert manifest["task_disjoint"] is True
        assert manifest["family_disjoint"] is False
        assert manifest["template_disjoint"] is None
        assert manifest["all_splits_nonempty"] is True
        assert manifest["underpopulated_families"] == []
        families = [f"family_{i}" for i in range(5)]
        assert manifest["family_overlap"] == {
            "development": {"selection": families, "heldout": families},
            "selection": {"heldout": families},
        }
        assert manifest["family_coverage"] == {f: dict.fromkeys(NAMES, 1) for f in families}
        assert validate_manifest(manifest) is manifest

    def test_pairwise_overlap_not_only_three_way_intersection(self):
        manifest = build_manifest(pool(3), ratios=(0.6, 0.2, 0.2))
        assert manifest["counts"] == dict(zip(NAMES, (2, 1, 0)))
        assert manifest["family_disjoint"] is False
        assert manifest["family_overlap"]["development"]["selection"] == ["family_0"]
        assert manifest["family_overlap"]["development"]["heldout"] == []
        assert manifest["all_splits_nonempty"] is False
        assert manifest["empty_splits"] == ["heldout"]

    @pytest.mark.parametrize(("key", "value"), [
        ("counts", dict.fromkeys(NAMES, 0)),
        ("family_coverage", {}),
        ("underpopulated_families", ["family_0"]),
        ("task_disjoint", False), ("task_disjoint", 1),
        ("family_disjoint", True), ("template_disjoint", True),
        ("all_splits_nonempty", False), ("empty_splits", ["heldout"]),
        ("family_overlap", {}), ("warnings", []),
    ])
    def test_resigned_metadata_forgery_is_rejected(self, key, value):
        manifest = build_manifest(pool(15, families=5), ratios=(1 / 3,) * 3)
        manifest[key] = value
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError, match=f"manifest_{key}_mismatch"):
            validate_manifest(manifest)

    def test_resigned_coverage_count_forgery_is_rejected(self):
        manifest = build_manifest(pool(15, families=5), ratios=(1 / 3,) * 3)
        manifest["family_coverage"]["family_0"]["development"] = 2
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError, match="manifest_family_coverage_mismatch"):
            validate_manifest(manifest)

    @pytest.mark.parametrize("version", [1, True, 2.0])
    def test_legacy_or_noninteger_version_rejected(self, version):
        manifest = build_manifest(pool(12))
        manifest["schema_version"] = version
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError, match="invalid_manifest_version"):
            validate_manifest(manifest)

    @pytest.mark.parametrize("ratio", [float("nan"), float("inf"), -float("inf"),
                                      True, 0, -0.1, "0.6", 10**400])
    def test_invalid_ratios_rejected_in_build_and_validate(self, ratio):
        with pytest.raises(SplitError, match="invalid_ratios"):
            build_manifest(pool(12), ratios=(ratio, 0.2, 0.2))
        manifest = build_manifest(pool(12))
        manifest["ratios"]["development"] = ratio
        with pytest.raises(SplitError, match="invalid_ratios"):
            validate_manifest(manifest)

    @pytest.mark.parametrize("names", [("", "selection"), (" ", "selection"),
                                      ("x", "x"), ("x", []), ("only",), "abc"])
    def test_invalid_names_rejected(self, names):
        with pytest.raises(SplitError):
            build_manifest(pool(12), names=names)
        manifest = build_manifest(pool(12))
        manifest["names"] = names if isinstance(names, str) else list(names)
        with pytest.raises(SplitError):
            validate_manifest(manifest)

    @pytest.mark.parametrize("seed", [True, -1, 2**31, 1.0, "1", None])
    def test_invalid_seed_rejected(self, seed):
        with pytest.raises(SplitError, match="invalid_seed"):
            build_manifest(pool(12), seed=seed)
        manifest = build_manifest(pool(12))
        manifest["seed"] = seed
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError, match="invalid_seed"):
            validate_manifest(manifest)

    @pytest.mark.parametrize("sha", ["g" * 64, "a" * 63, "A" * 64, 123])
    def test_invalid_task_sha_rejected(self, sha):
        tasks = pool(12)
        tasks[0]["sha256"] = sha
        with pytest.raises(SplitError, match="invalid_pool_entry"):
            build_manifest(tasks)
        manifest = build_manifest(pool(12))
        manifest["tasks"][0]["sha256"] = sha
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError, match="invalid_manifest_entry"):
            validate_manifest(manifest)

    @pytest.mark.parametrize("location", ["root", "task", "ratios", "counts"])
    def test_unknown_fields_rejected_after_resigning(self, location):
        manifest = build_manifest(pool(12))
        target = (manifest if location == "root" else manifest["tasks"][0]
                  if location == "task" else manifest[location])
        target["unknown"] = 1
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError):
            validate_manifest(manifest)

    @pytest.mark.parametrize("key", ["schema_version", "sha256", "development"])
    def test_duplicate_json_keys_rejected(self, tmp_path, key):
        manifest = build_manifest(pool(12))
        text = json.dumps(manifest)
        value = (2 if key == "schema_version" else manifest["tasks"][0]["sha256"]
                 if key == "sha256" else manifest["ratios"]["development"])
        token = json.dumps(key) + ": " + json.dumps(value)
        assert token in text
        text = text.replace(token, token + ", " + token, 1)
        path = tmp_path / "duplicate.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(SplitError, match="duplicate_manifest_json_key"):
            splits.load_manifest(path)

    @pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity", "1e400"])
    def test_nonfinite_json_ratios_rejected(self, tmp_path, constant):
        text = json.dumps(build_manifest(pool(12))).replace('"development": 0.6',
                                                           '"development": ' + constant, 1)
        path = tmp_path / "nonfinite.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(SplitError):
            splits.load_manifest(path)

    @pytest.mark.parametrize(("key", "value"), [
        ("strategy", "family_grouped"), ("kind", "other"),
        ("digest", "g" * 64), ("ratios", dict.fromkeys(NAMES, 0.2)),
        ("ratios", {"development": 0.6, "selection": 0.4}),
        ("counts", {"development": 7.0, "selection": 3, "heldout": 2}),
    ])
    def test_invalid_protocol_fields_rejected(self, key, value):
        manifest = build_manifest(pool(12))
        manifest[key] = value
        if key != "digest":
            manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError):
            validate_manifest(manifest)

    def test_unknown_task_split_rejected(self):
        manifest = build_manifest(pool(12))
        manifest["tasks"][0]["split"] = "unknown"
        manifest["digest"] = manifest_digest(manifest)
        with pytest.raises(SplitError, match="invalid_manifest_entry"):
            validate_manifest(manifest)

    def test_custom_names_and_json_roundtrip(self, tmp_path):
        manifest = build_manifest(pool(12), names=("train", "test"), ratios=(0.5, 0.5))
        path = tmp_path / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        assert splits.load_manifest(path) == manifest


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
    def test_manifest_fixture_binds_real_task_hash_and_family(self, tmp_path):
        path = write_manifest(tmp_path / "manifest.json",
                              {"development_01_brief": "development"})
        manifest = splits.load_manifest(path)
        source = DEV_TASKS / "01_brief.md"
        task = manifest["tasks"][0]
        assert task["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
        assert task["family"] == read_task_object(source)["family"]
        assert manifest["family_coverage"] == {
            task["family"]: dict(zip(NAMES, (1, 0, 0))),
        }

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
                                   "development_03_sort": "development"})
        tasks = tmp_path / "tasks"
        tasks.mkdir()
        source = DEV_TASKS / "01_brief.md"
        (tasks / source.name).write_bytes(source.read_bytes())
        report = _run_fake(tmp_path, tasks, manifest, "development")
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
        manifest = write_manifest(tmp_path / "manifest.json", {"frozen_task": "development"},
                                  tasks_dir=tasks)
        report = run(tasks, tmp_path / "report.json", run_seconds=60, backend="fake",
                     fixture=local_fixture, repeats=1,
                     split_manifest=manifest, split="development")
        # Per-task containment: a manifest/task disagreement invalidates that
        # task rather than aborting the whole batch.
        assert report["status"] == "failed"
        row = report["tasks"][0]
        assert row["failure_class"] == "invalid_task"
        assert row["error_type"] == "TaskError"
