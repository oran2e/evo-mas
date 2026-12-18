#!/usr/bin/env python3
"""Repository robustness gate — stdlib only, no third-party imports.

It turns the contracts in ``docs/architecture.md`` into machine-checkable rules,
so robustness is enforced by CI from the first line of application code rather
than reviewed by hand once, at the end.

    python scripts/robustness_check.py            # CRITICAL / HIGH fail the build
    python scripts/robustness_check.py --strict   # MEDIUM also fails (use at the freeze line)
    python scripts/robustness_check.py --code-only --strict  # source rules only; hygiene NOT RUN

``--code-only`` scans Python source in SCAN_DIRS without invoking Git or hygiene.
It is not a full repository gate; findings retain the same severity thresholds.

Suppress a single line with ``# noqa: robustness``. New rules should be added here,
not to a prose checklist.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import pathlib
import re
import subprocess
import sys
import tokenize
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


def absolute_literal_lines(source: str) -> set[int]:
    """Add decoded literal hits without executing source or inferring path usage.

    Retain the line scanner separately, including when Python parsing fails.
    This is not data-flow analysis: runtime joins and variable values are unknown.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return set()
    prefix = re.compile(r"/(?:Users|home|tmp)/")
    hits: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant):
            continue
        value = node.value
        if isinstance(value, bytes):
            value = value.decode("latin-1")
        if isinstance(value, str) and prefix.match(value):
            hits.add(node.lineno)
    return hits


def suppression_lines(source: str) -> set[int]:
    """Honor only actual comment tokens; failed tokenization grants no suppression.

    A declaration is still a reviewer assertion, not proof of safe path usage.
    Preserve existing comment wording and same-line scope for all source rules.
    """
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, SyntaxError):
        return set()
    if any(token.type == tokenize.ERRORTOKEN for token in tokens):
        return set()
    return {
        token.start[0] for token in tokens
        if token.type == tokenize.COMMENT and "noqa: robustness" in token.string
    }


@dataclass(frozen=True)
class PurposeReview:
    """Reviewed binding data; declarations never suppress source findings."""

    rule: str
    purpose: str
    case_id: str
    file: str
    line: int
    sha256: str
    function: str
    rationale: str


@dataclass(frozen=True)
class PurposeNote:
    rule: str
    file: str
    line: int
    purpose: str
    case_id: str
    reason: str


@dataclass(frozen=True)
class PurposeAudit:
    accepted: tuple[PurposeNote, ...]
    rejected: tuple[PurposeNote, ...]


# Add entries only after individual source review; never auto-refresh hashes.
R8_PURPOSE_REVIEWS: tuple[PurposeReview, ...] = (
    PurposeReview(
        rule="R8", purpose="rejected-input", case_id="git-remote-local-rejected",
        file="tests/test_git_publish.py", line=78,
        sha256="9a88af2036fba76bea8bfcf2d71fb0b9a59a9a0edcc4a6f9de70d56af8b38c37",
        function="test_remote_allowlist",
        rationale=(
            "Reviewed 2026-12-03: constructor rejects remote before file access or "
            "credential validation; test asserts exact ValueError, no os.open, "
            "approval or Git call, and no export directory."
        ),
    ),
    PurposeReview(
        rule="R8", purpose="rejected-input", case_id="manifest-absolute-path-rejected",
        file="tests/test_platform_eval.py", line=124,
        sha256="6e133a2e4b9fe10a0d91a5ff5907fc36fb303f82fdcd7ec9b21eaa9426962b32",
        function="test_manifest_rejects_invalid_or_overlapping_tasks",
        rationale=(
            "Reviewed 2026-12-03: load_manifest reads only the supplied synthetic manifest; "
            "_safe_name rejects slash-containing names before Path suffix evaluation. "
            "Test asserts ValueError, one manifest io.open and no builtins.open, os.open, "
            "Path.stat or Path.lstat calls; not syscall-level isolation."
        ),
    ),
    PurposeReview(
        rule="R8", purpose="rejected-input", case_id="workspace-absolute-path-rejected",
        file="tests/test_platform_tools.py", line=58,
        sha256="e227b6d6550c4eedb4b6f4409e8b77300c4663ef6e21793e05b2ca85d7d1b39d",
        function="test_paths_rejected_before_backend",
        rationale=(
            "Reviewed 2026-12-03: all three absolute samples are rejected by name validation; "
            "python_run rejects the txt sample earlier by suffix. Four tool variants assert "
            "exact INVALID_PATH, no _path traversal, os.open or execution backend call. "
            "Guards apply after synthetic workspace initialization; not syscall-level isolation."
        ),
    ),
    PurposeReview(
        rule="R8", purpose="rejected-input", case_id="markdown-absolute-path-rejected",
        file="tests/test_triage_eval.py", line=247,
        sha256="b64efa690b77fa0e087130ec7d184c2a6f1c3fbb0aeb6391100c788017fc0bd8",
        function="test_markdown_tools_reject_unsafe_paths",
        rationale=(
            "Reviewed 2026-12-03: MarkdownTools rejects slash-containing read/write names "
            "via _safe_name before Path suffix evaluation or parent dispatch. Test asserts "
            "exact INVALID_PATH and TOOL_NOT_ALLOWED with no parent dispatch; fs_list "
            "delegates separately and rejects traversal. Not syscall-level isolation."
        ),
    ),
    PurposeReview(
        rule="R8", purpose="redaction-canary", case_id="backend-exception-redacted",
        file="tests/test_platform_tools.py", line=224,
        sha256="69fff21ac4e5ab7c2b3f061eb62e90bd693148a7d77351672de1d0d9eddae619",
        function="test_backend_errors_do_not_leak",
        rationale=(
            "Reviewed 2026-12-04: synthetic exception text is raised by three injected hooks, "
            "never used as a file target. Dispatch maps RuntimeError to BACKEND_ERROR; "
            "test asserts failed status, empty stdout and exact fixed stderr for each hook. "
            "Offline redaction contract, not real backend or system isolation acceptance."
        ),
    ),
    PurposeReview(
        rule="R8", purpose="redaction-canary", case_id="backend-stderr-redacted",
        file="tests/test_platform_tools.py", line=234,
        sha256="a55ef20f01084548915880bec2b42498204f3a85a37b13a56f3d8eb0427c7131",
        function="test_backend_errors_do_not_leak",
        rationale=(
            "Reviewed 2026-12-04: synthetic stderr is returned by an injected Python hook, "
            "never used as a file target. _backend_result maps non-allowlisted stderr to "
            "BACKEND_FAILED; test checks the complete result including preserved stdout. "
            "This does not sanitize stdout or prove real backend isolation."
        ),
    ),
)

