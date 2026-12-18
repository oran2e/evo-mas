"""Exercise the actual threaded host with deterministic external replies."""
import time

import pytest

from mas.showcase import SCENARIOS
from mas.web import WebApplication


def payload(identity):
    scenario = next(item for item in SCENARIOS if item["id"] == identity)
    return {key: scenario[key] for key in ("goal", "recipients", "checks", "memory_enabled")}


def drain(app, identity, *, deny=None, message=False):
    answered, kinds = set(), []
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        app.tick()
        record = next(job for job in app.state()["jobs"] if job["id"] == identity)
        for request in record["pending"]:
            if request["id"] in answered:
                continue
            answered.add(request["id"])
            kinds.append(request["kind"])
            if message and request["kind"] == "human":
                app.message(identity, {"text": "请补充一份消息确认。", "recipients": ["reviewer"]})
            app.answer(identity, {"id": request["id"], "answer": "no" if request["kind"] == deny else "yes"})
        if record["result"] is not None and identity not in app.running:
            return record, kinds
        time.sleep(0.002)
    pytest.fail("showcase did not terminate")


def make_app(tmp_path):
    return WebApplication(tmp_path / "host", showcase=True, max_calls=64,
                          max_tokens=2000000, seconds=60, memory_root=tmp_path / "memory")


def test_full_real_handoffs_repair_approvals_and_messages(tmp_path):
    app = make_app(tmp_path)
    try:
        record, kinds = drain(app, app.submit(payload("full")), message=True)
        assert record["result"]["passed"] is True, record["result"]
        assert kinds == ["human", "python", "python", "python", "git"]
        events = record["events"]
        assert {e["actor"] for e in events if e["event"] == "frame_complete"} == {"coordinator", "coder", "researcher", "reviewer"}
        python = [e for e in events if e["event"] == "tool_result" and e.get("tool") == "python_run"]
        assert [e["ok"] for e in python] == [False, True, True]
        assert any(e["event"] == "message" and e["actor"] == "human" for e in events)
        assert "DEMO_READY" in app.artifact(record["id"], "coordinator", "final.md")["content"]
        assert any(e["event"] == "memory_retrieval" and "count" in e for e in events)
        followup = app.followup(record["id"], {"text": "写一份后续摘要", "recipients": ["coordinator"]})
        followup_record, _ = drain(app, followup)
        assert followup_record["result"]["verification"] == "unverified"
    finally:
        app.close()


@pytest.mark.parametrize("denied", ["python", "git"])
def test_denial_never_claims_ready(tmp_path, denied):
    app = make_app(tmp_path)
    try:
        record, _ = drain(app, app.submit(payload("full")), deny=denied)
        assert record["result"]["passed"] is False
        assert "DEMO_BLOCKED" in app.artifact(record["id"], "coordinator", "final.md")["content"]
        assert any(e.get("error") == "APPROVAL_DENIED" for e in record["events"])
    finally:
        app.close()


@pytest.mark.parametrize("scenario,expected", [("acceptance_failure", False), ("permission", True), ("budget", False), ("automation", True)])
def test_exception_scenarios(tmp_path, scenario, expected):
    app = make_app(tmp_path)
    try:
        record, _ = drain(app, app.submit(payload(scenario)))
        assert record["result"]["passed"] is expected, record["result"]
        if scenario == "budget":
            assert record["result"]["error"] == "BUDGET_EXCEEDED"
            assert record["result"]["calls"] == 3
        if scenario == "permission":
            assert any(e.get("error") == "TOOL_NOT_ALLOWED" for e in record["events"])
    finally:
        app.close()


def test_automation_host_run_and_shared_failure_memory(tmp_path):
    app = make_app(tmp_path)
    try:
        first, _ = drain(app, app.submit(payload("permission")))
        second, _ = drain(app, app.submit(payload("permission")))
        assert any(e["event"] == "memory_retrieval" and e["count"] > 0 for e in second["events"])
        scenario = payload("automation")
        scenario.pop("memory_enabled")
        automation = app.store.create({**scenario, "name": "showcase", "interval_seconds": 60, "enabled": False})
        record, _ = drain(app, app.store.enqueue(automation_id=automation))
        assert record["result"]["passed"] is True
        app.store.enable(automation, True)
        app.store.enable(automation, False)
    finally:
        app.close()


def test_showcase_rejects_live_backends(tmp_path):
    with pytest.raises(ValueError):
        WebApplication(tmp_path / "invalid", showcase=True, docker={"enabled": True})
