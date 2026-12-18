"""Offline regressions for persistence, restart, and periodic scheduling."""
import json
import os

import pytest

from mas.automation import MAX_JOBS, AutomationStore, QueueError, strict_json


def specification(**overrides):
    return {"name": "每日检查", "goal": "写一份候选报告", "recipients": ["coder"],
            "interval_seconds": 60, "enabled": True, **overrides}


def job_spec(**overrides):
    return {"goal": "离线任务", "recipients": ["coder"], "memory_enabled": False, **overrides}


def test_schedule_enabled_overlap_and_no_catchup(tmp_path):
    now = [1000.0]
    store = AutomationStore(tmp_path / "host", clock=lambda: now[0])
    try:
        identity = store.create(specification())
        store.tick()
        assert store.snapshot()["jobs"] == []
        now[0] += 60
        store.tick()
        first = store.snapshot()["jobs"][0]
        assert first["status"] == "queued"
        with pytest.raises(QueueError, match="AUTOMATION_BUSY"):
            store.enqueue(automation_id=identity)
        now[0] += 600
        store.tick()
        assert len(store.snapshot()["jobs"]) == 1
        store.status(first["id"], "completed")
        store.tick()
        assert len(store.snapshot()["jobs"]) == 1
        now[0] += 60
        store.tick()
        assert len(store.snapshot()["jobs"]) == 2
        store.enable(identity, False)
        now[0] += 10000
        store.tick()
        assert len(store.snapshot()["jobs"]) == 2
        store.status(store.snapshot()["jobs"][-1]["id"], "failed")
        manual = store.enqueue(automation_id=identity)
        assert manual
        store.enable(identity, True)
        assert store.snapshot()["automations"][0]["next_run"] == now[0] + 60
    finally:
        store.close()


def test_restart_interrupts_all_unfinished_and_resets_schedule(tmp_path):
    now = [1000.0]
    root = tmp_path / "host"
    store = AutomationStore(root, clock=lambda: now[0])
    automation = store.create(specification())
    identity = store.enqueue(automation_id=automation)
    store.status(identity, "waiting_approval")
    queued = store.enqueue(job_spec())
    store.close()
    now[0] += 6000
    restarted = AutomationStore(root, clock=lambda: now[0])
    try:
        assert {j["id"] for j in restarted.snapshot()["jobs"]} == {identity, queued}
        assert all(j["status"] == "interrupted" for j in restarted.snapshot()["jobs"])
        restarted.tick()
        assert len(restarted.snapshot()["jobs"]) == 2
        assert restarted.snapshot()["automations"][0]["next_run"] == now[0] + 60
        assert not any(word in (root / "queue.json").read_text() for word in ("api_key", "approval_id", "transcript"))
    finally:
        restarted.close()


@pytest.mark.parametrize("change", [
    {"interval_seconds": True}, {"interval_seconds": 59}, {"interval_seconds": 60.0},
    {"enabled": 1}, {"recipients": ["human"]}, {"recipients": ["coder", "coder"]},
    {"goal": ""}, {"name": "x" * 129}, {"api_key": "not-allowed"},
])
@pytest.mark.parametrize("optional", [{}, {"checks": []}])
def test_strict_input_schema(tmp_path, change, optional):
    store = AutomationStore(tmp_path / "host")
    try:
        with pytest.raises(QueueError):
            store.create(specification(**optional, **change))
        assert store.snapshot()["automations"] == []
    finally:
        store.close()


def test_private_modes_exclusive_lock_and_atomic_failure(tmp_path, monkeypatch):
    root = tmp_path / "host"
    store = AutomationStore(root)
    try:
        assert root.stat().st_mode & 0o777 == 0o700
        assert (root / "queue.json").stat().st_mode & 0o777 == 0o600
        with pytest.raises((OSError, QueueError)):
            AutomationStore(root)
        before = (root / "queue.json").read_bytes()

        def failed(*args, **kwargs):
            raise OSError("模拟原子替换失败")

        monkeypatch.setattr(os, "replace", failed)
        with pytest.raises(OSError):
            store.create(specification())
        assert (root / "queue.json").read_bytes() == before
        assert store.snapshot()["automations"] == []
        assert not list(root.glob(".queue-*"))
    finally:
        store.close()