_PURPOSE_MARKER = "robustness-purpose:"
_PURPOSE_COMMENT = re.compile(
    r"# robustness-purpose: R8 (rejected-input|redaction-canary) ([a-z][a-z0-9-]{0,63})"
)


def audit_r8_purposes(sources: dict[str, str], reviews: tuple[PurposeReview, ...] = ()) -> PurposeAudit:
    """Audit source strings without file I/O, imports, execution or finding suppression.

    Hash the entire physical line excluding its CR/LF terminator. String markers
    are not declarations. Lexically broken files use conservative line recovery
    solely for rejection. The caller owns registry selection and CLI reporting.
    """
    candidates: list[PurposeNote] = []
    registry: dict[str, list[PurposeReview]] = {}
    for review in reviews:
        registry.setdefault(review.case_id, []).append(review)
    for rel, source in sorted(sources.items()):
        # Never echo an absolute/ambiguous input path or arbitrary marker text.
        safe_rel = rel if re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)*\.py", rel) else "<out-of-scope>"
        lines = source.split("\n")
        tokens = []
        tree = None
        valid = True
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
            valid = not any(t.type == tokenize.ERRORTOKEN for t in tokens)
            tree = ast.parse(source)
        except (tokenize.TokenError, SyntaxError, ValueError, RecursionError):
            valid = False
        comments = [(t.start[0], t.start[1], t.string) for t in tokens
                    if t.type == tokenize.COMMENT and _PURPOSE_MARKER in t.string]
        if not valid:
            comments = [(i, line.index("#"), line[line.index("#"):].rstrip("\r"))
                        for i, line in enumerate(lines, 1)
                        if "#" in line and _PURPOSE_MARKER in line[line.index("#"):]]
        hits = absolute_literal_lines(source) if valid else set()
        pattern = re.compile(next(rule.pattern for rule in RULES if rule.rid == "R8"))
        hits.update(i for i, line in enumerate(lines, 1) if pattern.search(line))
        hits.difference_update(suppression_lines(source))
        functions = [node for node in ast.walk(tree)
                     if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and node.name.startswith("test_")] if tree is not None else []
        for lineno, column, comment in comments:
            match = _PURPOSE_COMMENT.fullmatch(comment)
            identity = re.match(
                r"# robustness-purpose: \S+ (\S+) ([a-z][a-z0-9-]{0,63})(?=\s|$)",
                comment,
            )
            purpose, case_id = identity.groups() if identity else ("", "")
            if purpose not in {"rejected-input", "redaction-canary"}:
                purpose = ""
            reason = "R8_DECLARATION_ACCEPTED"
            if not valid or not match:
                reason = "R8_DECLARATION_INVALID"
            elif not re.fullmatch(r"tests/test_[A-Za-z0-9_]+\.py", rel):
                reason = "R8_DECLARATION_SCOPE"
            else:
                code_before = any(
                    t.type not in {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE,
                                   tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}
                    and t.end[0] == lineno and t.end[1] <= column
                    for t in tokens
                )
                owners = [node for node in functions
                          if min([node.lineno] + [d.lineno for d in node.decorator_list])
                          <= lineno <= node.end_lineno]
                decorated = [node for node in functions if any(
                    decorator.lineno <= lineno <= decorator.end_lineno
                    for decorator in node.decorator_list
                )]
                owner = (max(decorated, key=lambda n: n.lineno).name if decorated else
                         min(owners, key=lambda n: n.lineno).name if owners else None)
                registered = registry.get(case_id, [])
                if not code_before or lineno not in hits or owner is None or not registered:
                    reason = "R8_DECLARATION_UNBOUND"
                elif len(registered) != 1:
                    reason = "R8_DECLARATION_DUPLICATE"
                else:
                    review = registered[0]
                    digest = hashlib.sha256(lines[lineno - 1].removesuffix("\r").encode("utf-8")).hexdigest()
                    if (review.rule, review.purpose, review.file, review.line,
                        review.sha256, review.function) != (
                        "R8", purpose, rel, lineno, digest, owner
                    ) or not review.rationale.strip():
                        reason = "R8_DECLARATION_STALE"
            candidates.append(PurposeNote("R8", safe_rel, lineno, purpose, case_id, reason))
    counts: dict[str, int] = {}
    for note in candidates:
        if note.case_id:
            counts[note.case_id] = counts.get(note.case_id, 0) + 1
    accepted, rejected = [], []
    for note in candidates:
        if note.reason == "R8_DECLARATION_ACCEPTED" and counts[note.case_id] > 1:
            note = PurposeNote(note.rule, note.file, note.line, note.purpose,
                               note.case_id, "R8_DECLARATION_DUPLICATE")
        (accepted if note.reason == "R8_DECLARATION_ACCEPTED" else rejected).append(note)
    return PurposeAudit(tuple(sorted(accepted, key=lambda note: (note.file, note.line))),
                        tuple(sorted(rejected, key=lambda note: (note.file, note.line))))


