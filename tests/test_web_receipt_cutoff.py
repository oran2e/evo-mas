"""Pure-memory receipt cutoff contracts; no server, model, tools, or disk store."""
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from mas.automation import QueueError
from mas.web import WebApplication, _Job


class MemoryStore:
    def __init__(self):
        self.state = "running"

    def snapshot(self):
        return {"jobs": [{"id": "synthetic-cutoff", "status": self.state}]}

    def status(self, identity, state):
        assert identity == "synthetic-cutoff"
        self.state = state

    def close(self):
        pass


@pytest.fixture
def rig(monkeypatch):
    app = object.__new__(WebApplication)
    app.lock = threading.RLock()
    app.stopping = False
    app.running = {"synthetic-cutoff"}
    app.store = MemoryStore()
    app.root = Path("synthetic-unused-root")
    app.max_calls, app.max_tokens, app.seconds = 1, 100, 1
    app.max_turns = 1
    app.no_memory = True
    app.memory_root = app.docker = app.git = None
    app.llm_factory = object
    job = _Job()
    app.jobs = {"synthetic-cutoff": job}
    result = {"status": "completed", "passed": False, "calls": 0}
    sent = []

    def send(text, recipients):
        assert not app.lock._is_owned()
        sent.append(text)
        return {"result": result}

    session = SimpleNamespace(run_group=lambda *a, **k: result, post_message=send)
    app.session_factory = lambda *a, **k: session
    monkeypatch.setattr("mas.web.Budget", lambda *a: SimpleNamespace(remaining_seconds=10))
    record = {"id": "synthetic-cutoff", "checks": [], "goal": "synthetic",
              "recipients": ["reviewer"], "memory_enabled": False}

    def enqueue(text="synthetic message"):
        app.message(record["id"], {"text": text, "recipients": ["reviewer"]})

    return SimpleNamespace(app=app, job=job, session=session, result=result,
                           sent=sent, record=record, enqueue=enqueue)


@pytest.mark.parametrize("count", [0, 1, 16, 64])
def test_cutoff_drains_only_preaccepted_fifo(rig, count):
    def run(*a, **k):
        for index in range(count):
            rig.enqueue(str(index))
        return rig.result

    original = rig.session.post_message

    def send(text, recipients):
        # Deterministic interleaving: worker returned but store still says running.
        assert rig.app.store.state == "running"
        with pytest.raises(QueueError, match="^MESSAGE_RECEIPT_CLOSED$"):
            rig.enqueue("late")
        return original(text, recipients)

    rig.session.run_group = run
    rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert rig.sent == [str(index) for index in range(count)]
    assert rig.job.messages.empty()
    assert rig.job.result == {**rig.result, "pending_message_count": 0,
                              "message_delivery_unknown_count": 0}
    assert rig.job.receiving_messages is False
    assert rig.job.inbox.closed and not rig.app.running


@pytest.mark.parametrize("count", [1, 64])
def test_tail_limit_rejects_internal_refill(rig, count):
    for index in range(count):
        rig.enqueue(str(index))

    def send(text, recipients):
        rig.sent.append(text)
        # Unsupported internal mutation simulates a broken callback, not message().
        rig.job.messages.put_nowait({"text": "internal", "recipients": recipients})
        if len(rig.sent) > count:
            raise AssertionError("tail processed beyond the receipt cutoff count")
        return {"result": rig.result}

    rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert len(rig.sent) == count
    assert rig.job.result["status"] == "failed"
    assert rig.job.result["error"] == "JOB_FAILED"
    assert rig.job.result["pending_message_count"] == count
    assert rig.job.result["message_delivery_unknown_count"] == 0
    assert rig.job.inbox.closed and not rig.app.running


@pytest.mark.parametrize("status", ["completed", "failed"])
def test_tail_commits_last_result_after_budget_expires(rig, monkeypatch, status):
    budget = SimpleNamespace(remaining_seconds=10)
    monkeypatch.setattr("mas.web.Budget", lambda *a: budget)
    rig.enqueue()
    last = {"status": status, "passed": False, "calls": 1}
    commits = []
    original = rig.app.store.status

    def commit(identity, state):
        commits.append(state)
        original(identity, state)

    def send(*args):
        budget.remaining_seconds = 0
        return {"result": last}

    rig.app.store.status = commit
    rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert rig.job.result == {**last, "pending_message_count": 0,
                              "message_delivery_unknown_count": 0}
    assert commits == [status]
    assert rig.job.inbox.closed and not rig.app.running


