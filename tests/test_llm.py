from __future__ import annotations

import socket
import sys
import tempfile
import threading
import traceback
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from mas.llm import (
    CALL_SEMAPHORE,
    Budget,
    BudgetExceeded,
    Config,
    FakeLLM,
    LiveLLM,
    LLMError,
    Reply,
    ToolCall,
    estimate_prompt_tokens,
)

MESSAGES = [{"role": "user", "content": "write a file"}]
TOOLS = [{
    "type": "function",
    "function": {
        "name": "fs.write",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"],
        },
    },
}]
TEST_KEY = "test-placeholder-not-a-real-key"


def response(content="done", prompt=11, completion=7, tool_calls=None):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content, tool_calls=tool_calls))],
        usage=SimpleNamespace(prompt_tokens=prompt, completion_tokens=completion),
    )


def sdk(create):
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def config(timeout=60):
    return Config(TEST_KEY, "https://api1.hkgai.net/v1", "test-model", timeout)


class OfflineTestCase(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(socket, "socket", side_effect=AssertionError("network forbidden")).start()
        patch.object(
            socket, "create_connection", side_effect=AssertionError("network forbidden"),
        ).start()


class ConfigTests(OfflineTestCase):
    def test_runtime_environment_is_explicit(self):
        env = {
            "HKGAI_API_KEY": TEST_KEY,
            "HKGAI_BASE_URL": "https://api1.hkgai.net/v1",
            "HKGAI_MODEL": "first",
            "DEFAULT_TIMEOUT_S": "2.5",
        }
        first = Config.from_env(None, env)
        env["HKGAI_MODEL"] = "second"
        second = Config.from_env(None, env)
        self.assertEqual(first.model, "first")
        self.assertEqual(second.model, "second")
        self.assertEqual(first.timeout_s, 2.5)
        self.assertNotIn(TEST_KEY, repr(first))

    def test_dotenv_loader_is_runtime_only_and_does_not_mutate_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.touch()
            loader = Mock(return_value={
                "HKGAI_API_KEY": TEST_KEY,
                "HKGAI_BASE_URL": "https://api1.hkgai.net/v1",
                "HKGAI_MODEL": "from-file",
            })
            with patch.dict(sys.modules, {"dotenv": SimpleNamespace(dotenv_values=loader)}):
                with patch.dict("os.environ", {}, clear=True):
                    self.assertFalse(loader.called)
                    loaded = Config.from_env(env_file, {"HKGAI_MODEL": "override"})
                    self.assertEqual(loaded.model, "override")
                    import os

                    self.assertNotIn("HKGAI_API_KEY", os.environ)
            loader.assert_called_once_with(env_file, interpolate=False)

    def test_rejects_unapproved_endpoints_and_missing_configuration(self):
        invalid = [
            "", None, 12, "http://api1.hkgai.net/v1", "https://api.openai.com/v1",
            "https://api.anthropic.com", "https://other.example/v1",
            "https://hkgai.net.attacker.example/v1", "https://user@api1.hkgai.net/v1",
            "https://api1.hkgai.net:invalid/v1", "https://api1.hkgai.net/v1?key=private",
        ]
        for base_url in invalid:
            with self.subTest(base_url=base_url), self.assertRaises(ValueError):
                Config(TEST_KEY, base_url, "test-model")
        with self.assertRaises(ValueError):
            Config.from_env(None, {})
        for timeout in (0, -1, float("nan"), float("inf"), True):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                config(timeout)

    def test_sdk_has_no_hidden_retries(self):
        options = {}

        def factory(**kwargs):
            options.update(kwargs)
            return sdk(lambda **request: response())

        with patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=factory)}):
            client = LiveLLM(config())
        self.assertEqual(options["max_retries"], 0)
        self.assertEqual(options["base_url"], "https://api1.hkgai.net/v1")
        self.assertEqual(client.complete(MESSAGES, [], Budget(1, 10000, 10)).content, "done")


