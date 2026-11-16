"""Opt-in verification-aware repair. Fixed fake traces are plumbing tests only.

These tests do not measure model accuracy. They assert that (a) the default
``plain`` feedback is byte-for-byte reproducible, (b) the structured feedback
never exposes expected predicate values, and (c) the stagnation switch aborts
before spending another model call. Any claim about live pass rates belongs to
a separate authorized experiment under matched budgets.
"""
from __future__ import annotations

import copy
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

from mas.agent import _write_fingerprint, run_agent
from mas.llm import Budget, FakeLLM, Reply, ToolCall
from mas.tools.fs import FileTools

TEST_TEMP = Path(__file__).resolve().parents[1] / "runs" / "phase2-test-temp"
HIDDEN = ("verified-output", "hidden-fixture", "private expected answer", '"text"')


def write(call_id, content="verified-output", path="result.txt"):
    return Reply(None, (ToolCall(call_id, "fs_write", json.dumps(
        {"path": path, "content": content}, ensure_ascii=False)),), 11, 7)


class AgentFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(socket, "create_connection",
                     side_effect=AssertionError("network forbidden")).start()
        patch.object(socket.socket, "connect",
                     side_effect=AssertionError("network forbidden")).start()
        TEST_TEMP.mkdir(parents=True, exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix="feedback-", dir=TEST_TEMP))
        self.tools = FileTools(self.root)
        self.verifications = 0

    def verifier(self):
        self.verifications += 1
        output = self.tools.read("result.txt")
        return [{"kind": "file_contains", "path": "result.txt", "text": "verified-output",
                 "passed": output.ok and "verified-output" in output.stdout,
                 "reason": "private expected answer is verified-output",
                 "fixture": "hidden-fixture"}]

    def run_script(self, replies, **options):
        self.llm = FakeLLM(replies)
        return run_agent("Create the requested output from input files.", "result.txt", [],
                         self.llm, self.tools, Budget(10, 2_000_000, 60), self.verifier,
                         **options)

    def feedback_messages(self, result):
        return [json.loads(item["content"]) for item in result["transcript"]
                if item["role"] == "user" and item["content"].startswith('{"verification"')]

    def test_plain_feedback_payload_matches_recorded_baseline(self):
        result = self.run_script([Reply("Done."), Reply("Still done.")])
        messages = self.feedback_messages(result)
        self.assertEqual(len(messages), 1)
        # The exact payload recorded by the first live baseline: no extra keys.
        self.assertEqual(set(messages[0]), {"verification", "reason", "checks"})
        self.assertEqual(messages[0]["checks"], [{
            "kind": "file_contains", "path": "result.txt", "reason": "predicate_miss",
        }])
        raw = next(item["content"] for item in result["transcript"]
                   if item["role"] == "user" and item["content"].startswith('{"verification"'))
        self.assertEqual(raw, json.dumps(
            {"verification": "failed", "reason": "repair_required",
             "checks": [{"kind": "file_contains", "path": "result.txt",
                         "reason": "predicate_miss"}]},
            ensure_ascii=False,
        ))
        self.assertEqual(result["feedback_mode"], "plain")
        self.assertEqual(result["stall_limit"], 0)
        self.assertFalse(result["passed"])

    def test_structured_feedback_is_informative_and_never_leaks(self):
        result = self.run_script([write("w1", "wrong"), write("w2", "still wrong")],
                                 feedback_mode="structured", max_repairs=0, max_turns=2)
        self.assertFalse(result["passed"])
        messages = self.feedback_messages(result)
        self.assertEqual(len(messages), 2)
        request_text = json.dumps(self.llm.requests, ensure_ascii=False)
        public_text = json.dumps(result["transcript"], ensure_ascii=False)
        for hidden in HIDDEN:
            self.assertNotIn(hidden, request_text)
            self.assertNotIn(hidden, public_text)
        for message in messages:
            self.assertEqual(set(message),
                             {"verification", "reason", "checks", "diagnostics", "guidance"})
            self.assertEqual(message["checks"], [{
                "kind": "file_contains", "path": "result.txt", "reason": "predicate_miss",
            }])
            info = message["diagnostics"]
            self.assertEqual(set(info), {
                "failed_checks", "total_checks", "failed_kinds", "artifact_state",
                "repeated_write", "unchanged_failures", "remaining_calls", "remaining_turns",
            })
            self.assertEqual(info["failed_checks"], 1)
            self.assertEqual(info["total_checks"], 1)
            self.assertEqual(info["failed_kinds"], ["file_contains"])
            # This minimal verifier has no artifact_nonempty predicate, so the
            # agent must report "unknown" rather than peek at file contents.
            self.assertEqual(info["artifact_state"], "unknown")
            self.assertIsInstance(message["guidance"], str)
        self.assertIn("剩余模型调用", messages[0]["guidance"])
        self.assertEqual(result["feedback_mode"], "structured")

    def test_artifact_state_uses_only_sanitized_predicate_kinds(self):
        def grader():
            output = self.tools.read("result.txt")
            nonempty = output.ok and bool(output.stdout.strip())
            return [
                {"kind": "artifact_nonempty", "path": "result.txt", "passed": nonempty,
                 "text": "verified-output", "fixture": "hidden-fixture"},
                {"kind": "file_contains", "path": "result.txt", "passed": False,
                 "text": "verified-output", "fixture": "hidden-fixture"},
            ]

        llm = FakeLLM([write("w1", "some content")])
        present = run_agent("Create result.", "result.txt", [], llm, self.tools,
                            Budget(10, 2_000_000, 60), grader,
                            feedback_mode="structured", max_turns=1)
        info = present["diagnostics"]
        self.assertEqual(info["artifact_state"], "present")
        self.assertEqual(info["failed_checks"], 1)
        self.assertEqual(info["failed_kinds"], ["file_contains"])
        for hidden in HIDDEN:
            self.assertNotIn(hidden, json.dumps(llm.requests, ensure_ascii=False))

    def test_empty_artifact_is_reported_without_expected_values(self):
        def grader():
            return [{"kind": "artifact_nonempty", "path": "result.txt", "passed": False,
                     "text": "verified-output", "fixture": "hidden-fixture"}]

        llm = FakeLLM([write("w1", "   ")])
        empty = run_agent("Create result.", "result.txt", [], llm, self.tools,
                          Budget(10, 2_000_000, 60), grader,
                          feedback_mode="structured", max_turns=1)
        self.assertEqual(empty["diagnostics"]["artifact_state"], "empty_or_missing")
        self.assertIn("先用 fs_write", self.feedback_messages(empty)[0]["guidance"])
        for hidden in HIDDEN:
            self.assertNotIn(hidden, json.dumps(llm.requests, ensure_ascii=False))

    def test_structured_feedback_never_includes_expected_answer_in_guidance(self):
        result = self.run_script([write("w1", "wrong")],
                                 feedback_mode="structured", max_repairs=0, max_turns=1)
        guidance = self.feedback_messages(result)[0]["guidance"]
        for hidden in HIDDEN:
            self.assertNotIn(hidden, guidance)
        self.assertIn("逐条核对", guidance)

    def test_repeated_write_is_detected_without_exposing_content(self):
        result = self.run_script([write("w1", "same"), write("w2", "same")],
                                 feedback_mode="structured", max_repairs=0, max_turns=2)
        self.assertEqual(result["repeated_writes"], 1)
        self.assertEqual(self.feedback_messages(result)[1]["diagnostics"]["repeated_write"],
                         True)
        self.assertNotIn("same", json.dumps(result["diagnostics"], ensure_ascii=False))
        self.assertNotIn("same", result["transcript"][-1]["content"])

    def test_plain_text_turn_does_not_erase_previous_write_digest(self):
        result = self.run_script(
            [write("w1", "same"), Reply("Done."), write("w3", "same")],
            feedback_mode="structured", max_turns=3)
        self.assertEqual(result["repeated_writes"], 1)

    def test_stagnation_abort_saves_model_calls(self):
        # All writes fail the same single check; the failure set never changes.
        # Plain mode spends the whole script; the switch aborts one call earlier.
        replies = [write("w1", "a"), write("w2", "b"), write("w3", "c")]
        plain = self.run_script(copy.deepcopy(replies), max_repairs=0, max_turns=3)
        stalled = self.run_script(copy.deepcopy(replies), max_repairs=0, max_turns=3,
                                  stall_limit=1)
        self.assertEqual(plain["failure_class"], "turn_limit")
        self.assertEqual(stalled["failure_class"], "stalled")
        self.assertLess(stalled["calls"], plain["calls"])
        self.assertEqual(stalled["calls"], 2)
        self.assertTrue(stalled["usage_complete"])
        self.assertEqual(stalled["stall_events"], 1)
        self.assertFalse(stalled["crashed"])

    def test_stall_limit_disabled_by_default_preserves_turn_limit(self):
        result = self.run_script([write("w1", "a"), write("w2", "b")],
                                 max_repairs=0, max_turns=2)
        self.assertEqual(result["failure_class"], "turn_limit")
        self.assertEqual(result["calls"], 2)

    def test_progress_restores_verification_progress_and_does_not_stall(self):
        # First write fails, second passes: only one failed verification, so a
        # stagnation abort must never fire.
        result = self.run_script([write("w1", "wrong"), write("w2", "verified-output")],
                                 max_repairs=0, stall_limit=1)
        self.assertTrue(result["passed"])
        self.assertIsNone(result["failure_class"])
        self.assertEqual(result["stall_events"], 0)

    def test_diagnostics_are_records_not_model_answers(self):
        result = self.run_script([write("w1", "wrong")],
                                 feedback_mode="structured", max_repairs=0, max_turns=1)
        info = result["diagnostics"]
        self.assertEqual(info["failed_checks"], 1)
        self.assertLess(info["remaining_calls"], 10)
        self.assertEqual(sorted(info), sorted(self.feedback_messages(result)[0]["diagnostics"]))

    def test_invalid_feedback_mode_or_stall_limit_raises_before_any_call(self):
        for options in ({"feedback_mode": "leaky"}, {"feedback_mode": None},
                        {"feedback_mode": ["plain"]}, {"stall_limit": -1},
                        {"stall_limit": 9}, {"stall_limit": True}, {"stall_limit": 1.0},
                        {"stall_limit": "2"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.run_script([write("w1", "wrong")], **options)
        self.assertEqual(self.tools.read("result.txt").ok, False)

    def test_fingerprint_is_short_one_way_and_argument_shape_safe(self):
        digest = _write_fingerprint('{"path":"result.txt","content":"secret-content"}')
        self.assertIsInstance(digest, str)
        self.assertEqual(len(digest), 16)
        self.assertNotIn("secret-content", digest)
        for broken in ('{"path":', "[]", '{"path":"a","content":NaN}', "not json",
                       '{"path":"a","content":12}'):
            self.assertIsNone(_write_fingerprint(broken))

    def test_snapshot_carries_stagnation_telemetry(self):
        snapshots = []
        self.run_script([write("w1", "wrong")], feedback_mode="structured",
                        max_repairs=0, max_turns=1, progress=snapshots.append)
        last = snapshots[-1]
        self.assertEqual(last["feedback_mode"], "structured")
        self.assertIn("repeated_writes", last)
        self.assertIn("stall_events", last)
        saved = copy.deepcopy(snapshots[0])
        snapshots.append({"event": "changed"})
        self.assertEqual(snapshots[0], saved)


def test_runner_exposes_ablation_configuration(tmp_path):
    from bench.runner import run

    root = Path(__file__).resolve().parents[1]
    tasks = root / "bench/tasks/development"
    fixture = root / "bench/fixtures/development.json"
    report = run(tasks, tmp_path / "structured.json", backend="fake", fixture=fixture,
                 feedback_mode="structured", stall_limit=2)
    assert report["status"] == "completed"
    assert report["budget"]["feedback_mode"] == "structured"
    assert report["budget"]["stall_limit"] == 2
    assert report["aggregate"]["passed_tasks"] == 15
    assert report["aggregate"]["Turns"] == 36
    # The scripted patch tasks (05, 14, 15) each contain one plain-text "done"
    # turn with an unchanged failed-check set. Telemetry records 3 stall events,
    # but limit 2 does not abort, so the replay is unchanged. This is a
    # detector, not a fix.
    assert report["aggregate"]["StallEvents"] == 3
    assert report["aggregate"]["StalledTasks"] == 0
    assert all(row["feedback_mode"] == "structured" for row in report["tasks"])


def test_runner_default_configuration_matches_recorded_replay(tmp_path):
    from bench.runner import run

    root = Path(__file__).resolve().parents[1]
    report = run(root / "bench/tasks/development", tmp_path / "plain.json",
                 backend="fake", fixture=root / "bench/fixtures/development.json")
    assert report["status"] == "completed"
    assert report["budget"] == {
        "max_turns": 8, "max_calls": 8, "max_tokens": 32000,
        "max_repairs": 1, "max_output_tokens": 1024,
        "feedback_mode": "plain", "stall_limit": 0,
        "multi_agent": False,
    }
    assert report["aggregate"]["Turns"] == 36
    assert report["aggregate"]["Tokens"] == 4320
    # Passive telemetry also runs in plain mode; it changes no transcript or
    # termination decision, so the recorded baseline remains reproducible.
    assert report["aggregate"]["StallEvents"] == 3
    assert report["aggregate"]["RepeatedWrites"] == 0
    assert report["aggregate"]["StalledTasks"] == 0


@pytest.mark.parametrize("options", [
    {"feedback_mode": "structured", "stall_limit": 9},
    {"feedback_mode": "structured", "stall_limit": -1},
    {"feedback_mode": "unknown"},
    {"feedback_mode": "structured", "stall_limit": True},
])
def test_runner_rejects_invalid_ablation_configuration(tmp_path, options):
    from bench.runner import run

    report = run(Path(__file__).resolve().parents[1] / "bench/tasks/development",
                 tmp_path / "invalid.json", backend="fake",
                 fixture=Path(__file__).resolve().parents[1]
                 / "bench/fixtures/development.json", **options)
    assert report["status"] == "aborted"
    assert report["errors"]
    assert (tmp_path / "invalid.json").is_file()