@pytest.mark.parametrize("failure", ["returned", "run_exception", "post_exception"])
def test_cutoff_failure_keeps_unprocessed_tail(rig, failure):
    for index in range(3):
        rig.enqueue(str(index))

    def run(*a, **k):
        if failure == "run_exception":
            raise RuntimeError("synthetic private detail")
        return {"status": "failed", "passed": False} if failure == "returned" else rig.result

    def send(*a):
        raise RuntimeError("synthetic private detail")

    rig.session.run_group = run
    if failure == "post_exception":
        rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert rig.job.messages.qsize() == (2 if failure == "post_exception" else 3)
    assert rig.job.receiving_messages is False
    assert rig.job.result["status"] == "failed"
    assert "private" not in str(rig.job.result)
    assert rig.job.inbox.closed and not rig.app.running


def test_cutoff_does_not_close_human_answer_channel(rig):
    rig.enqueue()

    def send(*a):
        assert rig.job.receiving_messages is False
        assert not rig.job.inbox.closed
        return {"result": rig.result}

    rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert rig.job.result == {**rig.result, "pending_message_count": 0,
                              "message_delivery_unknown_count": 0}


def test_cutoff_survives_store_commit_failure(rig):
    def status(*a):
        raise OSError("synthetic persistence failure")

    rig.app.store.status = status
    rig.app._work(rig.record, rig.job)
    assert rig.app.store.state == "running"
    assert rig.job.persistence_error is True
    with pytest.raises(QueueError, match="^JOB_NOT_RUNNING$"):
        rig.enqueue()
    assert rig.job.messages.empty()
    assert rig.job.inbox.closed and not rig.app.running


def test_cutoff_and_receipt_share_application_lock(rig):
    original = rig.job.__class__

    class CheckedJob(original):
        def __setattr__(self, name, value):
            if name == "receiving_messages" and value is False:
                assert rig.app.lock._is_owned()
            super().__setattr__(name, value)

    rig.job.__class__ = CheckedJob
    rig.app._work(rig.record, rig.job)
    assert rig.job.receiving_messages is False


@pytest.mark.parametrize("boundary", ["budget", "closed", "stopping"])
@pytest.mark.parametrize("after_posts", [0, 1])
def test_tail_checks_boundary_before_each_dequeue(rig, monkeypatch, boundary, after_posts):
    budget = SimpleNamespace(remaining_seconds=10)
    monkeypatch.setattr("mas.web.Budget", lambda *a: budget)
    for index in range(3):
        rig.enqueue(str(index))

    def reach_boundary():
        if boundary == "budget":
            budget.remaining_seconds = 0
        elif boundary == "closed":
            rig.job.inbox.close()
        else:
            rig.app.stopping = True

    def run(*a, **k):
        if after_posts == 0:
            reach_boundary()
        return rig.result

    original = rig.session.post_message

    def send(text, recipients):
        assert not rig.job.inbox.condition._is_owned()
        posted = original(text, recipients)
        if len(rig.sent) == after_posts:
            reach_boundary()
        return posted

    rig.session.run_group = run
    rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert rig.sent == [str(index) for index in range(after_posts)]
    assert list(rig.job.messages.queue) == [
        {"text": str(index), "recipients": ["reviewer"]}
        for index in range(after_posts, 3)
    ]
    if boundary == "stopping":
        # Existing stop path owns interruption elsewhere; do not invent a result.
        assert rig.job.result is None
    else:
        assert rig.job.result == {"status": "failed", "passed": False, "error": "JOB_FAILED",
                                  "pending_message_count": 3 - after_posts,
                                  "message_delivery_unknown_count": 0}
        assert rig.app.store.state == "failed"
    assert rig.job.inbox.closed and not rig.job.receiving_messages
    assert not rig.app.running