class BudgetTests(OfflineTestCase):
    def test_invalid_budget_parameters_are_rejected(self):
        for field in ("max_calls", "max_tokens", "seconds"):
            for invalid in (True, False, -1, float("nan"), float("inf"), "10", None):
                values = {"max_calls": 2, "max_tokens": 10000, "seconds": 10}
                values[field] = invalid
                with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                    Budget(**values)
        for field in ("max_calls", "max_tokens"):
            values = {"max_calls": 2, "max_tokens": 10000, "seconds": 10}
            values[field] = 1.5
            with self.subTest(field=field), self.assertRaises(ValueError):
                Budget(**values)

    def test_invalid_reservation_and_usage_do_not_change_accounting(self):
        budget = Budget(2, 10000, 10)
        for invalid in (True, False, -1, float("nan"), float("inf"), 1.5, "1"):
            for prompt, completion in ((invalid, 1), (1, invalid)):
                with self.subTest(prompt=prompt, completion=completion), self.assertRaises(ValueError):
                    budget.reserve(prompt, completion)
        self.assertEqual(budget.calls, 0)
        self.assertEqual(budget.remaining_tokens, 10000)
        reservation = budget.reserve(10, 10)
        for invalid in (True, False, -1, float("nan"), float("inf"), 1.5, "1"):
            for prompt, completion in ((invalid, 1), (1, invalid)):
                with self.subTest(prompt=prompt, completion=completion), self.assertRaises(ValueError):
                    budget.finish(reservation, prompt, completion)
        self.assertEqual(budget.total_tokens, 0)
        self.assertEqual(budget.remaining_tokens, 9980)
        budget.finish(reservation, 3, 4)
        self.assertEqual(budget.total_tokens, 7)

    def test_invalid_max_output_is_rejected_before_attempt(self):
        clients = (
            FakeLLM([Reply("unused")]),
            LiveLLM(config(), client=sdk(lambda **kwargs: self.fail("unexpected SDK call"))),
        )
        for client in clients:
            budget = Budget(2, 10000, 10)
            for invalid in (0, -1, True, False, float("nan"), float("inf"), 1.5, "1", None):
                with self.subTest(client=type(client).__name__, invalid=invalid), self.assertRaises(ValueError):
                    client.complete(MESSAGES, TOOLS, budget, max_output_tokens=invalid)
            self.assertEqual(budget.calls, 0)
            self.assertEqual(budget.total_tokens, 0)

    def test_success_uses_actual_usage_and_call_cap(self):
        budget = Budget(1, 10000, 10)
        client = FakeLLM([Reply("done", (), 11, 7)])
        client.complete(MESSAGES, TOOLS, budget)
        self.assertEqual((budget.calls, budget.prompt_tokens, budget.completion_tokens), (1, 11, 7))
        self.assertEqual(budget.total_tokens, 18)
        self.assertEqual(budget.remaining_tokens, 9982)
        with self.assertRaises(BudgetExceeded):
            client.complete(MESSAGES, TOOLS, budget)
        self.assertEqual(len(client.requests), 1)

    def test_preflight_reserves_prompt_and_maximum_output(self):
        estimate = estimate_prompt_tokens(MESSAGES, TOOLS)
        budget = Budget(2, estimate + 255, 10)
        client = FakeLLM([Reply("unused")])
        with self.assertRaises(BudgetExceeded):
            client.complete(MESSAGES, TOOLS, budget, max_output_tokens=256)
        self.assertEqual(budget.calls, 0)
        self.assertEqual(client.requests, [])

    def test_failed_attempt_costs_call_and_reserved_tokens(self):
        budget = Budget(1, 10000, 10)
        client = FakeLLM([RuntimeError(TEST_KEY)])
        with self.assertRaises(LLMError) as error:
            client.complete(MESSAGES, TOOLS, budget, max_output_tokens=23)
        self.assertNotIn(TEST_KEY, str(error.exception))
        self.assertEqual(budget.calls, 1)
        self.assertEqual(budget.prompt_tokens, estimate_prompt_tokens(MESSAGES, TOOLS))
        self.assertEqual(budget.completion_tokens, 23)
        with self.assertRaises(BudgetExceeded):
            client.complete(MESSAGES, TOOLS, budget)

    def test_deadline_prevents_attempt_and_checks_after_usage(self):
        now = [100.0]
        budget = Budget(2, 10000, 2, clock=lambda: now[0])
        now[0] = 102.0
        with self.assertRaises(BudgetExceeded):
            FakeLLM([Reply("unused")]).complete(MESSAGES, [], budget)
        self.assertEqual(budget.calls, 0)
        now[0] = 100.0
        budget = Budget(1, 10000, 2, clock=lambda: now[0])

        def late_reply(**request):
            now[0] = 103.0
            return response()

        with self.assertRaises(BudgetExceeded):
            LiveLLM(config(), client=sdk(late_reply)).complete(MESSAGES, [], budget)
        self.assertEqual(budget.calls, 1)
        self.assertEqual(budget.total_tokens, 18)

    def test_concurrent_reservations_are_atomic(self):
        budget = Budget(20, 100, 10)
        accepted = []
        lock = threading.Lock()

        def reserve():
            try:
                reservation = budget.reserve(10, 20)
            except BudgetExceeded:
                return
            with lock:
                accepted.append(reservation)

        with ThreadPoolExecutor(max_workers=10) as pool:
            list(pool.map(lambda _: reserve(), range(20)))
        self.assertEqual(len(accepted), 3)
        self.assertEqual(budget.calls, 3)
        self.assertEqual(budget.remaining_tokens, 10)
        for reservation in accepted:
            budget.finish(reservation, 2, 3)
        self.assertEqual(budget.total_tokens, 15)
        self.assertEqual(budget.remaining_tokens, 85)

    def test_reservation_can_only_be_settled_once(self):
        budget = Budget(1, 100, 10)
        reservation = budget.reserve(10, 10)
        budget.finish(reservation, 2, 3)
        with self.assertRaises(ValueError):
            budget.finish(reservation, 2, 3)
        self.assertEqual(budget.total_tokens, 5)

    def test_reported_overrun_is_recorded_not_hidden(self):
        budget = Budget(2, 500, 10)
        reservation = budget.reserve(10, 10)
        with self.assertRaises(BudgetExceeded):
            budget.finish(reservation, 400, 200)
        self.assertEqual(budget.total_tokens, 600)
        with self.assertRaises(BudgetExceeded):
            budget.reserve(1, 1)

    def test_estimator_counts_utf8_bytes(self):
        ascii_messages = [{"role": "user", "content": "a"}]
        unicode_messages = [{"role": "user", "content": "中"}]
        self.assertEqual(
            estimate_prompt_tokens(unicode_messages, [])
            - estimate_prompt_tokens(ascii_messages, []), 2,
        )


