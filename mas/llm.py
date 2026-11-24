from __future__ import annotations

import copy
import json
import math
import os
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import urlsplit


# Coordinate calls only within this process; separate worker processes need a shared rate limiter.
CALL_SEMAPHORE = threading.BoundedSemaphore(4)


class BudgetExceeded(RuntimeError):
    """The call, token, or time budget has been exhausted."""


class LLMError(RuntimeError):
    """Sanitized model client error."""


@dataclass(frozen=True)
class Config:
    api_key: str = field(repr=False)
    base_url: str
    model: str
    timeout_s: float = 60.0

    def __post_init__(self) -> None:
        if not isinstance(self.base_url, str):
            raise ValueError("HKGAI_BASE_URL must be an explicit HTTPS HKGAI endpoint")
        try:
            url = urlsplit(self.base_url)
            valid_url = (
                url.scheme == "https"
                and url.hostname is not None
                and (url.hostname == "hkgai.net" or url.hostname.endswith(".hkgai.net"))
                and url.port in (None, 443)
                and url.username is None
                and url.password is None
                and not url.query
                and not url.fragment
            )
        except (TypeError, ValueError):
            valid_url = False
        if not valid_url:
            raise ValueError("HKGAI_BASE_URL must be an explicit HTTPS HKGAI endpoint")
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            raise ValueError("HKGAI_API_KEY is required")
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("HKGAI_MODEL is required")
        if (
            isinstance(self.timeout_s, bool)
            or not isinstance(self.timeout_s, (int, float))
            or not math.isfinite(self.timeout_s)
            or self.timeout_s <= 0
        ):
            raise ValueError("DEFAULT_TIMEOUT_S must be finite and positive")

    @classmethod
    def from_env(
        cls,
        env_file: str | Path | None = ".env",
        environ: Mapping[str, str] | None = None,
    ) -> Config:
        # Read explicitly at runtime; do not modify the process environment or discover or load .env at import time.
        values: dict[str, Any] = {}
        if env_file is not None and Path(env_file).is_file():
            from dotenv import dotenv_values

            values.update(dotenv_values(env_file, interpolate=False))
        values.update(os.environ if environ is None else environ)
        try:
            timeout = float(values.get("DEFAULT_TIMEOUT_S", "60"))
        except (TypeError, ValueError):
            raise ValueError("DEFAULT_TIMEOUT_S must be finite and positive") from None
        return cls(
            api_key=values.get("HKGAI_API_KEY", ""),
            base_url=values.get("HKGAI_BASE_URL", ""),
            model=values.get("HKGAI_MODEL", ""),
            timeout_s=timeout,
        )


def _token_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


@dataclass
class _Reservation:
    owner: Budget
    prompt_tokens: int
    completion_tokens: int
    active: bool = True


class Budget:
    def __init__(
        self,
        max_calls: int,
        max_tokens: int,
        seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not _token_count(max_calls) or not _token_count(max_tokens):
            raise ValueError("call and token limits must be nonnegative integers")
        if (
            isinstance(seconds, bool)
            or not isinstance(seconds, (int, float))
            or not math.isfinite(seconds)
            or seconds < 0
        ):
            raise ValueError("seconds must be finite and nonnegative")
        self.max_calls = max_calls
        self.max_tokens = max_tokens
        self.seconds = seconds
        self._clock = clock
        self.deadline = clock() + seconds
        self._lock = threading.Lock()
        self._calls = 0
        self._prompt_tokens = 0
        self._completion_tokens = 0
        self._reserved_tokens = 0

    @property
    def remaining_seconds(self) -> float:
        return max(0.0, self.deadline - self._clock())

    @property
    def calls(self) -> int:
        with self._lock:
            return self._calls

    @property
    def prompt_tokens(self) -> int:
        with self._lock:
            return self._prompt_tokens

    @property
    def completion_tokens(self) -> int:
        with self._lock:
            return self._completion_tokens

    @property
    def total_tokens(self) -> int:
        with self._lock:
            return self._prompt_tokens + self._completion_tokens

    @property
    def remaining_tokens(self) -> int:
        with self._lock:
            return max(
                0,
                self.max_tokens - self._prompt_tokens
                - self._completion_tokens - self._reserved_tokens,
            )

    def reserve(self, prompt_tokens: int, max_output_tokens: int) -> _Reservation:
        if not _token_count(prompt_tokens) or not _token_count(max_output_tokens):
            raise ValueError("token reservations must be nonnegative integers")
        requested = prompt_tokens + max_output_tokens
        with self._lock:
            if self.remaining_seconds <= 0:
                raise BudgetExceeded("wall-clock budget exhausted")
            if self._calls >= self.max_calls:
                raise BudgetExceeded("call budget exhausted")
            used = self._prompt_tokens + self._completion_tokens + self._reserved_tokens
            if used + requested > self.max_tokens:
                raise BudgetExceeded("token budget exhausted before request")
            self._calls += 1
            self._reserved_tokens += requested
            return _Reservation(self, prompt_tokens, max_output_tokens)

    def finish(
        self,
        reservation: _Reservation,
        prompt_tokens: int | None = None,
        completion_tokens: int | None = None,
    ) -> None:
        # Charge failed attempts without usage for the full reservation; never silently count unknown output as zero.
        prompt = reservation.prompt_tokens if prompt_tokens is None else prompt_tokens
        completion = (
            reservation.completion_tokens if completion_tokens is None else completion_tokens
        )
        if not _token_count(prompt) or not _token_count(completion):
            raise ValueError("usage must contain nonnegative integer token counts")
        with self._lock:
            if reservation.owner is not self or not reservation.active:
                raise ValueError("reservation does not belong to this active budget")
            reservation.active = False
            self._reserved_tokens -= reservation.prompt_tokens + reservation.completion_tokens
            self._prompt_tokens += prompt
            self._completion_tokens += completion
            if self._prompt_tokens + self._completion_tokens + self._reserved_tokens > self.max_tokens:
                raise BudgetExceeded("reported usage exceeded token budget")
            if self.remaining_seconds <= 0:
                raise BudgetExceeded("wall-clock budget exhausted")


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class Reply:
    content: str | None
    tool_calls: tuple[ToolCall, ...] = ()
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "tool_calls", tuple(self.tool_calls))
        if not _token_count(self.prompt_tokens) or not _token_count(self.completion_tokens):
            raise ValueError("reply usage must contain nonnegative integer token counts")


