"""Small, explicit metrics for engineering runs, not a generalisation claim."""
from __future__ import annotations

import math
from collections import Counter
from typing import Any


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    lower = math.floor(index)
    upper = math.ceil(index)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def aggregate(results: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(results)
    passed = sum(row["passed"] for row in results)
    times = [row["elapsed_s"] for row in results]
    checks = [p for row in results for p in row.get("predicates", [])]
    return {
        "total_tasks": total,
        "passed_tasks": passed,
        "TCR": passed / total if total else None,
        "TCR_sub": None,  # No subtask executor exists in Phase 1.
        "ExecTime": {"p50_s": percentile(times, 0.5),
                     "p95_s": percentile(times, 0.95),
                     "max_s": max(times) if times else None},
        "Turns": sum(row["calls"] for row in results),
        "Tokens": (sum(row["tokens"] for row in results)
                   if all(row.get("usage_complete", True) and row["tokens"] is not None
                          for row in results) else None),
        "KnownTokens": sum(row.get("known_tokens", row["tokens"] or 0) for row in results),
        "UsageComplete": all(row.get("usage_complete", True) for row in results),
        "CrashRate": sum(row.get("crashed", False) for row in results) / total if total else None,
        "PredicatePassRate": sum(p["passed"] for p in checks) / len(checks) if checks else None,
        "failure_counts": dict(Counter(row["failure_class"] for row in results if not row["passed"])),
        # Stagnation telemetry is optional so older reports stay aggregatable.
        "StallEvents": sum(row.get("stall_events", 0) for row in results),
        "RepeatedWrites": sum(row.get("repeated_writes", 0) for row in results),
        "StalledTasks": sum(row.get("failure_class") == "stalled" for row in results),
    }
