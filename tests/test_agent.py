from __future__ import annotations

import copy
import json
import socket
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from mas.agent import DEFAULT_PROMPT, run_agent
from mas.llm import Budget, FakeLLM, LLMError, Reply, ToolCall
from mas.tools.fs import FS_TOOL_SCHEMAS, FileTools, ToolResult

TEST_TEMP = Path(__file__).resolve().parents[1] / "runs" / "phase2-test-temp"


def call(call_id="write_1", name="fs_write", **arguments):
    return ToolCall(call_id, name, json.dumps(arguments))


class ObservedTools(FileTools):
    def __init__(self, root):
        super().__init__(root)
        self.executed = []

    def call(self, name, arguments):
        self.executed.append((name, arguments))
        return super().call(name, arguments)


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden")).start()
        patch.object(socket.socket, "connect", side_effect=AssertionError("network forbidden")).start()
        # A fresh CI checkout has no runs/ directory; tests create their own.
        TEST_TEMP.mkdir(parents=True, exist_ok=True)
        if not TEST_TEMP.is_dir():
            raise AssertionError("dedicated test directory must exist")
        # Create only a project-specific directory; do not trigger system temporary-directory scanning or cleanup.
        self.root = Path(tempfile.mkdtemp(prefix="agent-", dir=TEST_TEMP))
        self.tools = ObservedTools(self.root)
        self.budget = Budget(10, 2_000_000, 60)
        self.verifications = 0

    def verifier(self):
        self.verifications += 1
        output = self.tools.read("result.txt")
        return [{"kind": "file_contains", "path": "result.txt", "text": "verified-output",
                 "passed": output.ok and "verified-output" in output.stdout,
                 "reason": "private expected answer is verified-output", "fixture": "hidden-fixture"}]

    def run_script(self, replies, **options):
        self.llm = FakeLLM(replies)
        return run_agent("Create the requested output from input files.", "result.txt", [],
                         self.llm, self.tools, self.budget, self.verifier, **options)

    def write(self, call_id="write_1", content="verified-output"):
        return Reply(None, (call(call_id, path="result.txt", content=content),), 11, 7)

    def test_direct_write_passes_without_extra_final_llm_call(self):
        progress = []
        result = self.run_script([self.write()], progress=progress.append)
        self.assertTrue(result["passed"])
        self.assertIsNone(result["failure_class"])
        self.assertFalse(result["crashed"])
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 18)
        self.assertEqual((result["prompt_tokens"], result["completion_tokens"]), (11, 7))
        self.assertEqual(result["known_tokens"], 18)
        self.assertTrue(result["usage_complete"])
        self.assertEqual(self.verifications, 1)
        self.assertEqual(len(self.llm.requests), 1)
        self.assertEqual(result["transcript"][-1]["role"], "tool")
        self.assertTrue(progress[-1]["passed"])
        self.assertEqual(self.root.joinpath("result.txt").read_text(), "verified-output")

    def test_native_roundtrip_observes_read_output_before_write(self):
        self.root.joinpath("input.txt").write_text("source-fact", encoding="utf-8")
        read = Reply(None, (call("read_1", "fs_read", path="input.txt"),), 3, 2)
        self.llm = FakeLLM([read, self.write()])
        result = run_agent("Read input and create result.", "result.txt", ["input.txt"],
                           self.llm, self.tools, self.budget, self.verifier)
        self.assertTrue(result["passed"])
        self.assertEqual(result["calls"], 2)
        self.assertEqual(result["tokens"], 23)
        request = self.llm.requests[1]
        self.assertEqual(request["tools"], FS_TOOL_SCHEMAS)
        assistant = request["messages"][2]
        self.assertEqual(assistant["role"], "assistant")
        self.assertEqual(assistant["tool_calls"], [{
            "id": "read_1", "type": "function", "function": {
                "name": "fs_read", "arguments": '{"path": "input.txt"}',
            },
        }])
        observation = request["messages"][3]
        self.assertEqual(observation["role"], "tool")
        self.assertEqual(observation["tool_call_id"], "read_1")
        self.assertEqual(json.loads(observation["content"])["stdout"], "source-fact")
        self.assertEqual(self.verifications, 2)

    def test_batch_is_verified_once_after_all_tool_calls(self):
        self.root.joinpath("input.txt").write_text("source", encoding="utf-8")
        batch = Reply(None, (
            call("read", "fs_read", path="input.txt"),
            call("write", path="result.txt", content="verified-output"),
        ))
        result = self.run_script([batch])
        self.assertTrue(result["passed"])
        self.assertEqual(self.verifications, 1)
        self.assertEqual(len(self.tools.executed), 2)
        tool_messages = [item for item in result["transcript"] if item["role"] == "tool"]
        self.assertEqual([item["tool_call_id"] for item in tool_messages], ["read", "write"])

    def test_self_report_does_not_pass_and_only_one_repair_is_requested(self):
        result = self.run_script([Reply("Done.", (), 3, 2), Reply("All checks passed.", (), 3, 2)])
        self.assertFalse(result["passed"])
        self.assertEqual(result["failure_class"], "predicate_miss")
        self.assertEqual(result["calls"], 2)
        self.assertEqual(result["repairs"], 1)
        self.assertFalse(self.root.joinpath("result.txt").exists())
        self.assertEqual(self.verifications, 2)
        self.assertEqual(len(self.llm.requests), 2)

    def test_no_repair_cap_prevents_second_call(self):
        result = self.run_script([Reply("done"), self.write()], max_repairs=0)
        self.assertFalse(result["passed"])
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["repairs"], 0)

    def test_verifier_details_never_leak_to_model_or_public_transcript(self):
        result = self.run_script([Reply("Done."), Reply("Still done.")])
        request_text = json.dumps(self.llm.requests)
        for hidden in ("verified-output", "hidden-fixture", "private expected answer", '"text"'):
            self.assertNotIn(hidden, request_text)
            self.assertNotIn(hidden, json.dumps(result["transcript"]))
        self.assertIsInstance(DEFAULT_PROMPT, str)
        self.assertEqual(json.loads(self.llm.requests[0]["messages"][1]["content"]), {
            "goal": "Create the requested output from input files.",
            "artifact": "result.txt", "inputs": [],
        })
        repair = json.loads(self.llm.requests[1]["messages"][-1]["content"])
        self.assertEqual(repair["checks"], [{
            "kind": "file_contains", "path": "result.txt", "reason": "predicate_miss",
        }])

    def test_bad_tool_arguments_are_feedback_and_next_turn_can_recover(self):
        bad = Reply(None, (ToolCall("bad", "fs_write", '{"path":12,"content":"wrong"}'),))
        result = self.run_script([bad, self.write()])
        self.assertTrue(result["passed"])
        self.assertEqual(len(self.tools.executed), 1)
        self.assertEqual(result["repairs"], 0)
        tool_events = [event for event in result["trace"] if event["event"] == "tool"]
        self.assertFalse(tool_events[0]["ok"])
        self.assertIn("INVALID_ARGUMENTS", tool_events[0]["stderr"])
        self.assertTrue(tool_events[1]["ok"])
        message = self.llm.requests[1]["messages"][3]
        self.assertFalse(json.loads(message["content"])["ok"])

    def test_unknown_tool_is_not_dispatched_and_error_can_be_repaired(self):
        unknown = Reply(None, (ToolCall("shell", "shell_exec", '{"command":"unused"}'),))
        result = self.run_script([unknown, self.write()])
        self.assertTrue(result["passed"])
        self.assertEqual([name for name, _ in self.tools.executed], ["fs_write"])
        self.assertIn("UNKNOWN_TOOL", result["trace"][1]["stderr"])

    def test_invalid_json_and_duplicate_keys_are_not_dispatched(self):
        for arguments in ('{"path":', '{"path":"result.txt","path":"other.txt","content":"x"}',
                          '[]', '{"path":"result.txt","content":NaN}'):
            with self.subTest(arguments=arguments):
                self.tools.executed.clear()
                self.budget = Budget(2, 2_000_000, 60)
                bad = Reply(None, (ToolCall("bad", "fs_write", arguments),))
                result = self.run_script([bad], max_turns=1)
                self.assertFalse(result["passed"])
                self.assertEqual(self.tools.executed, [])
                self.assertFalse(self.root.joinpath("result.txt").exists())

    def test_file_tool_failure_is_data_not_an_abort(self):
        missing = Reply(None, (call("missing", "fs_read", path="missing.txt"),))
        result = self.run_script([missing, self.write()])
        self.assertTrue(result["passed"])
        self.assertEqual(len(self.tools.executed), 2)
        self.assertIn("NOT_FOUND", result["trace"][1]["stderr"])

    def test_duplicate_ids_within_batch_reject_all_side_effects(self):
        batch = Reply(None, (
            call("same", path="result.txt", content="verified-output"),
            call("same", path="other.txt", content="other"),
        ))
        result = self.run_script([batch])
        self.assertEqual(result["failure_class"], "duplicate_tool_call")
        self.assertEqual(self.tools.executed, [])
        self.assertFalse(self.root.joinpath("result.txt").exists())

    def test_duplicate_id_across_turns_is_rejected(self):
        read = Reply(None, (call("same", "fs_list", path="."),))
        result = self.run_script([read, self.write("same")])
        self.assertEqual(result["failure_class"], "duplicate_tool_call")
        self.assertEqual(result["calls"], 2)
        self.assertEqual(len(self.tools.executed), 1)
        self.assertFalse(self.root.joinpath("result.txt").exists())

    def test_tool_cap_rejects_entire_batch_even_if_first_write_would_pass(self):
        batch = Reply(None, (
            call("first", path="result.txt", content="verified-output"),
            call("second", "fs_list", path="."),
        ))
        result = self.run_script([batch], max_tools_per_turn=1)
        self.assertEqual(result["failure_class"], "tool_limit")
        self.assertEqual(self.tools.executed, [])
        self.assertFalse(self.root.joinpath("result.txt").exists())
        self.assertEqual(self.verifications, 0)

    def test_zero_tool_cap_allows_plain_replies_but_not_tools(self):
        result = self.run_script([self.write()], max_tools_per_turn=0)
        self.assertEqual(result["failure_class"], "tool_limit")
        self.assertEqual(self.tools.executed, [])

    def test_turn_cap_stops_without_extra_model_request(self):
        read = Reply(None, (call("list", "fs_list", path="."),), 3, 2)
        result = self.run_script([read, self.write()], max_turns=1)
        self.assertEqual(result["failure_class"], "turn_limit")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 5)

    def test_zero_turn_cap_makes_no_model_or_tool_calls(self):
        result = self.run_script([self.write()], max_turns=0)
        self.assertEqual(result["failure_class"], "turn_limit")
        self.assertEqual(result["calls"], 0)
        self.assertEqual(self.tools.executed, [])

    def test_repair_shares_call_budget_and_does_not_reset_usage(self):
        self.budget = Budget(1, 2_000_000, 60)
        result = self.run_script([Reply("Done.", (), 3, 2), self.write()])
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["repairs"], 1)
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 5)
        self.assertEqual(len(self.llm.requests), 1)
        self.assertFalse(self.root.joinpath("result.txt").exists())

    def test_repair_does_not_reset_token_budget(self):
        self.budget = Budget(2, 12_000, 60)
        result = self.run_script([Reply("Done.", (), 10_000, 10), self.write()])
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 10_010)
        self.assertEqual(result["known_tokens"], 10_010)
        self.assertEqual(result["repairs"], 1)
        self.assertEqual(len(self.llm.requests), 1)

    def test_repair_can_write_using_same_budget(self):
        result = self.run_script([Reply("Done.", (), 3, 2), self.write()])
        self.assertTrue(result["passed"])
        self.assertEqual(result["repairs"], 1)
        self.assertEqual(result["calls"], 2)
        self.assertEqual(result["tokens"], self.budget.total_tokens)
        self.assertEqual(result["tokens"], 23)

    def test_verifier_exception_is_sanitized_and_preserves_tool_trace(self):
        def broken():
            raise RuntimeError("private verifier fixture and secret")

        llm = FakeLLM([self.write()])
        result = run_agent("Create result.", "result.txt", [], llm, self.tools,
                           self.budget, broken)
        self.assertFalse(result["passed"])
        self.assertEqual(result["failure_class"], "verifier_error")
        self.assertFalse(result["crashed"])
        self.assertEqual(result["error_type"], "RuntimeError")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 18)
        self.assertTrue(result["trace"][1]["ok"])
        self.assertNotIn("private verifier", json.dumps(result))
        self.assertNotIn("secret", json.dumps(result))

    def test_empty_checks_and_non_boolean_passed_never_pass(self):
        for checks in ([], [{"passed": 1}], [{"passed": "true"}], [{"passed": False}],
                       [{"passed": True}, {"passed": 1}], [{"kind": [], "path": [], "passed": False}]):
            with self.subTest(checks=checks):
                budget = Budget(1, 2_000_000, 60)
                result = run_agent("Create result.", "result.txt", [], FakeLLM([Reply("done")]),
                                   self.tools, budget, lambda checks=checks: checks, max_repairs=0)
                self.assertFalse(result["passed"])
                self.assertEqual(result["failure_class"], "predicate_miss")

    def test_invalid_verifier_shape_has_finite_failure(self):
        for checks in (None, {}, [None], [{"passed": True}] * 65):
            with self.subTest(checks=checks):
                result = run_agent("Create result.", "result.txt", [], FakeLLM([Reply("done")]),
                                   self.tools, Budget(1, 2_000_000, 60), lambda checks=checks: checks)
                self.assertEqual(result["failure_class"], "verifier_error")
                self.assertFalse(result["crashed"])

    def test_failed_llm_attempt_retains_call_and_conservative_token_ledger(self):
        progress = []
        result = self.run_script([LLMError("secret transport detail")], max_output_tokens=23,
                                 progress=progress.append)
        self.assertEqual(result["failure_class"], "llm_error")
        self.assertEqual(result["calls"], 1)
        self.assertGreater(result["prompt_tokens"], 0)
        self.assertEqual(result["completion_tokens"], 23)
        self.assertEqual(result["tokens"], self.budget.total_tokens)
        self.assertFalse(result["crashed"])
        self.assertFalse(result["trace"][0]["ok"])
        self.assertNotIn("secret transport detail", json.dumps(result))
        self.assertTrue(progress[-1]["usage_complete"])
        self.assertFalse(progress[-1]["in_flight"])
        self.assertEqual(progress[-1]["calls"], 1)

    def test_reported_usage_overrun_is_recorded_even_when_reply_is_lost(self):
        self.budget = Budget(1, 10_000, 60)
        result = self.run_script([Reply("late usage", (), 10_000, 5)])
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 10_005)
        self.assertEqual(result["known_tokens"], 10_005)
        self.assertFalse(result["trace"][0]["ok"])

    def test_budget_preflight_makes_no_call_when_prompt_cannot_fit(self):
        self.budget = Budget(1, 10, 60)
        result = self.run_script([self.write()])
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["calls"], 0)
        self.assertEqual(result["tokens"], 0)
        self.assertEqual(self.llm.requests, [])

    def test_deadline_before_call_prevents_model_and_tool_execution(self):
        self.budget = Budget(2, 2_000_000, 0)
        result = self.run_script([self.write()])
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["calls"], 0)
        self.assertEqual(self.tools.executed, [])

    def test_deadline_after_model_still_preserves_charged_usage(self):
        now = [0.0]
        self.budget = Budget(2, 2_000_000, 1, clock=lambda: now[0])
        fake = FakeLLM([self.write()])

        class LateLLM:
            def complete(inner, *args, **kwargs):
                reply = fake.complete(*args, **kwargs)
                now[0] = 2.0
                return reply

        result = run_agent("Create result.", "result.txt", [], LateLLM(), self.tools,
                           self.budget, self.verifier)
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["tokens"], 18)
        self.assertEqual(result["calls"], 1)
        self.assertEqual(self.tools.executed, [])

    def test_deadline_before_tool_is_checked_after_progress(self):
        now = [0.0]
        self.budget = Budget(2, 2_000_000, 1, clock=lambda: now[0])

        def progress(snapshot):
            if snapshot["trace"] and snapshot["trace"][-1]["event"] == "llm":
                now[0] = 2.0

        result = self.run_script([self.write()], progress=progress)
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(self.tools.executed, [])
        self.assertEqual(result["tokens"], 18)

    def test_deadline_after_tool_skips_remaining_batch_but_preserves_roundtrip(self):
        now = [0.0]
        self.budget = Budget(2, 2_000_000, 1, clock=lambda: now[0])
        tools = self.tools

        class LateTools:
            def call(inner, name, arguments):
                result = tools.call(name, arguments)
                now[0] = 2.0
                return result

        batch = Reply(None, (
            call("first", path="first.txt", content="first"),
            call("second", path="result.txt", content="verified-output"),
        ), 3, 2)
        result = run_agent("Create result.", "result.txt", [], FakeLLM([batch]), LateTools(),
                           self.budget, self.verifier)
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 5)
        self.assertEqual(len(self.tools.executed), 1)
        self.assertTrue(self.root.joinpath("first.txt").exists())
        self.assertFalse(self.root.joinpath("result.txt").exists())
        responses = [item for item in result["transcript"] if item["role"] == "tool"]
        self.assertEqual([item["tool_call_id"] for item in responses], ["first", "second"])
        self.assertIn("BATCH_ABORTED", json.loads(responses[1]["content"])["stderr"])
        self.assertEqual(self.verifications, 0)

    def test_verifier_deadline_does_not_accept_late_pass(self):
        now = [0.0]
        budget = Budget(2, 2_000_000, 1, clock=lambda: now[0])

        def late_verifier():
            now[0] = 2.0
            return [{"passed": True}]

        result = run_agent("Create result.", "result.txt", [], FakeLLM([self.write()]),
                           self.tools, budget, late_verifier)
        self.assertFalse(result["passed"])
        self.assertEqual(result["failure_class"], "budget_exceeded")
        self.assertEqual(result["tokens"], 18)

    def test_invalid_caps_raise_before_any_call_or_tool(self):
        for field in ("max_turns", "max_repairs", "max_tools_per_turn", "max_output_tokens"):
            for invalid in (True, False, -1, float("nan"), float("inf"), 1.5, "1", None):
                with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                    self.run_script([self.write()], **{field: invalid})
                self.assertEqual(self.budget.calls, 0)
                self.assertEqual(self.tools.executed, [])
        for field, invalid in (("max_turns", 65), ("max_repairs", 2),
                               ("max_tools_per_turn", 17), ("max_output_tokens", 0)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.run_script([self.write()], **{field: invalid})

    def test_malformed_native_reply_and_tool_calls_have_finite_failures(self):
        malformed = [
            Reply(["not text"]),
            Reply(None, (SimpleNamespace(id="x", name="fs_write", arguments="{}"),)),
            Reply(None, (ToolCall(1, "fs_write", "{}"),)),
            Reply(None, (ToolCall("", "fs_write", "{}"),)),
            Reply(None, (ToolCall("x", "fs_write", {}),)),
        ]
        for reply in malformed:
            with self.subTest(reply=reply):
                self.budget = Budget(2, 2_000_000, 60)
                result = self.run_script([reply])
                self.assertEqual(result["failure_class"], "invalid_reply")
                self.assertFalse(result["crashed"])
                self.assertEqual(result["calls"], 1)
                self.assertEqual(self.tools.executed, [])

    def test_non_native_reply_is_rejected_without_text_react_parsing(self):
        budget = self.budget

        class NonNative:
            def complete(inner, *args, **kwargs):
                reservation = budget.reserve(1, 1)
                budget.finish(reservation, 1, 1)
                return {"content": '{"tool":"fs_write","arguments":{}}'}

        result = run_agent("Create result.", "result.txt", [], NonNative(), self.tools,
                           budget, self.verifier)
        self.assertEqual(result["failure_class"], "invalid_reply")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 2)
        self.assertEqual(self.tools.executed, [])

    def test_oversized_content_or_arguments_are_rejected_without_storage(self):
        for reply in (Reply("x" * 8001),
                      Reply(None, (ToolCall("large", "fs_write", "x" * 128_001),))):
            with self.subTest(size=len(reply.content or reply.tool_calls[0].arguments)):
                self.budget = Budget(2, 2_000_000, 60)
                result = self.run_script([reply])
                self.assertEqual(result["failure_class"], "invalid_reply")
                self.assertEqual(self.tools.executed, [])
                self.assertLess(len(json.dumps(result)), 10_000)

    def test_tool_trace_and_json_observations_are_capped_at_8000(self):
        class VerboseTools:
            def call(inner, name, arguments):
                return ToolResult(False, "a" * 9000, "b" * 9000, (), 0)

        reply = Reply(None, (call("list", "fs_list", path="."),))
        result = run_agent("Create result.", "result.txt", [], FakeLLM([reply]),
                           VerboseTools(), self.budget, self.verifier, max_turns=1)
        event = next(item for item in result["trace"] if item["event"] == "tool")
        self.assertEqual(len(event["stdout"]), 8000)
        self.assertEqual(len(event["stderr"]), 8000)
        self.assertEqual(event["name"], "fs_list")
        self.assertEqual(event["id"], "list")
        self.assertIn("arguments", event)
        self.assertGreaterEqual(event["elapsed_ms"], 0)
        observation = json.loads(next(item for item in result["transcript"]
                                      if item["role"] == "tool")["content"])
        self.assertEqual(len(observation["stdout"]), 8000)

    def test_unexpected_llm_exception_is_crash_with_only_exception_type(self):
        budget = self.budget

        class BrokenLLM:
            def complete(inner, *args, **kwargs):
                reservation = budget.reserve(1, 1)
                budget.finish(reservation, 1, 1)
                raise RuntimeError("private secret and stack")

        result = run_agent("Create result.", "result.txt", [], BrokenLLM(), self.tools,
                           budget, self.verifier)
        self.assertEqual(result["failure_class"], "agent_exception")
        self.assertTrue(result["crashed"])
        self.assertEqual(result["error_type"], "RuntimeError")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["tokens"], 2)
        self.assertNotIn("private secret", json.dumps(result))

    def test_unexpected_tool_exception_preserves_trace_and_tool_reply(self):
        class BrokenTools:
            def call(inner, name, arguments):
                raise OSError("private tool secret")

        result = run_agent("Create result.", "result.txt", [], FakeLLM([self.write()]),
                           BrokenTools(), self.budget, self.verifier)
        self.assertEqual(result["failure_class"], "agent_exception")
        self.assertTrue(result["crashed"])
        self.assertEqual(result["error_type"], "OSError")
        event = next(item for item in result["trace"] if item["event"] == "tool")
        self.assertFalse(event["ok"])
        self.assertEqual(event["stderr"], "TOOL_EXCEPTION: OSError")
        self.assertEqual(result["transcript"][-1]["role"], "tool")
        self.assertNotIn("private tool secret", json.dumps(result))

    def test_progress_snapshots_mark_in_flight_and_restore_completed_evidence(self):
        snapshots = []
        self.root.joinpath("input.txt").write_text("source", encoding="utf-8")
        first = Reply(None, (call("read", "fs_read", path="input.txt"),), 3, 2)
        result = self.run_script([first, self.write()], progress=snapshots.append)
        active = [item for item in snapshots if item["in_flight"]]
        self.assertEqual(len(active), 2)
        self.assertEqual([item["calls"] for item in active], [0, 1])
        self.assertEqual([item["known_tokens"] for item in active], [0, 5])
        self.assertTrue(all(item["usage_complete"] is False for item in active))
        completed = [item for item in snapshots if not item["in_flight"] and item["trace"]
                     and item["trace"][-1]["event"] == "llm"]
        self.assertEqual([item["calls"] for item in completed], [1, 2])
        self.assertEqual([item["known_tokens"] for item in completed], [5, 23])
        self.assertTrue(all(item["usage_complete"] is True for item in completed))
        self.assertTrue(all(any(item["turn"] == turn for item in snapshots) for turn in (1, 2)))
        self.assertEqual(snapshots[-1]["trace"], result["trace"])
        saved = copy.deepcopy(snapshots[0])
        result["trace"].append({"event": "changed"})
        self.assertEqual(snapshots[0], saved)

    def test_progress_failure_is_contained_without_exception_message_leak(self):
        def broken(snapshot):
            raise RuntimeError("private callback secret")

        result = self.run_script([self.write()], progress=broken)
        self.assertEqual(result["failure_class"], "agent_exception")
        self.assertTrue(result["crashed"])
        self.assertNotIn("private callback secret", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