@pytest.mark.parametrize("status", ["completed", "failed"])
def test_empty_tail_preserves_result_without_extra_budget_check(rig, monkeypatch, status):
    # No remaining work: preserve the session outcome, not an artificial timeout.
    monkeypatch.setattr("mas.web.Budget", lambda *a: SimpleNamespace(remaining_seconds=0))
    result = {"status": status, "passed": False, "calls": 0}
    rig.session.run_group = lambda *a, **k: result
    rig.app._work(rig.record, rig.job)
    assert rig.job.result == {**result, "pending_message_count": 0,
                              "message_delivery_unknown_count": 0}
    assert rig.sent == []


@pytest.mark.parametrize("path", ["pump", "tail"])
@pytest.mark.parametrize("outcome", ["returned", "raised", "caught_then_returned"])
def test_message_counts_separate_unconsumed_and_unknown(rig, path, outcome):
    for index in range(3):
        rig.enqueue(str(index))
    calls = []

    def send(text, recipients):
        assert not rig.app.lock._is_owned()
        assert not rig.job.inbox.condition._is_owned()
        calls.append(text)
        if outcome != "returned" and len(calls) == 1:
            raise RuntimeError("synthetic private payload")
        return {"result": rig.result}

    def run(*a, **k):
        if path == "pump":
            try:
                rig.app._pump_messages(rig.job, rig.session,
                                       SimpleNamespace(remaining_seconds=10))
            except RuntimeError:
                if outcome != "caught_then_returned":
                    raise
        return rig.result

    rig.session.post_message = send
    rig.session.run_group = run
    rig.app._work(rig.record, rig.job)
    recovered = path == "pump" and outcome == "caught_then_returned"
    pending = 0 if outcome == "returned" or recovered else 2
    unknown = 0 if outcome == "returned" else 1
    assert rig.job.result["pending_message_count"] == pending
    assert rig.job.result["message_delivery_unknown_count"] == unknown
    expected = ([{"text": str(index), "recipients": ["reviewer"]}
                 for index in range(1, 3)] if pending else [])
    assert list(rig.job.messages.queue) == expected
    assert calls == (["0", "1", "2"] if pending == 0 else ["0"])
    assert rig.job.result["status"] == ("completed" if pending == 0 else "failed")
    assert "private" not in str(rig.job.result)


@pytest.mark.parametrize("returned_status", ["completed", "failed"])
def test_message_counts_are_host_owned_not_session_fields(rig, returned_status):
    rig.enqueue()
    result = {
        "status": returned_status, "passed": False,
        "pending_message_count": "synthetic private payload",
        "message_delivery_unknown_count": -100,
        "message_text": "synthetic private payload",
    }
    rig.session.run_group = lambda *a, **k: result
    rig.session.post_message = lambda *a: {"result": result}
    original = rig.job.result_snapshot

    def snapshot(value):
        assert rig.app.lock._is_owned()
        assert not rig.job.receiving_messages
        return original(value)

    rig.job.result_snapshot = snapshot
    rig.app._work(rig.record, rig.job)
    assert rig.job.result["pending_message_count"] == (1 if returned_status == "failed" else 0)
    assert rig.job.result["message_delivery_unknown_count"] == 0
    assert "message_text" not in rig.job.result
    assert "private" not in str(rig.job.result)


@pytest.mark.parametrize("nested_failure", [False, True])
def test_message_unknown_count_handles_reentrant_pump(rig, nested_failure):
    rig.enqueue("outer")
    rig.enqueue("inner")
    observed = []

    def send(text, recipients):
        observed.append(rig.job.message_delivery_unknown_count)
        if text == "outer":
            try:
                rig.app._pump_messages(rig.job, rig.session,
                                       SimpleNamespace(remaining_seconds=10))
            except RuntimeError:
                assert nested_failure
        elif nested_failure:
            raise RuntimeError("synthetic private payload")
        return {"result": rig.result}

    rig.session.post_message = send
    rig.app._work(rig.record, rig.job)
    assert observed == [1, 2]
    assert rig.job.result == {**rig.result, "pending_message_count": 0,
                              "message_delivery_unknown_count": int(nested_failure)}


