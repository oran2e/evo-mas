"""Scan synthetic source as data only; never execute its path operations."""
import ast
import hashlib
import json
import sys
from dataclasses import asdict, replace

import pytest

from scripts import robustness_check as gate


def r8_locations(tmp_path, monkeypatch, source, directory="mas"):
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    target = tmp_path / directory / "sample.py"
    target.parent.mkdir(exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return [item[3] for item in gate.scan_code([target]) if item[0] == "R8"]


@pytest.mark.parametrize("root", ["Users", "home", "tmp"])
@pytest.mark.parametrize("form", ["escaped", "adjacent", "multiline", "bytes"])
def test_r8_decoded_literals(tmp_path, monkeypatch, root, form):
    path = "/" + root + "/synthetic/fixture.txt"
    literal = json.dumps(path)
    if form == "escaped":
        literal = literal.replace("/", r"\x2f", 1)
    elif form == "adjacent":
        literal = '"/" ' + json.dumps(path[1:])
    elif form == "multiline":
        literal = '("/"\n' + json.dumps(path[1:]) + ")"
    else:
        literal = "b" + literal.replace("/", r"\x2f", 1)
    source = "value = " + literal + "\n"
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:1"]


@pytest.mark.parametrize("directory", ["mas", "tests"])
def test_r8_keeps_direct_access_and_test_samples(tmp_path, monkeypatch, directory):
    path = json.dumps("/" + "home/synthetic/fixture.txt")
    source = "open(" + path + ")\nrejected_input = " + path + "\n"
    assert r8_locations(tmp_path, monkeypatch, source, directory) == [
        directory + "/sample.py:1", directory + "/sample.py:2",
    ]


def test_r8_deduplicates_legacy_and_ast_hits(tmp_path, monkeypatch):
    path = json.dumps("/" + "tmp/synthetic/fixture.txt")
    assert r8_locations(tmp_path, monkeypatch, "x = [" + path + ", " + path + "]\n") == ["mas/sample.py:1"]


def test_r8_syntax_error_preserves_legacy_detection(tmp_path, monkeypatch):
    source = "broken(\nx = " + json.dumps("/" + "Users/synthetic/fixture.txt") + "\n"
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:2"]


def test_r8_preserves_existing_line_suppression(tmp_path, monkeypatch):
    source = 'x = "\\x2fhome/synthetic/fixture.txt"  # noqa: robustness\n'
    assert r8_locations(tmp_path, monkeypatch, source) == []


@pytest.mark.parametrize("value", ["relative/file.txt", "/homework/file.txt", "message mentions /home/synthetic", ""])
def test_r8_does_not_match_non_path_literal_prefix(tmp_path, monkeypatch, value):
    assert r8_locations(tmp_path, monkeypatch, "x = " + json.dumps(value) + "\n") == []


@pytest.mark.parametrize("marker", [
    '"noqa: robustness"',
    '"# noqa: robustness"',
    'r"# noqa: robustness"',
    'b"# noqa: robustness"',
    'f"# noqa: robustness {name}"',
])
def test_string_marker_cannot_suppress_path_finding(tmp_path, monkeypatch, marker):
    path = json.dumps("/" + "home/synthetic/fixture.txt")
    source = "value = (" + path + ", " + marker + ")\n"
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:1"]


def test_multiline_string_marker_cannot_suppress(tmp_path, monkeypatch):
    path = json.dumps("/" + "tmp/synthetic/fixture.txt")
    source = 'text = """example\n' + path + ' # noqa: robustness\n"""\n'
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:2"]


def test_real_comment_suppresses_only_its_line(tmp_path, monkeypatch):
    path = json.dumps("/" + "home/synthetic/fixture.txt")
    source = "first = " + path + "  # rejected fixture; noqa: robustness\nsecond = " + path + "\n"
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:2"]


@pytest.mark.parametrize("broken", [
    'unfinished = """',
    "unfinished = (",
    'unfinished = "',
    "if True:\n    value = 1\n  value = 2",
])
def test_tokenization_failure_does_not_suppress_findings(tmp_path, monkeypatch, broken):
    path = json.dumps("/" + "home/synthetic/fixture.txt")
    source = "value = " + path + "  # noqa: robustness\n" + broken + "\n"
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:1"]


def test_string_marker_does_not_suppress_other_rules(tmp_path, monkeypatch):
    r8_locations(tmp_path, monkeypatch, 'eval("noqa: robustness")\n')  # scanned text, never executed; noqa: robustness
    findings = gate.scan_code([tmp_path / "mas" / "sample.py"])
    assert [(item[0], item[3]) for item in findings] == [("R3", "mas/sample.py:1")]


def test_r8_fstring_static_prefix(tmp_path, monkeypatch):
    source = 'x = f"\\x2ftmp/{name}"\n'
    assert r8_locations(tmp_path, monkeypatch, source) == ["mas/sample.py:1"]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("severity", [None, "LOW", "MEDIUM", "HIGH", "CRITICAL"])
def test_code_only_excludes_hygiene_and_preserves_threshold(monkeypatch, capsys, strict, severity):
    monkeypatch.setattr(sys, "argv", ["robustness_check", "--code-only"] + (["--strict"] if strict else []))
    monkeypatch.setattr(gate, "python_files", lambda: [])
    findings = [] if severity is None else [("R8", severity, "synthetic finding", "tests/sample.py:1")]
    monkeypatch.setattr(gate, "scan_code", lambda paths: findings.copy())

    def forbidden(*args, **kwargs):
        pytest.fail("code-only entered repository hygiene or Git")

    monkeypatch.setattr(gate, "scan_hygiene", forbidden)
    monkeypatch.setattr(gate, "git", forbidden)
    expected = int(severity is not None and gate.RANK[severity] >= (1 if strict else 2))
    assert gate.main() == expected
    output = capsys.readouterr().out
    assert "CODE-ONLY" in output
    assert "hygiene NOT RUN" in output
    assert "not a full repository gate" in output
    assert "tracked files" not in output
    assert ("synthetic finding" in output) == (severity is not None)


@pytest.mark.parametrize("strict", [False, True])
def test_default_gate_still_combines_hygiene_and_code(monkeypatch, capsys, strict):
    monkeypatch.setattr(sys, "argv", ["robustness_check"] + (["--strict"] if strict else []))
    monkeypatch.setattr(gate, "python_files", lambda: [])
    calls = []

    def hygiene():
        calls.append("hygiene")
        return [("H1", "HIGH", "synthetic hygiene finding", ".gitignore")], 17

    def code(paths):
        calls.append("code")
        return [("R8", "MEDIUM", "synthetic source finding", "tests/sample.py:1")]

    monkeypatch.setattr(gate, "scan_hygiene", hygiene)
    monkeypatch.setattr(gate, "scan_code", code)
    assert gate.main() == 1
    assert calls == ["hygiene", "code"]
    output = capsys.readouterr().out
    assert "17 tracked files" in output
    assert "synthetic hygiene finding" in output
    assert "synthetic source finding" in output
    assert "CODE-ONLY" not in output


def test_invalid_scope_option_fails_before_scanning(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["robustness_check", "--code-onyl"])

    def forbidden(*args, **kwargs):
        pytest.fail("invalid arguments entered scanning")

    monkeypatch.setattr(gate, "python_files", forbidden)
    monkeypatch.setattr(gate, "scan_hygiene", forbidden)
    with pytest.raises(SystemExit) as error:
        gate.main()
    assert error.value.code == 2


def purpose_sample(purpose="rejected-input", case_id="sample", expression=None):
    literal = json.dumps("/" + "home/synthetic/canary.txt")
    line = "    value = " + (expression or literal)
    line += f"  # robustness-purpose: R8 {purpose} {case_id}"
    return "def test_sample():\n" + line + "\n"


def review_sample(source, file="tests/test_sample.py", line=2, **changes):
    review = gate.PurposeReview(
        "R8", "rejected-input", "sample", file, line,
        hashlib.sha256(source.split("\n")[line - 1].removesuffix("\r").encode()).hexdigest(),
        "test_sample", "Synthetic parser fixture, not approval of production samples.",
    )
    return replace(review, **changes)


@pytest.mark.parametrize("purpose", ["rejected-input", "redaction-canary"])
@pytest.mark.parametrize("layout", ["body", "decorator", "nested", "async", "crlf", "multiple"])
def test_purpose_accepts_exact_reviewed_line(purpose, layout):
    source = purpose_sample(purpose)
    line = 2
    if layout == "decorator":
        source = ("@mark(" + json.dumps("/" + "tmp/synthetic") + ")  # "
                  + f"robustness-purpose: R8 {purpose} sample\ndef test_sample():\n    pass\n")
        line = 1
    elif layout == "nested":
        source = "def test_sample():\n    def helper():\n    " + source.splitlines()[1] + "\n"
        line = 3
    elif layout == "async":
        source = "async " + source
    elif layout == "crlf":
        source = source.replace("\n", "\r\n")
    elif layout == "multiple":
        literal = json.dumps("/" + "home/synthetic")
        source = purpose_sample(purpose, expression=f"[{literal}, {literal}]")
    review = review_sample(source, line=line, purpose=purpose)
    result = gate.audit_r8_purposes({review.file: source}, (review,))
    assert not result.rejected
    assert len(result.accepted) == 1
    assert result.accepted[0].reason == "R8_DECLARATION_ACCEPTED"


@pytest.mark.parametrize("change", [
    {"rule": "R1"}, {"purpose": "redaction-canary"}, {"file": "tests/test_other.py"},
    {"line": 3}, {"sha256": "0" * 64}, {"function": "test_other"}, {"rationale": " "},
])
def test_purpose_rejects_stale_registration(change):
    source = purpose_sample()
    result = gate.audit_r8_purposes({"tests/test_sample.py": source}, (review_sample(source, **change),))
    assert not result.accepted
    assert result.rejected[0].reason == "R8_DECLARATION_STALE"


@pytest.mark.parametrize("suffix", [
    "R9 rejected-input sample", "R8 unknown sample", "R8 rejected-input Sample",
    "R8 rejected-input 1sample", "R8 rejected-input " + "a" * 65,
    "R8 rejected-input sample extra", "R8 rejected-input sample # noqa: robustness",
    "R8 rejected-input sample # robustness-purpose: R8 rejected-input second",
])
def test_purpose_rejects_malformed_comment(suffix):
    source = purpose_sample().split("# robustness-purpose:")[0] + "# robustness-purpose: " + suffix + "\n"
    result = gate.audit_r8_purposes({"tests/test_sample.py": source}, (review_sample(source),))
    assert not result.accepted
    assert result.rejected[0].reason == "R8_DECLARATION_INVALID"


@pytest.mark.parametrize("file", ["mas/test_sample.py", "tests/sub/test_sample.py", "tests/sample.py", "../tests/test_sample.py"])
def test_purpose_rejects_scope(file):
    source = purpose_sample()
    result = gate.audit_r8_purposes({file: source}, (review_sample(source, file=file),))
    assert result.rejected[0].reason == "R8_DECLARATION_SCOPE"
    assert not result.accepted


@pytest.mark.parametrize("kind", ["missing", "no-hit", "standalone", "previous", "outside-test", "cross-line"])
def test_purpose_rejects_unbound(kind):
    source = purpose_sample()
    if kind == "no-hit":
        source = source.replace("/" + "home/", "relative/")
    elif kind == "standalone":
        source = "def test_sample():\n    # robustness-purpose: R8 rejected-input sample\n    pass\n"
    elif kind == "previous":
        source = "def test_sample():\n    # robustness-purpose: R8 rejected-input sample\n" + source.split("  #")[0].split("\n")[1] + "\n"
    elif kind == "outside-test":
        source = source.replace("test_sample", "helper")
    elif kind == "cross-line":
        source = 'def test_sample():\n    value = ("/"\n        "home/synthetic")  # robustness-purpose: R8 rejected-input sample\n'
    reviews = () if kind == "missing" else (review_sample(source),)
    result = gate.audit_r8_purposes({"tests/test_sample.py": source}, reviews)
    assert not result.accepted
    assert result.rejected[0].reason == "R8_DECLARATION_UNBOUND"


@pytest.mark.parametrize("broken", ['unfinished = """', "unfinished = (", 'unfinished = "', "if :", "x = \x00"])
def test_purpose_bad_source_fails_closed(broken):
    source = purpose_sample() + broken + "\n"
    result = gate.audit_r8_purposes({"tests/test_sample.py": source}, (review_sample(source),))
    assert not result.accepted
    assert result.rejected[0].reason == "R8_DECLARATION_INVALID"


@pytest.mark.parametrize("prefix", ["", "b", "f", "r"])
def test_purpose_string_markers_are_not_declarations(prefix):
    source = 'value = ' + prefix + '"# robustness-purpose: R8 rejected-input sample"\n'
    assert gate.audit_r8_purposes({"tests/test_sample.py": source}) == gate.PurposeAudit((), ())


def test_purpose_multiline_string_marker_is_not_declaration():
    source = 'value = """example\n# robustness-purpose: R8 rejected-input sample\n"""\n'
    assert gate.audit_r8_purposes({"tests/test_sample.py": source}) == gate.PurposeAudit((), ())


@pytest.mark.parametrize("duplicate_registry", [False, True])
def test_purpose_duplicate_ids_never_first_wins(duplicate_registry):
    source = purpose_sample()
    review = review_sample(source)
    sources = {review.file: source}
    reviews = (review, review) if duplicate_registry else (review,)
    if not duplicate_registry:
        sources["tests/test_second.py"] = source
    result = gate.audit_r8_purposes(sources, reviews)
    assert not result.accepted
    assert len(result.rejected) == len(sources)
    assert result.rejected[0].reason == "R8_DECLARATION_DUPLICATE"


@pytest.mark.parametrize("operation", ["open", "pathlib.Path", "eval", "subprocess.run"])
def test_purpose_does_not_execute_or_suppress(tmp_path, monkeypatch, operation):
    literal = json.dumps("/" + "home/synthetic/canary.txt")
    source = purpose_sample(expression=operation + "(" + literal + ")")
    target = tmp_path / "tests" / "test_sample.py"
    target.parent.mkdir()
    target.write_text(source)
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    before = gate.scan_code([target])

    def forbidden(*args, **kwargs):
        pytest.fail("audit attempted file access or source execution")

    with monkeypatch.context() as patch:
        patch.setattr("builtins.open", forbidden)
        patch.setattr("builtins.exec", forbidden)
        patch.setattr("builtins.eval", forbidden)
        patch.setattr(gate.pathlib.Path, "open", forbidden)
        patch.setattr(gate.subprocess, "run", forbidden)
        result = gate.audit_r8_purposes({"tests/test_sample.py": source}, (review_sample(source),))
    assert result.accepted and not result.rejected
    assert gate.scan_code([target]) == before
    assert ("R8", "MEDIUM") in [(item[0], item[1]) for item in before]
    if operation in {"eval", "subprocess.run"}:
        assert ("R3" if operation == "eval" else "R1") in [item[0] for item in before]
    serialized = json.dumps(asdict(result))
    assert "canary.txt" not in serialized
    assert "/" + "home/" not in serialized
    assert "rationale" not in serialized


@pytest.mark.parametrize("invalid", ["extra", "unknown-rule", "unknown-purpose"])
def test_invalid_duplicate_also_blocks_valid_declaration(invalid):
    source = purpose_sample()
    other = source.rstrip() + " extra\n"
    if invalid == "unknown-rule":
        other = source.replace("R8 rejected", "R9 rejected")
    elif invalid == "unknown-purpose":
        other = source.replace("rejected-input", "unknown")
    result = gate.audit_r8_purposes(
        {"tests/test_sample.py": source, "tests/test_second.py": other}, (review_sample(source),),
    )
    assert not result.accepted
    assert [note.reason for note in result.rejected] == [
        "R8_DECLARATION_DUPLICATE", "R8_DECLARATION_INVALID",
    ]


@pytest.mark.parametrize("registered_function", ["test_inner", "test_sample"])
def test_nested_decorator_binds_decorated_function(registered_function):
    source = ("def test_sample():\n    @mark(" + json.dumps("/" + "home/synthetic")
              + ")  # robustness-purpose: R8 rejected-input sample\n"
              + "    def test_inner():\n        pass\n")
    result = gate.audit_r8_purposes(
        {"tests/test_sample.py": source}, (review_sample(source, function=registered_function),),
    )
    assert bool(result.accepted) == (registered_function == "test_inner")
    if result.rejected:
        assert result.rejected[0].reason == "R8_DECLARATION_STALE"


def test_rejection_output_does_not_echo_unknown_purpose_or_absolute_file():
    source = purpose_sample().replace("rejected-input", "sensitive-canary-value")
    result = gate.audit_r8_purposes({"/" + "home/synthetic/secret.py": source})
    output = json.dumps(asdict(result))
    assert "sensitive-canary-value" not in output
    assert "secret.py" not in output
    assert result.rejected[0].file == "<out-of-scope>"


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("kind", ["missing", "stale", "malformed", "scope", "duplicate", "noqa", "accepted"])
def test_purpose_cli_real_scan(tmp_path, monkeypatch, capsys, strict, kind):
    source = purpose_sample()
    rel = "mas/test_sample.py" if kind == "scope" else "tests/test_sample.py"
    reviews = (review_sample(source, file=rel),)
    expected = {
        "missing": "UNBOUND", "stale": "STALE", "malformed": "INVALID",
        "scope": "SCOPE", "duplicate": "DUPLICATE", "noqa": "INVALID",
    }
    if kind == "missing":
        reviews = ()
    elif kind == "stale":
        reviews = (replace(reviews[0], sha256="0" * 64),)
    elif kind in {"malformed", "noqa"}:
        source = source.rstrip() + (" sensitive-canary-text" if kind == "malformed" else " # noqa: robustness") + "\n"
    target = tmp_path / rel
    target.parent.mkdir()
    target.write_text(source, encoding="utf-8")
    if kind == "duplicate":
        (target.parent / "test_second.py").write_text(source, encoding="utf-8")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    monkeypatch.setattr(gate, "R8_PURPOSE_REVIEWS", reviews, raising=False)
    monkeypatch.setattr(sys, "argv", ["robustness_check", "--code-only"] + (["--strict"] if strict else []))

    def forbidden(*args, **kwargs):
        pytest.fail("code-only entered hygiene, Git or source execution")

    monkeypatch.setattr(gate, "scan_hygiene", forbidden)
    monkeypatch.setattr(gate, "git", forbidden)
    monkeypatch.setattr(gate.subprocess, "run", forbidden)
    assert gate.main() == (int(strict) if kind == "accepted" else 1)
    output = capsys.readouterr().out
    assert "hygiene NOT RUN" in output
    assert "canary.txt" not in output
    assert "sensitive-canary-text" not in output
    assert "Synthetic parser fixture" not in output
    if kind == "accepted":
        assert "[HIGH" not in output
        assert "[purpose=rejected-input; id=sample]" in output
    else:
        assert "[HIGH" in output
        assert "R8_DECLARATION_" + expected[kind] in output
        assert "[purpose=" not in output
        assert "add a targeted" not in output
    assert ("[MEDIUM" in output) == (kind != "noqa")


def test_purpose_scan_uses_one_read_and_preserves_other_rules(tmp_path, monkeypatch):
    operation = "eval"
    source = purpose_sample(expression=operation + "(" + json.dumps("/" + "home/synthetic/canary.txt") + ")")
    target = tmp_path / "tests" / "test_sample.py"
    target.parent.mkdir()
    target.write_text(source, encoding="utf-8")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    monkeypatch.setattr(gate, "R8_PURPOSE_REVIEWS", (review_sample(source),), raising=False)
    read_text = gate.pathlib.Path.read_text
    reads = []

    def read_once(path, *args, **kwargs):
        assert path == target and not reads
        reads.append(path)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(gate.pathlib.Path, "read_text", read_once)
    findings = gate.scan_code([target])
    assert len(reads) == 1
    assert [(f[0], f[1]) for f in findings] == [("R3", "HIGH"), ("R8", "MEDIUM")]
    assert "purpose=" not in findings[0][2]
    assert "[purpose=rejected-input; id=sample]" in findings[1][2]


def test_purpose_cli_default_includes_declaration_high(tmp_path, monkeypatch, capsys):
    target = tmp_path / "tests" / "test_sample.py"
    target.parent.mkdir()
    target.write_text(purpose_sample(), encoding="utf-8")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    monkeypatch.setattr(gate, "R8_PURPOSE_REVIEWS", (), raising=False)
    monkeypatch.setattr(gate, "scan_hygiene", lambda: ([("H3", "MEDIUM", "synthetic hygiene", ".gitignore")], 1))
    monkeypatch.setattr(sys, "argv", ["robustness_check"])
    assert gate.main() == 1
    output = capsys.readouterr().out
    assert "R8_DECLARATION_UNBOUND" in output
    assert "synthetic hygiene" in output
    assert "1 blocking, 2 warning(s)" in output


def test_purpose_production_registry_matches_reviewed_source():
    reviews = gate.R8_PURPOSE_REVIEWS
    assert [review.case_id for review in reviews] == [
        "git-remote-local-rejected", "manifest-absolute-path-rejected",
        "workspace-absolute-path-rejected", "markdown-absolute-path-rejected",
        "backend-exception-redacted", "backend-stderr-redacted",
    ]
    sources = {review.file: (gate.ROOT / review.file).read_text(encoding="utf-8")
               for review in reviews}
    audit = gate.audit_r8_purposes(sources, reviews)
    assert not audit.rejected
    assert [note.case_id for note in audit.accepted] == [
        review.case_id for review in sorted(reviews, key=lambda item: (item.file, item.line))
    ]
    findings = gate.scan_code([gate.ROOT / name for name in sources])
    assert [(finding[0], finding[1]) for finding in findings] == [("R8", "MEDIUM")] * 6
    by_location = {finding[3]: finding for finding in findings}
    reviewed_locations = {f"{review.file}:{review.line}" for review in reviews}
    for review in reviews:
        finding = by_location[f"{review.file}:{review.line}"]
        assert f"[purpose={review.purpose}; id={review.case_id}]" in finding[2]
    unreviewed = [finding for finding in findings if finding[3] not in reviewed_locations]
    assert not unreviewed


@pytest.mark.parametrize("review", gate.R8_PURPOSE_REVIEWS, ids=lambda review: review.case_id)
@pytest.mark.parametrize("change", ["content", "line", "function"])
def test_purpose_production_review_requires_reapproval_after_change(change, review):
    source = (gate.ROOT / review.file).read_text(encoding="utf-8")
    if change == "content":
        lines = source.splitlines(keepends=True)
        lines[review.line - 1] = lines[review.line - 1].replace(
            "# robustness-purpose:", " # robustness-purpose:", 1)
        ast.parse("".join(lines))  # Change the hash without invalidating decorator syntax.
        source = "".join(lines)
    elif change == "line":
        source = "\n" + source
    else:
        source = source.replace(f"def {review.function}(", "def test_review_changed(")
    audit = gate.audit_r8_purposes({review.file: source}, gate.R8_PURPOSE_REVIEWS)
    in_file = [item for item in gate.R8_PURPOSE_REVIEWS if item.file == review.file]
    stale = {
        item.case_id for item in in_file
        if change == "line" or (change == "function" and item.function == review.function)
        or (change == "content" and item.case_id == review.case_id)
    }
    assert {note.case_id for note in audit.rejected} == stale
    assert all(note.reason == "R8_DECLARATION_STALE" for note in audit.rejected)
    assert {note.case_id for note in audit.accepted} == {item.case_id for item in in_file} - stale