class LiveLLMTests(OfflineTestCase):
    def test_native_tool_call_round_trip_and_timeout(self):
        requests = []
        tool = SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(name="fs.write", arguments='{"path":"a","content":"b"}'),
        )
        scripted = [response(None, tool_calls=[tool]), response("saved")]

        def create(**kwargs):
            requests.append(kwargs)
            return scripted.pop(0)

        client = LiveLLM(config(60), client=sdk(create))
        budget = Budget(2, 20000, 3)
        reply = client.complete(MESSAGES, TOOLS, budget, max_output_tokens=100)
        self.assertIsNone(reply.content)
        self.assertEqual(reply.tool_calls, (
            ToolCall("call_1", "fs.write", '{"path":"a","content":"b"}'),
        ))
        continued = MESSAGES + [
            {"role": "assistant", "content": None, "tool_calls": [{
                "id": reply.tool_calls[0].id,
                "type": "function",
                "function": {"name": reply.tool_calls[0].name, "arguments": reply.tool_calls[0].arguments},
            }]},
            {"role": "tool", "tool_call_id": "call_1", "content": '{"ok":true}'},
        ]
        final = client.complete(continued, TOOLS, budget)
        self.assertEqual(final.content, "saved")
        self.assertEqual(requests[1]["messages"][-1]["tool_call_id"], "call_1")
        self.assertEqual(requests[0]["tools"], TOOLS)
        self.assertEqual(requests[0]["max_tokens"], 100)
        self.assertGreater(requests[0]["timeout"], 0)
        self.assertLessEqual(requests[0]["timeout"], 3)
        self.assertEqual(budget.total_tokens, 36)

    def test_sdk_failure_is_sanitized_and_counted_without_retry(self):
        attempts = []

        def fail(**request):
            attempts.append(request)
            raise RuntimeError("request failed with " + TEST_KEY)

        budget = Budget(2, 10000, 10)
        client = LiveLLM(config(), client=sdk(fail))
        try:
            client.complete(MESSAGES, [], budget, max_output_tokens=19)
        except LLMError:
            rendered = traceback.format_exc()
        else:
            self.fail("expected sanitized LLMError")
        self.assertNotIn(TEST_KEY, rendered)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(budget.calls, 1)
        self.assertEqual(budget.completion_tokens, 19)
        self.assertEqual(budget.prompt_tokens, estimate_prompt_tokens(MESSAGES, []))

    def test_failure_at_deadline_does_not_leak_original_exception(self):
        now = [0.0]
        budget = Budget(1, 10000, 2, clock=lambda: now[0])

        def fail(**request):
            now[0] = 3.0
            raise RuntimeError("transport failed with " + TEST_KEY)

        client = LiveLLM(config(), client=sdk(fail))
        try:
            client.complete(MESSAGES, [], budget, max_output_tokens=13)
        except BudgetExceeded:
            rendered = traceback.format_exc()
        else:
            self.fail("expected deadline exhaustion")
        self.assertNotIn(TEST_KEY, rendered)
        self.assertEqual(budget.calls, 1)
        self.assertEqual(budget.completion_tokens, 13)

    def test_failure_after_parallel_usage_overrun_is_sanitized(self):
        budget = Budget(2, 10000, 10)

        def fail(**request):
            other = budget.reserve(0, 1)
            try:
                budget.finish(other, budget.max_tokens, 1)
            except BudgetExceeded:
                raise RuntimeError("transport failed with " + TEST_KEY)

        client = LiveLLM(config(), client=sdk(fail))
        try:
            client.complete(MESSAGES, [], budget, max_output_tokens=13)
        except BudgetExceeded:
            rendered = traceback.format_exc()
        else:
            self.fail("expected token overrun")
        self.assertNotIn(TEST_KEY, rendered)
        self.assertEqual(budget.calls, 2)
        self.assertEqual(budget.completion_tokens, 14)
        self.assertGreater(budget.total_tokens, budget.max_tokens)

    def test_missing_or_invalid_usage_is_not_zero(self):
        for usage in (None, SimpleNamespace(prompt_tokens=11), SimpleNamespace(
            prompt_tokens=11, completion_tokens=-1,
        )):
            with self.subTest(usage=usage):
                result = response()
                result.usage = usage
                budget = Budget(1, 10000, 10)
                client = LiveLLM(config(), client=sdk(lambda **kwargs: result))
                with self.assertRaises(LLMError):
                    client.complete(MESSAGES, [], budget, max_output_tokens=17)
                self.assertEqual(budget.calls, 1)
                self.assertEqual(budget.completion_tokens, 17)
                self.assertGreater(budget.prompt_tokens, 0)

    def test_invalid_reply_still_records_actual_usage(self):
        result = response()
        result.choices = []
        budget = Budget(1, 10000, 10)
        with self.assertRaises(LLMError):
            LiveLLM(config(), client=sdk(lambda **kwargs: result)).complete(MESSAGES, [], budget)
        self.assertEqual(budget.total_tokens, 18)

    def test_semaphore_wait_expires_without_model_attempt(self):
        attempts = []
        client = LiveLLM(config(), client=sdk(lambda **kwargs: attempts.append(kwargs)))
        for _ in range(4):
            self.assertTrue(CALL_SEMAPHORE.acquire(timeout=1))
        try:
            budget = Budget(1, 10000, 0.01)
            with self.assertRaises(BudgetExceeded):
                client.complete(MESSAGES, [], budget)
            self.assertEqual(attempts, [])
            self.assertEqual(budget.calls, 0)
        finally:
            for _ in range(4):
                CALL_SEMAPHORE.release()

    def test_global_semaphore_caps_distinct_clients_at_four(self):
        state = {"active": 0, "peak": 0}
        lock = threading.Lock()
        four_entered = threading.Event()
        release = threading.Event()
        start = threading.Barrier(8)

        def create(**kwargs):
            with lock:
                state["active"] += 1
                state["peak"] = max(state["peak"], state["active"])
                if state["active"] == 4:
                    four_entered.set()
            try:
                if not release.wait(5):
                    raise TimeoutError("test release timed out")
                return response()
            finally:
                with lock:
                    state["active"] -= 1

        def complete():
            start.wait(timeout=5)
            return LiveLLM(config(), client=sdk(create)).complete(
                MESSAGES, [], Budget(1, 10000, 10),
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(complete) for _ in range(8)]
            try:
                self.assertTrue(four_entered.wait(5))
                self.assertEqual(state["peak"], 4)
            finally:
                release.set()
            self.assertTrue(all(future.result(timeout=5).content == "done" for future in futures))
        self.assertEqual(state["peak"], 4)


if __name__ == "__main__":
    unittest.main()
