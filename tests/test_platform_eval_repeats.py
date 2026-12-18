from __future__ import annotations

import json
import socket

import pytest

from bench import platform_eval as pe


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("离线测试禁止网络与外部执行")

    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr("subprocess.Popen", denied)


def _manifest(tmp_path, *, training=True):
    data = {
        "scope": "development",
        "official": False,
        "tasks": [
            {
                "id": "eval-1",
                "goal": "在 result.md 写出验收依据",
                "checks": [{"path": "result.md", "contains": "验收依据"}],
            }
        ],
        "train_tasks": [
            {
                "id": "train-1",
                "goal": "在 result.md 写出训练经验",
                "checks": [{"path": "result.md", "contains": "训练经验"}],
            }
        ] if training else [],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_cli_repeats_produces_isolated_runs_and_paired_stats(tmp_path, capsys):
    output = tmp_path / "out-repeats"
    code = pe.main(["--manifest", str(_manifest(tmp_path)), "--output", str(output),
                    "--repeats", "3"])
    assert code == 0
    report = json.loads((output / "results.json").read_text(encoding="utf-8"))
    assert json.loads(capsys.readouterr().out) == report
    assert report["repeats"] == 3
    for mode in pe.MODES:
        mode_data = report["modes"][mode]
        assert len(mode_data["runs"]) == 3
        assert mode_data["aggregate"]["task_count"] == 3
        assert mode_data["aggregate"]["completion_rate"] == 1.0
        stats = mode_data["repeat_stats"]
        assert stats["completion_rate"]["n"] == 3
        assert stats["completion_rate"]["mean"] == 1.0
        assert stats["completion_rate"]["ci_low"] == 1.0
        assert stats["completion_rate"]["ci_high"] == 1.0
        assert stats["calls"]["n"] == 3
        assert stats["elapsed_s"]["n"] == 3
        assert stats["tokens"]["n"] == 3
        for idx in range(3):
            assert (output / mode / f"repeat-{idx}" / "eval-0").is_dir()
    # Memory repeats each have isolated train-memory seeds.
    for idx in range(3):
        train_file = output / "memory" / f"repeat-{idx}" / "train-memory" / "coordinator.json"
        eval_file = output / "memory" / f"repeat-{idx}" / "eval-memory-0" / "coordinator.json"
        assert len(json.loads(train_file.read_text(encoding="utf-8"))["records"]) == 1
        assert len(json.loads(eval_file.read_text(encoding="utf-8"))["records"]) == 2
    comparisons = report["comparisons"]
    assert set(comparisons) == {"multi_vs_single", "memory_vs_multi"}
    assert comparisons["multi_vs_single"]["completion_rate"]["delta_mean"] == 0.0
    assert comparisons["multi_vs_single"]["calls"]["direction"] == "positive"
    md = (output / "report.md").read_text(encoding="utf-8")
    assert "重复对照统计（repeats=3）" in md
    assert "multi_vs_single" in md
    assert "memory_vs_multi" in md


def test_repeats_subset_modes_only_includes_available_comparisons(tmp_path):
    output = tmp_path / "out-subset"
    report = pe.run_evaluation(_manifest(tmp_path, training=False), output, pe.Limits(),
                               modes=("single", "multi"), repeats=2)
    assert report["repeats"] == 2
    assert set(report["comparisons"]) == {"multi_vs_single"}
    assert "memory_vs_multi" not in report["comparisons"]


def test_repeats_default_one_is_backward_compatible(tmp_path):
    output = tmp_path / "out-single"
    report = pe.run_evaluation(_manifest(tmp_path), output, pe.Limits(), modes=("single",))
    assert "repeats" not in report
    assert "comparisons" not in report
    assert "runs" not in report["modes"]["single"]
    assert (output / "single" / "eval-0").is_dir()


@pytest.mark.parametrize("bad_repeats", [0, -1, pe.MAX_REPEATS + 1, True, "2"])
def test_invalid_repeats_rejected(tmp_path, bad_repeats):
    with pytest.raises(ValueError):
        pe.run_evaluation(_manifest(tmp_path), tmp_path / "bad", pe.Limits(),
                          modes=("single",), repeats=bad_repeats)
