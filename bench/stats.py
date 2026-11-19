"""Repeat-run statistics for protocol comparisons, not a generalisation claim.

All randomness is seeded so a report can be reproduced exactly. Small samples
return null intervals instead of a deceptively tight one. These helpers summarise
already-collected run metrics; they do not execute a model or a task.
"""
from __future__ import annotations

import math
import random
from statistics import mean, median
from typing import Any

MAX_SAMPLES = 1000
MAX_BOOTSTRAP = 20_000


def _percentile(sorted_values: list[float], q: float) -> float:
    index = (len(sorted_values) - 1) * q
    lower = math.floor(index)
    upper = math.ceil(index)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (index - lower)


def _numbers(values: Any) -> list[float]:
    if not isinstance(values, (list, tuple)) or len(values) > MAX_SAMPLES:
        raise ValueError("invalid_sample")
    result = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("invalid_sample")
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("invalid_sample")
        result.append(number)
    return result


def bootstrap_ci(values: list[float], *, n_boot: int = 2000, seed: int = 0,
                 ci: float = 0.95) -> dict[str, Any]:
    """Percentile bootstrap CI for the mean of per-run metric values.

    ``values`` is one value per repeat (e.g. each repeat's TCR). With fewer than
    two repeats the interval is null; a point estimate from one run has no
    uncertainty that could be estimated from the data.
    """
    numbers = _numbers(values)
    if type(n_boot) is not int or not 1 <= n_boot <= MAX_BOOTSTRAP:
        raise ValueError("invalid_n_boot")
    if type(seed) is not int or seed < 0:
        raise ValueError("invalid_seed")
    if not isinstance(ci, (int, float)) or not 0 < ci < 1:
        raise ValueError("invalid_ci")
    n = len(numbers)
    result: dict[str, Any] = {
        "n": n,
        "mean": mean(numbers) if n else None,
        "median": median(numbers) if n else None,
        "ci": ci,
        "method": "percentile_bootstrap",
        "n_boot": n_boot,
        "seed": seed,
    }
    if n < 2:
        result.update({"ci_low": None, "ci_high": None,
                       "note": "insufficient_repeats_for_interval"})
        return result
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        total = 0.0
        for _ in range(n):
            total += numbers[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    alpha = (1.0 - ci) / 2.0
    result["ci_low"] = _percentile(means, alpha)
    result["ci_high"] = _percentile(means, 1.0 - alpha)
    return result


def paired_delta(baseline: list[float], treatment: list[float], *, n_boot: int = 2000,
                 seed: int = 0, ci: float = 0.95) -> dict[str, Any]:
    """Per-repeat difference (treatment - baseline) with a paired bootstrap CI.

    Requires aligned repeats; compares matched runs under the same budget. The
    direction is only reported when the entire interval stays on one side of zero.
    """
    before = _numbers(baseline)
    after = _numbers(treatment)
    if len(before) != len(after) or not before:
        raise ValueError("paired_samples_must_aligned_and_nonempty")
    deltas = [later - earlier for earlier, later in zip(before, after)]
    result = bootstrap_ci(deltas, n_boot=n_boot, seed=seed, ci=ci)
    result["delta_mean"] = result.pop("mean")
    result["delta_median"] = result.pop("median")
    result["positive_prob"] = sum(value > 0 for value in deltas) / len(deltas)
    low, high = result["ci_low"], result["ci_high"]
    if low is not None and low > 0:
        direction = "positive"
    elif high is not None and high < 0:
        direction = "negative"
    else:
        direction = "inconclusive"
    result["direction"] = direction
    return result
