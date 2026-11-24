"""Expanded-pool protocol tests: 15 tasks across 5 families, with at least 3 tasks per family.

Equal allocation provides full family coverage, but all splits share families and do not
form an independent, family-disjoint holdout. Tests use only fake replay, not real models.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from bench.runner import load_task, read_task_object, run
from bench.splits import build_manifest, split_ids, validate_manifest

ROOT = Path(__file__).resolve().parents[1]
DEV_TASKS = ROOT / "bench" / "tasks" / "development"
DEV_FIXTURE = ROOT / "bench" / "fixtures" / "development.json"

EXPECTED_FAMILIES = {
    "information_integration",
    "quantity_arithmetic",
    "deduplication_sorting",
    "chinese_constrained_writing",
    "static_code_patch",
}
MIN_PER_FAMILY = 3


def _task_files() -> list[Path]:
    return sorted(DEV_TASKS.glob("*.md"))


def _pool() -> list[dict[str, str]]:
    tasks: list[dict[str, str]] = []
    for path in _task_files():
        obj = read_task_object(path)
        tasks.append({
            "id": obj["id"],
            "family": obj["family"],
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    return tasks


class TestPoolShape:
    """Each family needs at least 3 tasks to cover all splits under an equal three-way allocation."""

    def test_at_least_fifteen_tasks(self):
        assert len(_task_files()) >= 15

    def test_five_families_covered(self):
        families = {read_task_object(f)["family"] for f in _task_files()}
        assert families == EXPECTED_FAMILIES

    def test_min_three_per_family(self):
        counts: dict[str, int] = {}
        for f in _task_files():
            family = read_task_object(f)["family"]
            counts[family] = counts.get(family, 0) + 1
        assert all(v >= MIN_PER_FAMILY for v in counts.values()), (
            f"underpopulated: { {k: v for k, v in counts.items() if v < MIN_PER_FAMILY} }"
        )

    def test_unique_task_ids(self):
        ids = [read_task_object(f)["id"] for f in _task_files()]
        assert len(ids) == len(set(ids))

    def test_all_tasks_load_with_fake_backend(self):
        for path in _task_files():
            task = load_task(path, backend="fake")
            assert task["split"] == "development"
            assert task["family"] in EXPECTED_FAMILIES

    def test_all_artifacts_are_md_or_txt(self):
        for path in _task_files():
            task = read_task_object(path)
            assert Path(task["artifact"]).suffix in {".md", ".txt"}

    def test_all_tasks_have_positive_content_predicate(self):
        for path in _task_files():
            task = read_task_object(path)
            has_content = any(
                p.get("kind") == "file_contains" and p.get("path") == task["artifact"]
                for p in task["done_when"]
            )
            assert has_content, f"task {task['id']} lacks positive content predicate"


class TestWithinFamilyManifest:
    """Equal allocation produces disjoint task IDs, but every pair of splits shares all five families."""

    def test_equal_split_shares_all_five_families(self):
        manifest = build_manifest(_pool(), seed=20261116, ratios=(1 / 3, 1 / 3, 1 / 3))
        assert manifest["schema_version"] == 2
        assert manifest["strategy"] == "within_family_stratified"
        assert manifest["family_disjoint"] is False
        assert manifest["task_disjoint"] is True
        assert manifest["template_disjoint"] is None
        assert manifest["all_splits_nonempty"] is True
        assert manifest["empty_splits"] == []
        assert manifest["underpopulated_families"] == []
        assert manifest["counts"] == {"development": 5, "selection": 5, "heldout": 5}
        for overlaps in manifest["family_overlap"].values():
            for families in overlaps.values():
                assert set(families) == EXPECTED_FAMILIES
        assert manifest["warnings"]

    def test_default_ratios_still_underpopulated_at_three(self):
        # 3 tasks per family with 0.6/0.2/0.2 yields (2, 1, 0) -> heldout empty.
        manifest = build_manifest(_pool(), seed=20261116)
        assert manifest["family_disjoint"] is False
        assert len(manifest["underpopulated_families"]) == 5
        assert manifest["counts"]["heldout"] == 0
        assert manifest["all_splits_nonempty"] is False
        assert manifest["empty_splits"] == ["heldout"]

    def test_splits_are_mutually_exclusive(self):
        manifest = build_manifest(_pool(), seed=42, ratios=(1 / 3, 1 / 3, 1 / 3))
        dev = split_ids(manifest, "development")
        sel = split_ids(manifest, "selection")
        held = split_ids(manifest, "heldout")
        assert dev.isdisjoint(sel)
        assert dev.isdisjoint(held)
        assert sel.isdisjoint(held)
        assert dev | sel | held == {t["id"] for t in manifest["tasks"]}

    def test_each_family_appears_in_each_split(self):
        manifest = build_manifest(_pool(), seed=99, ratios=(1 / 3, 1 / 3, 1 / 3))
        for split_name in ("development", "selection", "heldout"):
            families = {t["family"] for t in manifest["tasks"] if t["split"] == split_name}
            assert families == EXPECTED_FAMILIES, (
                f"split {split_name} missing families: {EXPECTED_FAMILIES - families}"
            )

    def test_manifest_is_deterministic(self):
        first = build_manifest(_pool(), seed=20261116, ratios=(1 / 3, 1 / 3, 1 / 3))
        second = build_manifest(_pool(), seed=20261116, ratios=(1 / 3, 1 / 3, 1 / 3))
        assert first["digest"] == second["digest"]
        assert first["tasks"] == second["tasks"]

    def test_manifest_validates(self):
        manifest = build_manifest(_pool(), seed=20261116, ratios=(1 / 3, 1 / 3, 1 / 3))
        assert validate_manifest(manifest) is manifest


class TestFakeReplay:
    """Every task must have a scripted fake reply that passes verification."""

    def test_all_tasks_have_fixtures(self):
        fixtures = json.loads(DEV_FIXTURE.read_text(encoding="utf-8"))
        for path in _task_files():
            task_id = read_task_object(path)["id"]
            assert task_id in fixtures, f"missing fixture for {task_id}"

    def test_fake_replay_all_pass(self, tmp_path):
        report = run(DEV_TASKS, tmp_path / "report.json", run_seconds=120,
                     backend="fake", fixture=DEV_FIXTURE, repeats=1)
        assert report["status"] == "completed"
        assert report["aggregate"]["passed_tasks"] == report["aggregate"]["total_tasks"]
        assert report["aggregate"]["total_tasks"] == 15

    def test_fake_replay_three_repeats_all_pass(self, tmp_path):
        report = run(DEV_TASKS, tmp_path / "report.json", run_seconds=300,
                     backend="fake", fixture=DEV_FIXTURE, repeats=3)
        assert report["status"] == "completed"
        assert report["aggregate"]["passed_tasks"] == 45
        assert report["aggregate"]["total_tasks"] == 45

    def test_no_repair_drops_only_patch_tasks(self, tmp_path):
        report = run(DEV_TASKS, tmp_path / "report.json", run_seconds=300,
                     backend="fake", fixture=DEV_FIXTURE, repeats=3, max_repairs=0)
        failed = [t for t in report["tasks"] if not t["passed"]]
        failed_ids = {t["id"] for t in failed}
        # Only static_code_patch tasks should fail (they need repair).
        for tid in failed_ids:
            family = read_task_object(
                next(f for f in _task_files() if read_task_object(f)["id"] == tid)
            )["family"]
            assert family == "static_code_patch", (
                f"unexpected failure in non-patch task {tid}"
            )
        assert len(failed) == 9  # 3 patch tasks x 3 repeats
        assert report["aggregate"]["passed_tasks"] == 36


class TestManifestRunnerIntegration:
    """The runner should filter tasks by manifest split without checking the
    task file's own ``split`` field — the manifest owns the assignment."""

    def test_development_split_runs_five_tasks(self, tmp_path):
        pool = _pool()
        manifest_data = build_manifest(pool, seed=20261116, ratios=(1 / 3, 1 / 3, 1 / 3))
        manifest_path = tmp_path / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest_data, ensure_ascii=False), encoding="utf-8")
        report = run(DEV_TASKS, tmp_path / "report.json", run_seconds=120,
                     backend="fake", fixture=DEV_FIXTURE, repeats=1,
                     split_manifest=manifest_path, split="development")
        assert report["status"] == "completed"
        assert len(report["tasks"]) == 5
        assert all(t["passed"] for t in report["tasks"])
        protocol = report["evaluation_protocol"]
        assert protocol["family_disjoint"] is False
        assert protocol["split_task_count"] == 5

    def test_fake_backend_rejects_selection_split(self, tmp_path):
        pool = _pool()
        manifest_data = build_manifest(pool, seed=20261116, ratios=(1 / 3, 1 / 3, 1 / 3))
        manifest_path = tmp_path / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest_data, ensure_ascii=False), encoding="utf-8")
        report = run(DEV_TASKS, tmp_path / "report.json", run_seconds=60,
                     backend="fake", fixture=DEV_FIXTURE, repeats=1,
                     split_manifest=manifest_path, split="selection")
        assert report["status"] == "aborted"
        assert report["errors"][0]["error_type"] == "TaskError"
