from __future__ import annotations

import json
import socket
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from mas.bus import Envelope, MessageBus, MessageKind


class BusTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(socket, "socket", side_effect=AssertionError("network forbidden")).start()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "events.jsonl"
        self.members = ("orchestrator", "alice", "bob", "charlie")
        self.bus = MessageBus(self.path, self.members)

    def message(self, **changes):
        values = {
            "sender": "alice", "recipients": ["orchestrator"],
            "kind": MessageKind.PROGRESS, "task_id": "t1", "payload": {"text": "working"},
        }
        values.update(changes)
        return Envelope(**values)

    def test_envelope_is_typed_utc_and_immutable(self):
        event = self.message(tokens=9, cost_ms=15)
        self.assertIs(event.kind, MessageKind.PROGRESS)
        self.assertTrue(event.id.startswith("msg_"))
        self.assertTrue(event.ts.endswith("Z"))
        self.assertEqual(datetime.fromisoformat(event.ts.replace("Z", "+00:00")).utcoffset().total_seconds(), 0)
        self.assertEqual(event.recipients, ("orchestrator",))
        with self.assertRaises(FrozenInstanceError):
            event.sender = "bob"
        with self.assertRaises(FrozenInstanceError):
            event._payload_json = "{}"
        with self.assertRaises(ValueError):
            self.message(kind="SECRET_CONTROL")

    def test_nested_payload_has_no_mutable_alias(self):
        original = {"files": [{"name": "one"}], "metadata": {"status": "new"}}
        recipients = ["orchestrator"]
        event = self.message(payload=original, recipients=recipients)
        original["files"][0]["name"] = "changed"
        original["metadata"]["status"] = "changed"
        recipients.append("bob")
        returned = event.payload
        returned["files"][0]["name"] = "also changed"
        returned["metadata"]["status"] = "also changed"
        self.assertEqual(event.payload, {"files": [{"name": "one"}], "metadata": {"status": "new"}})
        self.assertEqual(event.recipients, ("orchestrator",))
        self.bus.append(event)
        from_view = self.bus.view("orchestrator")[0].payload
        from_view["files"].clear()
        self.assertEqual(self.bus.view("alice")[0].payload["files"], [{"name": "one"}])

    def test_payload_serialization_is_canonical(self):
        first = self.message(payload={"z": [2, 1], "a": {"b": True}})
        second = self.message(payload={"a": {"b": True}, "z": [2, 1]})
        self.assertEqual(first._payload_json, second._payload_json)
        self.assertEqual(first._payload_json, '{"a":{"b":true},"z":[2,1]}')
        for invalid in ({"value": float("nan")}, {"value": object()}, ["not an object"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.message(payload=invalid)

    def test_per_agent_view_does_not_leak_unrelated_messages(self):
        first = self.bus.publish("alice", ["orchestrator"], MessageKind.BID, "t1", {"score": 1})
        second = self.bus.publish("bob", ["orchestrator"], MessageKind.QUESTION, "t2", {"private": "bob"})
        third = self.bus.publish("orchestrator", ["alice"], MessageKind.AWARD, "t1", {"winner": "alice"})
        self.assertEqual(self.bus.view("alice"), (first, third))
        self.assertEqual(self.bus.view("bob"), (second,))
        self.assertEqual(self.bus.view("charlie"), ())
        self.assertEqual(self.bus.view("orchestrator"), (first, second, third))
        with self.assertRaises(ValueError):
            self.bus.view("outsider")

    def test_broadcast_is_explicit_and_does_not_cross_buses(self):
        local = MessageBus(self.path, ("orchestrator", "alice", "bob"))
        event = local.broadcast("orchestrator", MessageKind.PROGRESS, "t1", {"summary": "ready"})
        self.assertEqual(event.recipients, ("alice", "bob"))
        self.assertNotIn("*", event.recipients)
        self.assertEqual(local.view("alice"), (event,))
        self.assertEqual(local.view("bob"), (event,))
        outsider_bus = MessageBus(Path(self.directory.name) / "other.jsonl", ("charlie", "dora"))
        self.assertEqual(outsider_bus.view("charlie"), ())
        with self.assertRaises(ValueError):
            local.view("charlie")

    def test_reopen_keeps_order_identity_and_append_only_bytes(self):
        first = self.bus.append(self.message())
        prefix = self.path.read_bytes()
        reopened = MessageBus(self.path, self.members)
        self.assertEqual(reopened.view("alice"), (first,))
        second = reopened.publish("alice", ["bob"], MessageKind.ARTIFACT, "t1", {"path": "answer.txt"})
        self.assertTrue(self.path.read_bytes().startswith(prefix))
        again = MessageBus(self.path, self.members)
        self.assertEqual(again.view("alice"), (first, second))
        records = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(records[0]["from"], "alice")
        self.assertEqual(records[0]["to"], ["orchestrator"])
        self.assertEqual(records[0]["type"], "PROGRESS")
        self.assertEqual(Envelope.from_record(records[0]), first)

    def test_rejects_unregistered_agents_and_wildcards(self):
        for changes in (
            {"sender": "outsider"}, {"recipients": ["outsider"]},
            {"recipients": ["*"]}, {"recipients": "bob"}, {"recipients": []},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.bus.append(self.message(**changes))
        self.assertFalse(self.path.exists())
        for members in (("*", "alice"), (), "alice", ("alice", "alice")):
            with self.subTest(members=members), self.assertRaises(ValueError):
                MessageBus(self.path, members)

    def test_duplicate_message_does_not_append(self):
        event = self.bus.append(self.message())
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.bus.append(event)
        reopened = MessageBus(self.path, self.members)
        with self.assertRaises(ValueError):
            reopened.append(event)
        self.assertEqual(self.path.read_bytes(), before)

    def test_corrupt_log_is_not_silently_discarded(self):
        self.path.write_text('{"broken":true}\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "line 1"):
            MessageBus(self.path, self.members)
        self.assertEqual(self.path.read_text(encoding="utf-8"), '{"broken":true}\n')

    def test_persisted_null_identity_cannot_be_regenerated(self):
        record = self.message().to_record()
        for field in ("id", "ts"):
            invalid = dict(record, **{field: None})
            with self.subTest(field=field), self.assertRaises(ValueError):
                Envelope.from_record(invalid)
        with self.assertRaises(ValueError):
            Envelope.from_record(dict(record, to="orchestrator"))

    def test_non_utc_timestamp_and_invalid_cost_are_rejected(self):
        for ts in ("2026-01-01T01:00:00", "2026-01-01T01:00:00+01:00", "invalid"):
            with self.subTest(ts=ts), self.assertRaises(ValueError):
                self.message(ts=ts)
        for changes in ({"tokens": -1}, {"tokens": True}, {"cost_ms": 1.5}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.message(**changes)

    def test_concurrent_append_has_one_complete_record_per_message(self):
        def publish(index):
            return self.bus.publish(
                "alice", ["orchestrator"], MessageKind.PROGRESS, "t1", {"index": index},
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            events = list(pool.map(publish, range(40)))
        reopened = MessageBus(self.path, self.members)
        recovered = reopened.view("alice")
        self.assertEqual(len(recovered), 40)
        self.assertEqual({event.id for event in recovered}, {event.id for event in events})
        self.assertEqual({event.payload["index"] for event in recovered}, set(range(40)))
        self.assertEqual(len(self.path.read_text(encoding="utf-8").splitlines()), 40)


if __name__ == "__main__":
    unittest.main()