def test_bounded_history_preserves_active(tmp_path):
    store = AutomationStore(tmp_path / "host")
    try:
        active = store.enqueue(job_spec())
        for _ in range(MAX_JOBS + 3):
            identity = store.enqueue(job_spec())
            store.status(identity, "completed")
        records = store.snapshot()["jobs"]
        assert len(records) == MAX_JOBS
        assert records[0]["id"] == active
        for record in records[1:]:
            assert record["status"] == "completed"
    finally:
        store.close()


@pytest.mark.parametrize("unsafe", ["symlink", "hardlink", "public", "schema"])
def test_reject_unsafe_persistent_state(tmp_path, unsafe):
    root = tmp_path / "host"
    store = AutomationStore(root)
    store.close()
    path = root / "queue.json"
    if unsafe == "symlink":
        path.rename(root / "saved")
        path.symlink_to(root / "saved")
    elif unsafe == "hardlink":
        os.link(path, root / "linked")
    elif unsafe == "public":
        path.chmod(0o644)
    else:
        data = json.loads(path.read_text())
        data["config"] = {"api_key": "forbidden"}
        path.write_text(json.dumps(data))
    with pytest.raises((OSError, QueueError)):
        AutomationStore(root)


@pytest.mark.parametrize("checks", [
    None, {}, True, [None], [{"agent": "coder", "path": "result.md"}],
    [{"agent": "coder", "path": "result.md", "contains": "x", "passed": True}],
    *[[{"agent": agent, "path": path, "contains": contains}] for agent, path, contains in (
        ("human", "result.md", "x"), ([], "result.md", "x"), ("coder", "../result.md", "x"),
        ("coder", "nested/result.md", "x"), ("coder", "result.py", "x"),
        ("coder", ".hidden.md", "x"), ("coder", "secret.md", "x"),
        ("coder", "password.md", "x"), ("coder", "config.md", "x"),
        ("coder", "result.md", ""), ("coder", "result.md", "   "),
        ("coder", "result.md", "x" * 1025), ("coder", "result.md", "\u0000"),
        ("coder", "result.md", "\ud800"), ("coder", "result.md", 1),
    )],
    [{"agent": "coder", "path": "result.md", "contains": "x"}] * 17,
])
@pytest.mark.parametrize("record_type", ["job", "automation"])
def test_checks_rejected_at_storage_boundary(tmp_path, checks, record_type):
    store = AutomationStore(tmp_path / "host")
    try:
        before = (store.root / "queue.json").read_bytes()
        with pytest.raises(QueueError):
            if record_type == "job":
                store.enqueue(job_spec(checks=checks))
            else:
                store.create(specification(checks=checks))
        assert store.snapshot()["jobs"] == []
        assert store.snapshot()["automations"] == []
        assert (store.root / "queue.json").read_bytes() == before
    finally:
        store.close()


def test_checks_persist_default_and_old_records(tmp_path):
    root = tmp_path / "host"
    store = AutomationStore(root)
    checks = [{"agent": "reviewer", "path": "report.txt", "contains": "验" * 1024}] * 16
    store.enqueue(job_spec(checks=checks))
    store.enqueue(job_spec())
    automation = store.create(specification())
    store.enqueue(automation_id=automation)
    assert store.snapshot()["automations"][0]["checks"] == []
    assert all(j["checks"] == [] for j in store.snapshot()["jobs"][1:])
    checks[0]["contains"] = "外部修改"
    assert store.snapshot()["jobs"][0]["checks"][0]["contains"] == "验" * 1024
    store.close()
    path = root / "queue.json"
    data = json.loads(path.read_text())
    assert data["version"] == 1
    assert data["automations"][0]["checks"] == []
    del data["automations"][0]["checks"]
    del data["jobs"][1]["checks"]
    path.write_text(json.dumps(data))
    restarted = AutomationStore(root)
    try:
        assert restarted.snapshot()["jobs"][0]["checks"][0]["contains"] == "验" * 1024
        assert restarted.snapshot()["jobs"][1]["checks"] == []
        assert restarted.snapshot()["automations"][0]["checks"] == []
        persisted = json.loads(path.read_text())
        assert persisted["version"] == 1
        assert persisted["jobs"][1]["checks"] == []
        assert persisted["automations"][0]["checks"] == []
        restarted.enqueue(automation_id=automation)
        assert restarted.snapshot()["jobs"][-1]["checks"] == []
        restarted.create(specification(checks=[]))
    finally:
        restarted.close()
    data = json.loads(path.read_text())
    data["jobs"][0]["checks"][0]["path"] = "../bad.md"
    path.write_text(json.dumps(data))
    with pytest.raises(QueueError):
        AutomationStore(root)


