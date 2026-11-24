from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Mapping
from uuid import uuid4


class MessageKind(str, Enum):
    BID = "BID"
    AWARD = "AWARD"
    PROGRESS = "PROGRESS"
    QUESTION = "QUESTION"
    ANSWER = "ANSWER"
    ARTIFACT = "ARTIFACT"
    VERDICT = "VERDICT"


def _agent_id(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value != "*"


def _nonnegative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


@dataclass(frozen=True, init=False)
class Envelope:
    id: str
    ts: str
    sender: str
    recipients: tuple[str, ...]
    kind: MessageKind
    task_id: str
    tokens: int
    cost_ms: int
    _payload_json: str = field(repr=False)

    def __init__(
        self,
        sender: str,
        recipients: Iterable[str],
        kind: MessageKind | str,
        task_id: str,
        payload: Mapping[str, Any],
        tokens: int = 0,
        cost_ms: int = 0,
        *,
        id: str | None = None,
        ts: str | None = None,
    ) -> None:
        if isinstance(recipients, str):
            raise ValueError("recipients must be an explicit collection of agent IDs")
        recipient_tuple = tuple(recipients)
        if not _agent_id(sender) or not recipient_tuple or not all(
            _agent_id(recipient) for recipient in recipient_tuple
        ):
            raise ValueError("sender and recipients must be explicit agent IDs")
        if len(set(recipient_tuple)) != len(recipient_tuple):
            raise ValueError("duplicate recipients are not allowed")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id is required")
        if not _nonnegative_int(tokens) or not _nonnegative_int(cost_ms):
            raise ValueError("tokens and cost_ms must be nonnegative integers")
        if not isinstance(payload, Mapping):
            raise ValueError("payload must be a JSON object")
        try:
            payload_json = json.dumps(
                dict(payload), ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            )
        except (TypeError, ValueError):
            raise ValueError("payload must be a finite JSON object") from None
        if id is not None and (not isinstance(id, str) or not id.strip()):
            raise ValueError("message id must be a nonempty string")
        if ts is None:
            stamp = datetime.now(timezone.utc)
        else:
            try:
                stamp = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except (AttributeError, TypeError, ValueError):
                raise ValueError("message timestamp must be an ISO UTC timestamp") from None
            if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
                raise ValueError("message timestamp must be UTC")
        for name, value in (
            ("id", id if id is not None else "msg_" + uuid4().hex),
            ("ts", stamp.isoformat().replace("+00:00", "Z")),
            ("sender", sender),
            ("recipients", recipient_tuple),
            ("kind", MessageKind(kind)),
            ("task_id", task_id),
            ("tokens", tokens),
            ("cost_ms", cost_ms),
            ("_payload_json", payload_json),
        ):
            object.__setattr__(self, name, value)

    @property
    def payload(self) -> dict[str, Any]:
        # Store immutable canonical JSON in the log and decode a fresh copy on every read, preventing nested dict/list references from leaking.
        return json.loads(self._payload_json)

    def to_record(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "ts": self.ts,
            "from": self.sender,
            "to": list(self.recipients),
            "type": self.kind.value,
            "task_id": self.task_id,
            "payload": self.payload,
            "tokens": self.tokens,
            "cost_ms": self.cost_ms,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> Envelope:
        if not isinstance(record, Mapping) or set(record) != {
            "id", "ts", "from", "to", "type", "task_id", "payload", "tokens", "cost_ms",
        }:
            raise ValueError("invalid message record fields")
        if not isinstance(record["id"], str) or not isinstance(record["ts"], str):
            raise ValueError("persisted message identity and timestamp are required")
        if not isinstance(record["to"], list):
            raise ValueError("persisted message recipients must be a JSON array")
        return cls(
            sender=record["from"], recipients=record["to"], kind=record["type"],
            task_id=record["task_id"], payload=record["payload"],
            tokens=record["tokens"], cost_ms=record["cost_ms"],
            id=record["id"], ts=record["ts"],
        )


class MessageBus:
    """Single-process, single-instance multithreaded log; multiple instances must not read and write the same file concurrently."""

    def __init__(self, path: str | Path, members: Iterable[str]) -> None:
        if isinstance(members, str):
            raise ValueError("members must be an explicit collection of agent IDs")
        member_tuple = tuple(members)
        if not member_tuple or not all(_agent_id(member) for member in member_tuple):
            raise ValueError("bus members must be explicit agent IDs")
        if len(set(member_tuple)) != len(member_tuple):
            raise ValueError("duplicate bus members are not allowed")
        self.path = Path(path)
        self.members = member_tuple
        self._member_set = frozenset(member_tuple)
        self._lock = threading.Lock()
        self._events: list[Envelope] = []
        self._ids: set[str] = set()
        if self.path.is_file():
            with self.path.open("r", encoding="utf-8") as log:
                for line_number, line in enumerate(log, 1):
                    try:
                        event = Envelope.from_record(json.loads(line))
                        self._validate(event)
                    except (TypeError, ValueError):
                        raise ValueError(f"invalid bus log record at line {line_number}") from None
                    self._events.append(event)
                    self._ids.add(event.id)

    def _validate(self, event: Envelope) -> None:
        if not isinstance(event, Envelope):
            raise ValueError("bus accepts only typed message envelopes")
        if event.sender not in self._member_set or not set(event.recipients) <= self._member_set:
            raise ValueError("message contains an agent outside the bus membership")
        if event.id in self._ids:
            raise ValueError("duplicate message id")

    def append(self, event: Envelope) -> Envelope:
        with self._lock:
            self._validate(event)
            record = json.dumps(
                event.to_record(), ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            )
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8", newline="\n") as log:
                log.write(record + "\n")
                log.flush()
                os.fsync(log.fileno())
            self._events.append(event)
            self._ids.add(event.id)
            return event

    def publish(
        self,
        sender: str,
        recipients: Iterable[str],
        kind: MessageKind | str,
        task_id: str,
        payload: Mapping[str, Any],
        tokens: int = 0,
        cost_ms: int = 0,
    ) -> Envelope:
        return self.append(Envelope(sender, recipients, kind, task_id, payload, tokens, cost_ms))

    def broadcast(
        self,
        sender: str,
        kind: MessageKind | str,
        task_id: str,
        payload: Mapping[str, Any],
        tokens: int = 0,
        cost_ms: int = 0,
    ) -> Envelope:
        recipients = tuple(member for member in self.members if member != sender)
        return self.publish(sender, recipients, kind, task_id, payload, tokens, cost_ms)

    def view(self, agent_id: str) -> tuple[Envelope, ...]:
        if agent_id not in self._member_set:
            raise ValueError("agent is not a member of this bus")
        with self._lock:
            return tuple(
                event for event in self._events
                if event.sender == agent_id or agent_id in event.recipients
            )
