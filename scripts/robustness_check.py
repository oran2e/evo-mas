#!/usr/bin/env python3
"""Repository robustness gate — stdlib only, no third-party imports.

It turns the contracts in ``docs/architecture.md`` into machine-checkable rules,
so robustness is enforced by CI from the first line of application code rather
than reviewed by hand once, at the end.

    python scripts/robustness_check.py            # CRITICAL / HIGH fail the build
    python scripts/robustness_check.py --strict   # MEDIUM also fails (use at the freeze line)

Suppress a single line with ``# noqa: robustness``. New rules should be added here,
not to a prose checklist.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCAN_DIRS = ("mas", "bench", "scripts", "tests")
TEXT_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".toml", ".json", ".cfg", ".ini", ""}
SKIP_SECRET_FILES = {".env.example", "scripts/robustness_check.py"}

SECRET = re.compile(r"sk-[A-Za-z0-9_\-]{20,}")
RANK = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
Findings = List[Tuple[str, str, str, str]]  # id, severity, message, location


@dataclass(frozen=True)
class Rule:
    rid: str
    severity: str
    message: str
    pattern: str
    needs: Optional[str] = None   # token that must appear in the following lines
    window: int = 0
    only: Optional[str] = None    # only apply to paths containing this substring


# Derived from docs/architecture.md §6 (tool contract), §7 (isolation), §9 (HITL),
# §12 (risks) and the MAST countermeasures in docs/plan.md Phase 6.
RULES = (
    Rule("R1", "HIGH", "subprocess call without a timeout",
         r"subprocess\.(?:run|Popen|check_output|check_call|call)\s*\(", "timeout", 4),
    Rule("R2", "HIGH", "HTTP call without a timeout",
         r"(?:requests|httpx)\.(?:get|post|put|patch|delete|request|stream)\s*\(", "timeout", 4),
    Rule("R3", "HIGH", "os.system / eval / exec are forbidden inside the runtime",
         r"(?:os\.system\s*\(|\beval\s*\(|\bexec\s*\()"),
    Rule("R4", "MEDIUM", "bare except swallows failures — return ok=False instead",
         r"except\s*:"),
    Rule("R5", "MEDIUM", "exception immediately swallowed with pass",
         r"except[^:\n]*:\s*pass"),
    Rule("R6", "MEDIUM", "tool module raises — tools must return ok=False to the agent",
         r"\braise\b", only="/tools/"),
    Rule("R7", "MEDIUM", "unbounded while True — every loop needs a turn or deadline cap",
         r"while\s+True\s*:"),
    Rule("R8", "MEDIUM", "hardcoded absolute local path breaks sandbox isolation",
         r"[\"']/(?:Users|home|tmp)/"),
)


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10)


def python_files() -> List[pathlib.Path]:
    out: List[pathlib.Path] = []
    for name in SCAN_DIRS:
        base = ROOT / name
        if base.is_dir():
            out.extend(sorted(p for p in base.rglob("*.py") if ".venv" not in p.parts))
    return out


def scan_code(paths: List[pathlib.Path]) -> Findings:
    found: Findings = []
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for rule in RULES:
            if rule.only and rule.only not in "/" + rel:
                continue
            pattern = re.compile(rule.pattern)
            for i, line in enumerate(lines):
                if "noqa: robustness" in line or not pattern.search(line):
                    continue
                if rule.needs:
                    window = "\n".join(lines[i:i + rule.window])
                    if rule.needs in window:
                        continue
                found.append((rule.rid, rule.severity, rule.message, f"{rel}:{i + 1}"))
    return found


def scan_hygiene() -> Tuple[Findings, int]:
    found: Findings = []
    if git("check-ignore", "-q", ".env").returncode != 0:
        found.append(("H1", "CRITICAL", ".env is not covered by .gitignore", ".gitignore"))
    if git("ls-files", "--error-unmatch", ".env").returncode == 0:
        found.append(("H2", "CRITICAL", ".env is tracked in git", ".env"))
    if git("check-ignore", "-q", "runs/").returncode != 0:
        found.append(("H3", "MEDIUM", "runs/ should be gitignored", ".gitignore"))

    tracked = [p for p in git("ls-files", "-z").stdout.split("\0") if p]
    # Include new source before staging, but respect ignores (.env, runs, .venv).
    candidates = set(tracked) | set(git("ls-files", "--others", "--exclude-standard", "-z").stdout.split("\0"))
    for rel in sorted(candidates - {""}):
        if rel in SKIP_SECRET_FILES:
            continue
        path = ROOT / rel
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if path.stat().st_size > 2_000_000:  # never read large binaries
            continue
        for i, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if SECRET.search(line):
                found.append(("H4", "CRITICAL", "possible API key committed", f"{rel}:{i}"))
    return found, len(tracked)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true",
                        help="also fail on MEDIUM findings (use after the Test Set freeze)")
    args = parser.parse_args()
    fail_at = 1 if args.strict else 2

    paths = python_files()
    hygiene, tracked_count = scan_hygiene()
    findings = scan_code(paths) + hygiene

    print(f"ROBUSTNESS GATE — {len(paths)} python files, {tracked_count} tracked files, "
          f"{'STRICT' if args.strict else 'NORMAL'} mode")
    if not findings:
        print("OK — no findings.")
        return 0

    findings.sort(key=lambda f: (-RANK[f[1]], f[0], f[3]))
    for rid, sev, msg, loc in findings:
        print(f"  [{sev:<8}] {rid}  {msg}  @ {loc}")
    blocking = [f for f in findings if RANK[f[1]] >= fail_at]
    print(f"{len(blocking)} blocking, {len(findings) - len(blocking)} warning(s).")
    if blocking:
        print("FAILED — fix the blocking findings or add a targeted `# noqa: robustness`.")
        return 1
    print("OK — warnings only (they become blocking under --strict).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