def estimate_prompt_tokens(
    messages: Sequence[Mapping[str, Any]], tools: Sequence[Mapping[str, Any]],
) -> int:
    # Conservative estimate: at most one token per UTF-8 byte, plus message/tool protocol overhead; not an exact tokenizer.
    serialized = json.dumps(
        {"messages": list(messages), "tools": list(tools)},
        ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"),
    )
    return len(serialized.encode("utf-8")) + 256 + 64 * (len(messages) + len(tools))


def _acquire(budget: Budget) -> None:
    remaining = budget.remaining_seconds
    if remaining <= 0 or not CALL_SEMAPHORE.acquire(timeout=remaining):
        raise BudgetExceeded("wall-clock budget exhausted waiting for model slot")


class LiveLLM:
    def __init__(self, config: Config | None = None, *, client: Any = None) -> None:
        self.config = Config.from_env() if config is None else config
        if client is None:
            try:
                from openai import OpenAI

                client = OpenAI(
                    api_key=self.config.api_key,
                    base_url=self.config.base_url,
                    max_retries=0,
                    timeout=self.config.timeout_s,
                )
            except Exception:
                raise LLMError("HKGAI client initialization failed") from None
        self._client = client

    def complete(
        self,
        messages: Sequence[Mapping[str, Any]],
        tools: Sequence[Mapping[str, Any]],
        budget: Budget,
        max_output_tokens: int = 256,
    ) -> Reply:
        if not _token_count(max_output_tokens) or max_output_tokens == 0:
            raise ValueError("max_output_tokens must be a positive integer")
        estimate = estimate_prompt_tokens(messages, tools)
        _acquire(budget)
        try:
            reservation = budget.reserve(estimate, max_output_tokens)
            # httpx timeouts limit individual I/O phases, not an external hard-kill deadline for the whole request.
            # Check deadlines before and after calls; the higher-level executor handles forced termination across processes.
            timeout = min(self.config.timeout_s, budget.remaining_seconds)
            if timeout <= 0:
                budget.finish(reservation)
                raise BudgetExceeded("wall-clock budget exhausted before model call")
            request: dict[str, Any] = {
                "model": self.config.model,
                "messages": copy.deepcopy(list(messages)),
                "max_tokens": max_output_tokens,
                "timeout": timeout,
            }
            if tools:
                request["tools"] = copy.deepcopy(list(tools))
            try:
                response = self._client.chat.completions.create(**request)
            except Exception:
                try:
                    budget.finish(reservation)
                except BudgetExceeded:
                    raise BudgetExceeded("budget exhausted during failed model call") from None
                raise LLMError("HKGAI completion failed") from None

            usage = getattr(response, "usage", None)
            prompt = getattr(usage, "prompt_tokens", None)
            completion = getattr(usage, "completion_tokens", None)
            if not _token_count(prompt) or not _token_count(completion):
                budget.finish(
                    reservation,
                    prompt if _token_count(prompt) else None,
                    completion if _token_count(completion) else None,
                )
                raise LLMError("HKGAI response usage is missing or invalid")
            budget.finish(reservation, prompt, completion)
            try:
                message = response.choices[0].message
                calls = tuple(
                    ToolCall(call.id, call.function.name, call.function.arguments)
                    for call in (message.tool_calls or ())
                )
                if message.content is not None and not isinstance(message.content, str):
                    raise ValueError("invalid content")
                if any(
                    not all(isinstance(part, str) for part in (call.id, call.name, call.arguments))
                    for call in calls
                ):
                    raise ValueError("invalid tool call")
                return Reply(message.content, calls, prompt, completion)
            except (AttributeError, IndexError, TypeError, ValueError):
                raise LLMError("HKGAI response format is invalid") from None
        finally:
            CALL_SEMAPHORE.release()


class FakeLLM:
    def __init__(self, scripted: Sequence[Reply | Exception]) -> None:
        self._scripted = deque(scripted)
        self._lock = threading.Lock()
        self.requests: list[dict[str, Any]] = []

    def complete(
        self,
        messages: Sequence[Mapping[str, Any]],
        tools: Sequence[Mapping[str, Any]],
        budget: Budget,
        max_output_tokens: int = 256,
    ) -> Reply:
        if not _token_count(max_output_tokens) or max_output_tokens == 0:
            raise ValueError("max_output_tokens must be a positive integer")
        estimate = estimate_prompt_tokens(messages, tools)
        _acquire(budget)
        try:
            reservation = budget.reserve(estimate, max_output_tokens)
            with self._lock:
                self.requests.append({
                    "messages": copy.deepcopy(list(messages)),
                    "tools": copy.deepcopy(list(tools)),
                    "max_output_tokens": max_output_tokens,
                })
                scripted = self._scripted.popleft() if self._scripted else None
            if not isinstance(scripted, Reply):
                budget.finish(reservation)
                raise LLMError("fake completion failed or script exhausted") from None
            budget.finish(reservation, scripted.prompt_tokens, scripted.completion_tokens)
            return scripted
        finally:
            CALL_SEMAPHORE.release()