@pytest.mark.parametrize("trigger", ["manual", "scheduled"])
def test_automation_checks_are_independent_job_snapshots(tmp_path, trigger):
    now = [1000.0]
    root = tmp_path / "host"
    store = AutomationStore(root, clock=lambda: now[0])
    original = {"agent": "coder", "path": "result.md", "contains": "初始结果"}
    checks = [dict(original)]
    try:
        identity = store.create(specification(checks=checks))
        checks[0]["contains"] = "外部修改"
        checks.append({"agent": "reviewer", "path": "report.txt", "contains": "外部新增"})
        assert store.snapshot()["automations"][0]["checks"] == [original]

        def trigger_job():
            if trigger == "manual":
                store.enqueue(automation_id=identity)
            else:
                now[0] += 60
                store.tick()

        trigger_job()
        snapshot = store.snapshot()
        first = snapshot["jobs"][0]
        assert first["automation_id"] == identity
        assert first["memory_enabled"] is True
        assert first["checks"] == [original]
        assert first["checks"] is not snapshot["automations"][0]["checks"]
        assert first["checks"][0] is not snapshot["automations"][0]["checks"][0]
        first["checks"][0]["contains"] = "任务快照修改"
        first["checks"].clear()
        assert snapshot["automations"][0]["checks"] == [original]
        assert store.snapshot()["jobs"][0]["checks"] == [original]

        store.status(first["id"], "completed")
        # Simulate a later configuration change and verify that historical jobs retain the checks in effect when triggered.
        updated = store.snapshot()
        updated["automations"][0]["checks"][0]["contains"] = "新结果"
        updated["automations"][0]["checks"].append(
            {"agent": "reviewer", "path": "report.txt", "contains": "通过"})
        assert updated["jobs"][0]["checks"] == [original]
        store._commit(updated)
        trigger_job()
        snapshot = store.snapshot()
        assert len(snapshot["jobs"]) == 2
        assert snapshot["jobs"][0]["checks"] == [original]
        assert snapshot["jobs"][1]["checks"] == snapshot["automations"][0]["checks"]
        assert len(snapshot["jobs"][1]["checks"]) == 2
        assert snapshot["jobs"][1]["checks"][0]["contains"] == "新结果"
    finally:
        store.close()

    restarted = AutomationStore(root, clock=lambda: now[0])
    try:
        restored = restarted.snapshot()
        assert restored["automations"][0]["checks"] == snapshot["automations"][0]["checks"]
        assert [job["checks"] for job in restored["jobs"]] == [
            job["checks"] for job in snapshot["jobs"]]
    finally:
        restarted.close()


@pytest.mark.parametrize("change", [
    {"checks": None},
    {"checks": [{"agent": "coder", "path": "../bad.md", "contains": "x"}]},
    {"checks": [{"agent": "coder", "path": "result.md", "contains": "x", "passed": True}]},
    {"unexpected": True},
    {"checks": [], "unexpected": True},
])
def test_reject_invalid_persisted_automation_checks_and_unknown_fields(tmp_path, change):
    root = tmp_path / "host"
    store = AutomationStore(root)
    try:
        store.create(specification())
    finally:
        store.close()
    path = root / "queue.json"
    data = json.loads(path.read_text())
    del data["automations"][0]["checks"]
    data["automations"][0].update(change)
    path.write_text(json.dumps(data))
    before = path.read_bytes()
    with pytest.raises(QueueError):
        AutomationStore(root)
    assert path.read_bytes() == before


def test_json_rejects_duplicate_keys_and_nonfinite():
    for raw in ('{"enabled":true,"enabled":false}', '{"value":NaN}', '{"value":Infinity}'):
        with pytest.raises(QueueError):
            strict_json(raw)