def test_message_counts_survive_store_failure(rig):
    rig.enqueue()
    rig.session.run_group = lambda *a, **k: {"status": "failed", "passed": False}

    def status(*a):
        raise OSError("synthetic persistence failure")

    rig.app.store.status = status
    rig.app._work(rig.record, rig.job)
    assert rig.job.result == {"status": "failed", "passed": False, "error": "STATE_PERSISTENCE_UNKNOWN",
                              "pending_message_count": 1,
                              "message_delivery_unknown_count": 0}


@pytest.mark.parametrize("outcome", ["completed", "failed", "raised"])
@pytest.mark.parametrize("applied", [False, True])
def test_terminal_write_failure_is_unknown_without_retry(rig, outcome, applied):
    calls = []
    rig.enqueue()

    def run(*a, **k):
        if outcome == "raised":
            raise RuntimeError("synthetic private session detail")
        return {"status": outcome, "passed": outcome == "completed"}

    def status(identity, value):
        assert rig.app.lock._is_owned()
        calls.append(value)
        if applied:
            rig.app.store.state = value
        raise OSError("synthetic private persistence detail")

    rig.session.run_group = run
    rig.app.store.status = status
    rig.app._work(rig.record, rig.job)
    target = "completed" if outcome == "completed" else "failed"
    assert calls == [target]
    assert rig.app.store.state == (target if applied else "running")
    assert rig.job.persistence_error is True
    assert rig.job.result == {
        "status": "failed", "passed": False, "error": "STATE_PERSISTENCE_UNKNOWN",
        "pending_message_count": 0 if outcome == "completed" else 1,
        "message_delivery_unknown_count": 0,
    }
    assert rig.job.inbox.closed and not rig.app.running
    assert not rig.job.receiving_messages

    # Exercise the read-only projection directly, without constructing a server.
    stored = rig.app.store.snapshot()
    rig.app.store.snapshot = lambda: {**stored, "automations": []}
    rig.app.config = None
    rig.app.csrf_token = "synthetic"
    rig.app.max_jobs = 1
    view = rig.app.state()["jobs"][0]
    assert view["status"] == "failed"
    assert view["stored_status"] == (target if applied else "running")
    assert view["persistence_status"] == "unknown"
    assert view["can_followup"] is False
    view["result"]["error"] = "changed copy"
    assert rig.job.result["error"] == "STATE_PERSISTENCE_UNKNOWN"
    assert rig.app.store.snapshot()["jobs"][0]["status"] == view["stored_status"]
    with pytest.raises(QueueError, match="^JOB_NOT_RUNNING$"):
        rig.enqueue("late")
    with pytest.raises(QueueError, match="^FOLLOWUP_UNAVAILABLE$"):
        rig.app.followup(rig.record["id"], {"text": "later", "recipients": ["reviewer"]})


def test_successful_terminal_write_has_no_persistence_overlay(rig):
    rig.app._work(rig.record, rig.job)
    stored = rig.app.store.snapshot()
    rig.app.store.snapshot = lambda: {**stored, "automations": []}
    rig.app.config = None
    rig.app.csrf_token = "synthetic"
    rig.app.max_jobs = 1
    view = rig.app.state()["jobs"][0]
    assert view["status"] == "completed"
    assert "stored_status" not in view and "persistence_status" not in view
    assert view["can_followup"] is True
    assert rig.job.persistence_error is False


def test_post_and_terminal_write_failures_preserve_unknown_count(rig):
    rig.enqueue("first")
    rig.enqueue("remaining")
    writes = []

    def post(*a):
        raise RuntimeError("synthetic private post detail")

    def status(identity, value):
        writes.append(value)
        raise OSError("synthetic private persistence detail")

    rig.session.post_message = post
    rig.app.store.status = status
    rig.app._work(rig.record, rig.job)
    assert writes == ["failed"]
    assert rig.job.result == {
        "status": "failed", "passed": False, "error": "STATE_PERSISTENCE_UNKNOWN",
        "pending_message_count": 1, "message_delivery_unknown_count": 1,
    }
    assert list(rig.job.messages.queue) == [
        {"text": "remaining", "recipients": ["reviewer"]}]
    assert rig.job.inbox.closed and not rig.app.running
    with pytest.raises(QueueError, match="^JOB_NOT_RUNNING$"):
        rig.app.answer(rig.record["id"], {"id": "synthetic", "answer": "yes"})