def scan_code(paths: List[pathlib.Path]) -> Findings:
    found: Findings = []
    sources: dict[str, str] = {}
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        source = path.read_text(encoding="utf-8", errors="ignore")
        sources[rel] = source
        lines = source.splitlines()
        literal_lines = absolute_literal_lines(source)
        suppressed = suppression_lines(source)
        for rule in RULES:
            if rule.only and rule.only not in "/" + rel:
                continue
            pattern = re.compile(rule.pattern)
            for i, line in enumerate(lines):
                matched = pattern.search(line) or (rule.rid == "R8" and i + 1 in literal_lines)
                if i + 1 in suppressed or not matched:
                    continue
                if rule.needs:
                    window = "\n".join(lines[i:i + rule.window])
                    if rule.needs in window:
                        continue
                found.append((rule.rid, rule.severity, rule.message, f"{rel}:{i + 1}"))
    # Audit the same source reads, across the entire collection for duplicate IDs.
    audit = audit_r8_purposes(sources, R8_PURPOSE_REVIEWS)
    notes = {f"{note.file}:{note.line}": note for note in audit.accepted}
    annotated: Findings = []
    for rid, severity, message, location in found:
        if rid == "R8" and location in notes:
            note = notes[location]
            message += f" [purpose={note.purpose}; id={note.case_id}]"
        annotated.append((rid, severity, message, location))
    annotated.extend(
        (note.reason, "HIGH", "invalid R8 purpose declaration", f"{note.file}:{note.line}")
        for note in audit.rejected
    )
    return annotated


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
    parser.add_argument("--code-only", action="store_true",
                        help="scan Python source rules only; hygiene NOT RUN (not a full repository gate)")
    args = parser.parse_args()
    fail_at = 1 if args.strict else 2

    paths = python_files()
    if args.code_only:
        findings = scan_code(paths)
        print(f"ROBUSTNESS CODE-ONLY — {len(paths)} python files, "
              f"{'STRICT' if args.strict else 'NORMAL'} mode; "
              "hygiene NOT RUN; not a full repository gate")
    else:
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
        if any(f[0].startswith("R8_DECLARATION_") for f in blocking):
            print("FAILED — correct rejected purpose declarations and review their bindings; "
                  "purpose notes never waive findings.")
        else:
            print("FAILED — fix the blocking findings or add a targeted `# noqa: robustness`.")
        return 1
    print("OK — warnings only (they become blocking under --strict).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
