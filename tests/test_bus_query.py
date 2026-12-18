from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor

import pytest

from mas.bus import MessageBus, MessageKind


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("network forbidden")

    monkeypatch.setattr(socket, "socket", denied)


def test_indexed_view_matches_self_send_and_reopen(tmp_path):
    path = tmp_path / "bus.jsonl"
    members = ("orchestrator", "alice", "bob")
    bus = MessageBus(path, members)
    e1 = bus.publish("alice", ["alice", "orchestrator"], MessageKind.PROGRESS, "t1", {"step": 1})
    e2 = bus.publish("bob", ["orchestrator"], MessageKind.BID, "t1", {"score": 2})
    assert bus.view("alice") == (e1,)
    assert bus.view("bob") == (e2,)
    assert bus.view("orchestrator") == (e1, e2)

    reopened = MessageBus(path, members)
    assert reopened.view("alice") == (e1,)
    assert reopened.view("bob") == (e2,)
    assert reopened.view("orchestrator") == (e1, e2)


def test_query_filters_by_kind_task_since_and_limit(tmp_path):
    bus = MessageBus(tmp_path / "bus.jsonl", ("orchestrator", "alice", "bob"))
    e1 = bus.publish("alice", ["orchestrator"], MessageKind.BID, "t1", {"n": 1})
    e2 = bus.publish("orchestrator", ["alice"], MessageKind.AWARD, "t1", {"n": 2})
    e3 = bus.publish("alice", ["orchestrator"], MessageKind.PROGRESS, "t2", {"n": 3})
    e4 = bus.publish("bob", ["orchestrator"], MessageKind.PROGRESS, "t2", {"n": 4})
    e5 = bus.publish("alice", ["orchestrator"], MessageKind.ARTIFACT, "t2", {"n": 5})

    assert bus.query("alice", kind=MessageKind.BID) == (e1,)
    assert bus.query("alice", kind="AWARD") == (e2,)
    assert bus.query("alice", task_id="t2") == (e3, e5)
    assert bus.query("orchestrator", task_id="t2", kind="PROGRESS") == (e3, e4)
    assert bus.query("alice", since_id=e1.id) == (e2, e3, e5)
    assert bus.query("alice", since_id=e1.id, limit=2) == (e2, e3)
    assert bus.query("alice", since_id=e5.id) == ()
    assert bus.query("alice", limit=0) == ()


def test_query_rejects_invalid_inputs_and_invisible_since_id(tmp_path):
    bus = MessageBus(tmp_path / "bus.jsonl", ("orchestrator", "alice", "bob"))
    bob_only = bus.publish("bob", ["orchestrator"], MessageKind.PROGRESS, "t1", {"n": 1})

    with pytest.raises(ValueError):
        bus.query("outsider")
    with pytest.raises(ValueError):
        bus.query("alice", kind="UNKNOWN")
    with pytest.raises(ValueError):
        bus.query("alice", task_id=" ")
    with pytest.raises(ValueError):
        bus.query("alice", since_id="")
    with pytest.raises(ValueError):
        bus.query("alice", limit=-1)
    with pytest.raises(ValueError):
        bus.query("alice", limit=True)
    # alice cannot probe bob's private message ID via since_id
    with pytest.raises(ValueError):
        bus.query("alice", since_id=bob_only.id)


def test_summary_aggregates_counts_tokens_and_cost(tmp_path):
    bus = MessageBus(tmp_path / "bus.jsonl", ("orchestrator", "alice", "bob"))
    assert bus.summary() == {
        "total_messages": 0,
        "total_tokens": 0,
        "total_cost_ms": 0,
        "by_kind": {},
        "by_sender": {},
    }
    bus.publish("alice", ["orchestrator"], MessageKind.BID, "t1", {}, tokens=12, cost_ms=30)
    bus.publish("bob", ["orchestrator"], MessageKind.BID, "t1", {}, tokens=8, cost_ms=20)
    bus.publish("orchestrator", ["alice"], MessageKind.AWARD, "t1", {}, tokens=5, cost_ms=10)
    summary = bus.summary()
    assert summary == {
        "total_messages": 3,
        "total_tokens": 25,
        "total_cost_ms": 60,
        "by_kind": {"BID": 2, "AWARD": 1},
        "by_sender": {"alice": 1, "bob": 1, "orchestrator": 1},
    }


def test_concurrent_append_and_indexed_query(tmp_path):
    bus = MessageBus(tmp_path / "bus.jsonl", ("orchestrator", "alice", "bob"))

    def worker(i: int):
        sender = "alice" if i % 2 == 0 else "bob"
        bus.publish(sender, ["orchestrator"], MessageKind.PROGRESS, f"t{i % 3}", {"i": i},
                    tokens=1, cost_ms=2)
        return len(bus.query(sender, kind=MessageKind.PROGRESS))

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(worker, range(24)))

    assert len(bus.view("orchestrator")) == 24
    assert len(bus.view("alice")) == 12
    assert len(bus.view("bob")) == 12
    assert bus.summary()["total_messages"] == 24
    assert bus.summary()["total_tokens"] == 24
