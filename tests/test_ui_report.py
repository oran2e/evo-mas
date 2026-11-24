"""Synthetic report tests for safe export; read neither historical run files nor environment configuration."""
import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import export_ui_report as exporter

COMMIT = "a1" * 20
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def report():
    return {
        "schema_version": 2, "backend": "live", "split": "development",
        "started_at": "2026-11-19T12:30:00+00:00", "elapsed_s": 2.5,
        "tasks": [{
            "id": "task-01", "family": "file_edit", "repetition": 0,
            "passed": True, "crashed": False, "calls": 2, "tokens": 15,
            "known_tokens": 15, "usage_complete": True, "elapsed_s": 1.5,
            "failure_class": None,
        }],
        "aggregate": {
            "total_tasks": 1, "passed_tasks": 1, "Turns": 2, "Tokens": 15,
            "KnownTokens": 15, "UsageComplete": True, "failure_counts": {},
        },
    }


def write_report(tmp_path, report):
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return path


def invoke(source, target, commit=COMMIT):
    return exporter.main(["--report", str(source), "--out", str(target), "--commit", commit])


def assert_safe_failure(capsys):
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == exporter.ERROR_MESSAGE + "\n"


@pytest.mark.parametrize("linked_side", ["input", "output"])
def test_stable_symlink_ancestor_is_not_rejected(tmp_path, report, capsys, linked_side):
    # Only the final component is checked; trusted stable ancestors are a precondition.
    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    source = write_report(real if linked_side == "input" else tmp_path, report)
    if linked_side == "input":
        source = alias / source.name
    target = (alias if linked_side == "output" else tmp_path) / "out.json"
    before = source.read_bytes()
    assert invoke(source, target) == 0
    assert json.loads(target.read_text()) == exporter.project_report(report, COMMIT)
    assert source.read_bytes() == before
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize("reuse_temporary_name", [False, True])
def test_untrusted_parent_switch_characterizes_unpinned_paths(
    tmp_path, report, capsys, monkeypatch, reuse_temporary_name,
):
    # Deliberately violate the trust precondition in a private synthetic directory.
    # This records a limitation, not a required security guarantee or a race fix.
    source = write_report(tmp_path, report)
    before = source.read_bytes()
    parent, moved = tmp_path / "output", tmp_path / "original-output"
    parent.mkdir()
    target = parent / "out.json"
    target.write_bytes(b"original output\n")
    real_fsync = exporter.os.fsync
    captured = []
    foreign = b"synthetic unrelated file\n"

    def switch_parent(descriptor):
        real_fsync(descriptor)
        temporary, = parent.glob(".ui-report-*.tmp")
        captured.append(temporary.name)
        parent.rename(moved)
        parent.mkdir()
        target.write_bytes(b"replacement directory output\n")
        if reuse_temporary_name:
            (parent / temporary.name).write_bytes(foreign)

    with monkeypatch.context() as patch:
        patch.setattr(exporter.os, "fsync", switch_parent)
        status = invoke(source, target)
    assert len(captured) == 1
    assert source.read_bytes() == before
    assert (moved / "out.json").read_bytes() == b"original output\n"
    assert json.loads((moved / captured[0]).read_text()) == exporter.project_report(report, COMMIT)
    assert not list(parent.glob(".ui-report-*.tmp"))
    if reuse_temporary_name:
        assert status == 0
        assert target.read_bytes() == foreign
        assert capsys.readouterr() == ("", "")
    else:
        assert status == 1
        assert target.read_bytes() == b"replacement directory output\n"
        assert_safe_failure(capsys)


def test_help_states_directory_trust_precondition(capsys):
    with pytest.raises(SystemExit) as stopped:
        exporter.main(["--help"])
    assert stopped.value.code == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert "父目录及祖先须可信且稳定" in output.out
    assert "不保证目录竞态或断电持久性" in output.out


def test_projection_whitelist_and_fixed_gates(report):
    secret = "PRIVATE_SENTINEL_秘密 /private/path <script>alert(1)</script>"
    for record in (report, report["tasks"][0], report["aggregate"]):
        for key in ("trace", "transcript", "errors", "path", "output", "workspace",
                    "notice", "unknown", "model", "source", "commit"):
            record[key] = {"nested": secret}
        record["gates"] = [{"status": "passed", "detail": secret}]
    result = exporter.project_report(report, COMMIT)
    assert secret not in json.dumps(result, ensure_ascii=False)
    assert set(result) == {
        "schema_version", "source", "budget", "evaluation_protocol", "summary", "tasks", "gates", "notice",
    }
    assert set(result["source"]) == {"commit", "backend", "token_source", "split", "started_at"}
    assert set(result["summary"]) == {
        "total", "passed", "calls", "tokens", "known_tokens", "usage_complete", "elapsed_s", "failures",
    }
    assert set(result["tasks"][0]) == {
        "id", "family", "repetition", "passed", "crashed", "calls", "tokens",
        "usage_complete", "elapsed_s", "failure_class",
    }
    assert result["source"]["commit"] == COMMIT
    assert result["notice"] == exporter.NOTICE
    assert "由操作者" in result["notice"] and "非签名证据" in result["notice"]
    assert {gate["id"]: gate["status"] for gate in result["gates"]} == {
        "baseline": "pending", "docker": "blocked", "multi-agent": "pending", "memory": "pending",
    }
    assert result["gates"][0]["detail"] == "已导入不等于验收通过"


@pytest.mark.parametrize("scope,field", [
    ("task", "tokens"), ("task", "usage_complete"),
    ("aggregate", "Tokens"), ("aggregate", "UsageComplete"),
])
@pytest.mark.parametrize("missing", [True, False])
def test_incomplete_usage_is_unknown(report, scope, field, missing):
    record = report["tasks"][0] if scope == "task" else report["aggregate"]
    if missing:
        record.pop(field)
    else:
        record[field] = None if field in {"tokens", "Tokens"} else False
    result = exporter.project_report(report, COMMIT)
    assert result["summary"]["tokens"] is None
    assert result["summary"]["usage_complete"] is False
    assert result["summary"]["known_tokens"] == 15
    if scope == "task":
        assert result["tasks"][0]["tokens"] is None
        assert result["tasks"][0]["usage_complete"] is False


@pytest.mark.parametrize("source", sorted(exporter.TOKEN_SOURCES))
def test_token_source_is_preserved(report, source):
    report["token_source"] = source
    assert exporter.project_report(report, COMMIT)["source"]["token_source"] == source


@pytest.mark.parametrize("backend", sorted(exporter.BACKENDS))
def test_missing_token_source_is_not_inferred(report, backend):
    report["backend"] = backend
    assert exporter.project_report(report, COMMIT)["source"]["token_source"] == "unknown"


@pytest.mark.parametrize("source", [None, True, 1, [], {}, "PRIVATE_SENTINEL", "<script>"])
def test_invalid_token_source_fails_closed(report, source, tmp_path, capsys):
    report["token_source"] = source
    target = tmp_path / "out.json"
    assert invoke(write_report(tmp_path, report), target) == 1
    assert not target.exists()
    assert_safe_failure(capsys)


BUDGET_COUNTS = (
    "max_turns", "max_calls", "max_tokens", "max_repairs", "max_output_tokens", "stall_limit",
)


@pytest.mark.parametrize("mode", ["missing", "null", "empty"])
def test_missing_budget_is_unknown(report, mode):
    if mode != "missing":
        report["budget"] = None if mode == "null" else {}
    budget = exporter.project_report(report, COMMIT)["budget"]
    assert set(budget) == set(BUDGET_COUNTS) | {"feedback_mode", "multi_agent"}
    assert all(value is None for value in budget.values())


@pytest.mark.parametrize("field", BUDGET_COUNTS)
@pytest.mark.parametrize("value", [None, 0, 7, exporter.MAX_SAFE_INTEGER])
def test_budget_counts_preserved(report, field, value):
    report["budget"] = {field: value, "transcript": {"private": "PRIVATE_SENTINEL"}}
    result = exporter.project_report(report, COMMIT)
    assert result["budget"][field] == value
    assert "PRIVATE_SENTINEL" not in json.dumps(result)


@pytest.mark.parametrize("field", BUDGET_COUNTS)
@pytest.mark.parametrize("value", [True, False, -1, 1.5, "8", [], {}, 2**53])
def test_invalid_budget_counts_fail_closed(report, field, value, tmp_path, capsys):
    report["budget"] = {field: value}
    target = tmp_path / "out.json"
    assert invoke(write_report(tmp_path, report), target) == 1
    assert not target.exists()
    assert_safe_failure(capsys)


@pytest.mark.parametrize("field,values", [
    ("feedback_mode", [None, "plain", "structured"]), ("multi_agent", [None, False, True]),
])
def test_budget_modes_preserved(report, field, values):
    for value in values:
        report["budget"] = {field: value}
        projected = exporter.project_report(report, COMMIT)["budget"][field]
        assert projected == value and type(projected) is type(value)


@pytest.mark.parametrize("field,value", [
    ("feedback_mode", "PRIVATE_SENTINEL"), ("feedback_mode", False),
    ("feedback_mode", []), ("multi_agent", 0), ("multi_agent", "false"),
    ("multi_agent", {}),
])
def test_invalid_budget_modes_rejected(report, field, value):
    report["budget"] = {field: value}
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("value", [False, 0, [], "PRIVATE_SENTINEL"])
def test_invalid_budget_object_rejected(report, value):
    report["budget"] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


PROTOCOL_FIELDS = (
    "schema_version", "strategy", "split", "split_task_count", "task_disjoint",
    "family_disjoint", "template_disjoint", "all_splits_nonempty",
)


@pytest.mark.parametrize("mode", ["missing", "null", "empty"])
def test_protocol_unknown_is_not_inferred(report, mode):
    if mode != "missing":
        report["evaluation_protocol"] = None if mode == "null" else {}
    assert exporter.project_report(report, COMMIT)["evaluation_protocol"] == dict.fromkeys(PROTOCOL_FIELDS)


def test_protocol_whitelist_preserves_declarations_without_unlocking(report):
    protocol = dict(zip(PROTOCOL_FIELDS, [
        2, "within_family_stratified", "development", 5, True, False, None, True,
    ]))
    report["evaluation_protocol"] = {**protocol, **{key: "PRIVATE_SENTINEL" for key in (
        "manifest_name", "manifest_sha256", "seed", "warnings", "counts", "family_coverage",
        "family_overlap", "empty_splits", "underpopulated_families", "heldout_lock_notice",
        "heldout_locked", "gates", "unknown",
    )}}
    result = exporter.project_report(report, COMMIT)
    assert result["evaluation_protocol"] == protocol
    assert "PRIVATE_SENTINEL" not in json.dumps(result)
    assert all(gate["status"] != "passed" for gate in result["gates"])
    # Split task count is a declaration, not aggregate.total (which includes repetitions).
    assert result["summary"]["total"] == 1


@pytest.mark.parametrize("field", PROTOCOL_FIELDS)
def test_protocol_explicit_null_preserved(report, field):
    report["evaluation_protocol"] = {field: None}
    assert exporter.project_report(report, COMMIT)["evaluation_protocol"] == dict.fromkeys(PROTOCOL_FIELDS)


@pytest.mark.parametrize("field", PROTOCOL_FIELDS[4:])
@pytest.mark.parametrize("value", [False, True])
def test_protocol_boolean_preserved(report, field, value):
    report["evaluation_protocol"] = {field: value}
    assert exporter.project_report(report, COMMIT)["evaluation_protocol"][field] is value


@pytest.mark.parametrize("value", [0, 5, 2**53 - 1])
def test_protocol_count_preserved(report, value):
    report["evaluation_protocol"] = {"split_task_count": value}
    assert exporter.project_report(report, COMMIT)["evaluation_protocol"]["split_task_count"] == value


@pytest.mark.parametrize("split", sorted(exporter.SPLITS))
def test_protocol_split_matches_source(report, split):
    report["split"] = split
    report["evaluation_protocol"] = {"split": split}
    assert exporter.project_report(report, COMMIT)["evaluation_protocol"]["split"] == split


@pytest.mark.parametrize("field,values", [
    ("schema_version", [True, False, 1, 2.0, 3, "2", [], {}]),
    ("strategy", [False, 0, "PRIVATE_SENTINEL", "family_disjoint", [], {}]),
    ("split", [False, 0, "PRIVATE_SENTINEL", "heldout", [], {}]),
    ("split_task_count", [True, False, -1, 1.5, 2**53, "5", [], {}]),
    *[(field, [0, 1, "false", "PRIVATE_SENTINEL", [], {}]) for field in PROTOCOL_FIELDS[4:]],
])
def test_invalid_protocol_fields_fail_closed(report, field, values, tmp_path, capsys):
    for value in values:
        report["evaluation_protocol"] = {field: value}
        target = tmp_path / "out.json"
        assert invoke(write_report(tmp_path, report), target) == 1
        assert not target.exists()
        assert_safe_failure(capsys)


@pytest.mark.parametrize("value", [False, 0, [], "PRIVATE_SENTINEL"])
def test_invalid_protocol_object_rejected(report, value):
    report["evaluation_protocol"] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


def test_actual_ui_protocol_contract(report):
    node = shutil.which("node")
    assert node is not None, "协议联合校验要求现成 Node，不以 skip 代替验收"
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    validator = app[app.index("function tokenSourceLabel(value) {"):app.index("function activateView(")]
    script = "const assert = require('node:assert/strict'); const gateLabels = new Map([['pending',1],['blocked',1]]);\n" + validator + """
const base = JSON.parse(require('fs').readFileSync(0, 'utf8'));
validateReport(base);
for (const value of [undefined, null]) {
  const data = structuredClone(base); data.evaluation_protocol = value; validateReport(data);
}
for (const value of [false, 0, [], 'PRIVATE_SENTINEL', {}]) {
  const data = structuredClone(base); data.evaluation_protocol = value;
  assert.throws(() => validateReport(data));
}
for (const [key, good, bad] of [
 ['schema_version', [null,2], [undefined,true,false,1,3,'2',[],{}]],
 ['strategy', [null,'within_family_stratified'], [undefined,false,0,'PRIVATE_SENTINEL',[],{}]],
 ['split', [null,'development'], [undefined,false,0,'heldout','PRIVATE_SENTINEL',[],{}]],
 ['split_task_count', [null,0,5,Number.MAX_SAFE_INTEGER], [undefined,true,false,-1,1.5,2**53,'5',[],{}]],
 ...['task_disjoint','family_disjoint','template_disjoint','all_splits_nonempty'].map(
   key => [key,[null,false,true],[undefined,0,1,'false',[],{}]])
]) {
 for (const value of good) {
  const data = structuredClone(base); data.evaluation_protocol[key] = value; validateReport(data);
 }
 for (const value of bad) {
  const data = structuredClone(base); data.evaluation_protocol[key] = value;
  assert.throws(() => validateReport(data));
 }
}
"""
    result = subprocess.run([node, "-e", script], input=json.dumps(exporter.project_report(report, COMMIT)),
                            capture_output=True, text=True, check=False, timeout=15)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_known_tokens_are_independent(report):
    report["aggregate"].update(Tokens=None, UsageComplete=False, KnownTokens=7)
    report["tasks"][0].update(tokens=None, usage_complete=False, known_tokens=7)
    result = exporter.project_report(report, COMMIT)
    assert result["summary"]["known_tokens"] == 7
    assert result["summary"]["tokens"] is None


@pytest.mark.parametrize("scope,field,output", [
    ("task", "calls", "calls"), ("task", "elapsed_s", "elapsed_s"),
    ("aggregate", "Turns", "calls"), ("aggregate", "KnownTokens", "known_tokens"),
    ("report", "elapsed_s", "elapsed_s"),
])
@pytest.mark.parametrize("mode", ["missing", "null", "zero", "value"])
def test_optional_numeric_telemetry_preserves_unknown_and_zero(report, scope, field, output, mode):
    record = report if scope == "report" else (
        report["tasks"][0] if scope == "task" else report["aggregate"])
    if mode == "missing":
        record.pop(field)
    else:
        record[field] = {"null": None, "zero": 0, "value": 7}[mode]
    result = exporter.project_report(report, COMMIT)
    projected = result["tasks"][0] if scope == "task" else result["summary"]
    assert projected[output] == (None if mode in {"missing", "null"} else record[field])
    # Do not infer missing aggregates from task, tokens, completeness flags, or other scopes.
    assert result["summary"]["tokens"] == 15
    assert result["summary"]["usage_complete"] is True


@pytest.mark.parametrize("field,values", [
    ("repetition", [None, 0, 2]), ("crashed", [None, False, True]),
])
@pytest.mark.parametrize("mode", ["missing", "null", "zero_or_false", "value"])
def test_task_metadata_preserves_unknown(report, field, values, mode):
    task = report["tasks"][0]
    if mode == "missing":
        task.pop(field)
        expected = None
    else:
        expected = values[{"null": 0, "zero_or_false": 1, "value": 2}[mode]]
        task[field] = expected
    result = exporter.project_report(report, COMMIT)
    assert result["tasks"][0][field] == expected
    assert type(result["tasks"][0][field]) is type(expected)
    assert result["tasks"][0]["passed"] is True
    assert result["summary"]["passed"] == 1


@pytest.mark.parametrize("value", [0, 1, "false", "PRIVATE_SENTINEL", [], {}])
def test_invalid_crashed_fails_closed(report, value, tmp_path, capsys):
    report["tasks"][0]["crashed"] = value
    target = tmp_path / "out.json"
    assert invoke(write_report(tmp_path, report), target) == 1
    assert not target.exists()
    assert_safe_failure(capsys)


def test_missing_optional_task_fields_are_conservative(report):
    report["tasks"] = [{"id": "task-01", "passed": False}]
    report["aggregate"].update(passed_tasks=0)
    report["aggregate"].pop("failure_counts")
    result = exporter.project_report(report, COMMIT)
    assert result["tasks"][0] == {
        "id": "task-01", "family": "unknown", "repetition": None,
        "passed": False, "crashed": None, "calls": None, "tokens": None,
        "usage_complete": False, "elapsed_s": None, "failure_class": "unknown",
    }
    assert result["summary"]["failures"]["unknown"] == 1
    assert result["summary"]["tokens"] is None


@pytest.mark.parametrize("value", [None, 0, 1, "true", "false", [], {}])
def test_passed_requires_bool(report, value):
    report["tasks"][0]["passed"] = value
    with pytest.raises(exporter.ReportError, match="^" + exporter.ERROR_MESSAGE + "$"):
        exporter.project_report(report, COMMIT)


def test_missing_passed_is_invalid(report):
    report["tasks"][0].pop("passed")
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("scope,field", [
    ("task", "repetition"), ("task", "calls"), ("task", "tokens"), ("task", "known_tokens"),
    ("aggregate", "total_tasks"), ("aggregate", "passed_tasks"), ("aggregate", "Turns"),
    ("aggregate", "Tokens"), ("aggregate", "KnownTokens"), ("failure", "predicate_miss"),
])
@pytest.mark.parametrize("value", [True, False, "1", 1.0, -1, 2**53, float("inf"), float("nan")])
def test_counts_are_safe_nonnegative_strict_int(report, scope, field, value):
    record = (report["tasks"][0] if scope == "task" else
              report["aggregate"]["failure_counts"] if scope == "failure" else report["aggregate"])
    record[field] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("scope", ["task", "report"])
@pytest.mark.parametrize("value", [True, "1", -0.1, float("inf"), float("nan"), 10**1000])
def test_invalid_durations(report, scope, value):
    record = report if scope == "report" else report["tasks"][0]
    record["elapsed_s"] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("scope,field", [
    ("task", "usage_complete"), ("aggregate", "UsageComplete"),
])
@pytest.mark.parametrize("value", [0, 1, "false", None])
def test_boolean_fields_are_strict(report, scope, field, value):
    record = report["tasks"][0] if scope == "task" else report["aggregate"]
    record[field] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("field,value", [("total_tasks", 0), ("total_tasks", 2), ("passed_tasks", 0)])
def test_task_aggregate_mismatch(report, field, value):
    report["aggregate"][field] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("field", ["id", "family"])
@pytest.mark.parametrize("value", ["", "a" * 129, "../secret", "a.b", "a/b", "a\\b", "中文", "a\n", "a b", "<script>"])
def test_identifiers_reject_untrusted_text(report, field, value):
    report["tasks"][0][field] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


def test_identifier_length_boundary(report):
    report["tasks"][0].update(id="A" * 128, family="a-Z_09")
    assert exporter.project_report(report, COMMIT)["tasks"][0]["id"] == "A" * 128


@pytest.mark.parametrize("field", ["backend", "split", "failure_class", "failure_counts"])
@pytest.mark.parametrize("value", ["PRIVATE_SENTINEL", [], None])
def test_enums_are_closed(report, field, value):
    if field == "failure_class":
        if value is None:
            return  # The runner uses null to indicate success; a separate test covers the normal path.
        report["tasks"][0][field] = value
    elif field == "failure_counts":
        report["aggregate"][field] = {"PRIVATE_SENTINEL": 1}
    else:
        report[field] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("failure", sorted(exporter.FAILURES))
def test_all_failure_enums_preserve_counts(report, failure):
    report["tasks"][0].update(passed=False, failure_class=failure)
    report["aggregate"].update(passed_tasks=0, failure_counts={failure: 1})
    result = exporter.project_report(report, COMMIT)
    assert result["summary"]["failures"][failure] == 1
    assert result["tasks"][0]["failure_class"] == failure
    assert {"predicate_miss", "budget_exceeded", "turn_limit"} <= result["summary"]["failures"].keys()


@pytest.mark.parametrize("value", ["", "2026-02-30T00:00:00Z", "2026-11-19", "2026-11-19X12:30:00",
                                   "2026-11-19T25:00:00Z", "2026-11-19T00:00:00+00:99", "PRIVATE_SENTINEL"])
def test_invalid_iso_date(report, value):
    report["started_at"] = value
    with pytest.raises(exporter.ReportError):
        exporter.project_report(report, COMMIT)


@pytest.mark.parametrize("value", ["2026-11-19T12:30:00Z", "2026-11-19T12:30:00.123456+08:00",
                                   "2026-11-19T12:30:00"])
def test_valid_iso_date(report, value):
    report["started_at"] = value
    assert exporter.project_report(report, COMMIT)["source"]["started_at"].startswith("2026-11-19T12:30:00")


@pytest.mark.parametrize("body", [
    '{"schema_version":2,"schema_version":2}',
    '{"unknown":{"key":1,"key":2}}',
    '{"unknown":{"a":1,"\\u0061":2}}',
    '{"unknown":NaN}', '{"unknown":Infinity}', '{"unknown":-Infinity}',
    '{"unknown":1e999}', '{"PRIVATE_SENTINEL":', '[' * 2000, '[]', '\ud800',
])
def test_invalid_json_has_safe_errors(tmp_path, capsys, body):
    source = tmp_path / "PRIVATE_SENTINEL.json"
    source.write_bytes(body.encode("utf-8", errors="surrogatepass"))
    target = tmp_path / "out.json"
    assert invoke(source, target) == 1
    assert not target.exists()
    assert_safe_failure(capsys)


def test_size_limit_and_boundary(tmp_path, report, capsys):
    source = write_report(tmp_path, report)
    payload = source.read_bytes()
    source.write_bytes(payload + b" " * (exporter.MAX_REPORT_BYTES - len(payload)))
    assert exporter.read_report(source) == report
    with source.open("ab") as stream:
        stream.write(b" ")
    assert invoke(source, tmp_path / "out.json") == 1
    assert_safe_failure(capsys)


@pytest.mark.parametrize("kind", ["symlink", "directory", "fifo", "missing"])
def test_input_must_be_regular_non_symlink(tmp_path, report, capsys, kind):
    real = write_report(tmp_path, report)
    source = tmp_path / "PRIVATE_SENTINEL"
    if kind == "symlink":
        source.symlink_to(real)
    elif kind == "directory":
        source.mkdir()
    elif kind == "fifo":
        os.mkfifo(source)
    assert invoke(source, tmp_path / "out.json") == 1
    assert_safe_failure(capsys)


@pytest.mark.parametrize("commit", ["a" * 39, "a" * 41, "g" * 40, "PRIVATE_SENTINEL", "a" * 40 + "\n"])
def test_bad_commit_is_not_echoed(tmp_path, report, capsys, commit):
    assert invoke(write_report(tmp_path, report), tmp_path / "out.json", commit) == 1
    assert_safe_failure(capsys)


def test_atomic_overwrite_and_silent_cli(tmp_path, report, capsys):
    source = write_report(tmp_path, report)
    target = tmp_path / "out.json"
    target.write_text("old output", encoding="utf-8")
    original = source.read_bytes()
    assert invoke(source, target, COMMIT.upper()) == 0
    assert json.loads(target.read_text())["source"]["commit"] == COMMIT.upper()
    assert source.read_bytes() == original
    assert not list(tmp_path.glob(".ui-report-*.tmp"))
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize("existing_output", [False, True])
@pytest.mark.parametrize("after_replace", ["cleanup_denied", "path_reused"])
def test_successful_replace_releases_temporary_path(
    tmp_path, report, capsys, monkeypatch, existing_output, after_replace,
):
    source = write_report(tmp_path, report)
    original = source.read_bytes()
    target = tmp_path / "out.json"
    if existing_output:
        target.write_text("previous", encoding="utf-8")
    real_replace = exporter.os.replace
    real_unlink = Path.unlink
    consumed = []
    cleanup_calls = []
    replacement_content = b"independent new file at consumed temporary path\n"

    def replace(source_path, target_path):
        real_replace(source_path, target_path)
        consumed.append(Path(source_path))
        if after_replace == "path_reused":
            Path(source_path).write_bytes(replacement_content)

    def unlink(path, *args, **kwargs):
        if path in consumed:
            cleanup_calls.append(path)
            if after_replace == "cleanup_denied":
                raise PermissionError("CLEANUP_PRIVATE_CANARY")
        return real_unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(exporter.os, "replace", replace)
        patch.setattr(Path, "unlink", unlink)
        result = invoke(source, target)

    assert result == 0
    assert json.loads(target.read_bytes()) == exporter.project_report(report, COMMIT)
    assert source.read_bytes() == original
    assert len(consumed) == 1
    if after_replace == "path_reused":
        assert consumed[0].read_bytes() == replacement_content
    else:
        assert not consumed[0].exists()
    assert cleanup_calls == []
    assert capsys.readouterr() == ("", "")


def test_atomic_failure_keeps_existing_output(tmp_path, report, capsys, monkeypatch):
    source = write_report(tmp_path, report)
    target = tmp_path / "out.json"
    target.write_text("previous", encoding="utf-8")

    def fail(*args):
        raise OSError("PRIVATE_SENTINEL /private/path")

    monkeypatch.setattr(exporter.os, "replace", fail)
    assert invoke(source, target) == 1
    assert target.read_text() == "previous"
    assert not list(tmp_path.glob(".ui-report-*.tmp"))
    assert_safe_failure(capsys)


@pytest.mark.parametrize("stage", ["partial_write", "fsync"])
@pytest.mark.parametrize("existing_output", [False, True])
def test_pre_replace_failure_preserves_output(tmp_path, report, capsys, monkeypatch, stage, existing_output):
    source = write_report(tmp_path, report)
    original = source.read_bytes()
    target = tmp_path / "out.json"
    previous = b"previous complete report\n"
    if existing_output:
        target.write_bytes(previous)
    events = []

    def partial_write(data, stream, **kwargs):
        events.append("partial_write")
        stream.write('{"PRIVATE_SENTINEL":')
        raise OSError("PRIVATE_SENTINEL /private/path")

    def failed_sync(descriptor):
        events.append("fsync")
        assert os.fstat(descriptor).st_size > 0
        raise OSError("PRIVATE_SENTINEL /private/path")

    def unexpected_replace(*args):
        events.append("replace")
        raise AssertionError("replacement must not follow a failed write or sync")

    with monkeypatch.context() as patch:
        patch.setattr(exporter.os, "replace", unexpected_replace)
        if stage == "partial_write":
            patch.setattr(exporter.json, "dump", partial_write)
        else:
            patch.setattr(exporter.os, "fsync", failed_sync)
        result = invoke(source, target)

    assert result == 1
    assert events == [stage]
    assert source.read_bytes() == original
    if existing_output:
        assert target.read_bytes() == previous
    else:
        assert not target.exists()
    assert not list(tmp_path.glob(".ui-report-*.tmp"))
    assert_safe_failure(capsys)


@pytest.mark.parametrize("stage", ["partial_write", "fsync", "replace"])
@pytest.mark.parametrize("existing_output", [False, True])
def test_cleanup_failure_is_redacted_without_retry(
    tmp_path, report, capsys, monkeypatch, stage, existing_output,
):
    # A cleanup error may leave a partial projection; it must not trigger replacement or retry.
    report["transcript"] = "RAW_PRIVATE_CANARY"
    source = write_report(tmp_path, report)
    original = source.read_bytes()
    target = tmp_path / "out.json"
    previous = b"previous complete report\n"
    if existing_output:
        target.write_bytes(previous)
    events = []
    residuals = []
    descriptors = []
    real_unlink = Path.unlink
    real_sync = exporter.os.fsync

    def partial_write(data, stream, **kwargs):
        events.append("partial_write")
        descriptors.append(stream.fileno())
        stream.write('{"schema_version":')
        raise OSError("PRIMARY_PRIVATE_CANARY")

    def sync(descriptor):
        descriptors.append(descriptor)
        if stage == "fsync":
            events.append("fsync")
            raise OSError("PRIMARY_PRIVATE_CANARY")
        return real_sync(descriptor)

    def replace(*args):
        events.append("replace")
        assert stage == "replace", "replacement must not follow an earlier failure"
        raise OSError("PRIMARY_PRIVATE_CANARY")

    def unlink(path, *args, **kwargs):
        if path.parent == tmp_path and path.name.startswith(".ui-report-"):
            events.append("unlink")
            assert kwargs == {"missing_ok": True}
            assert path.is_file()
            residuals.append(path)
            raise PermissionError("CLEANUP_PRIVATE_CANARY")
        return real_unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(exporter.os, "replace", replace)
        patch.setattr(exporter.os, "fsync", sync)
        patch.setattr(Path, "unlink", unlink)
        if stage == "partial_write":
            patch.setattr(exporter.json, "dump", partial_write)
        result = invoke(source, target)

    assert result == 1
    assert events == [stage, "unlink"]
    assert source.read_bytes() == original
    if existing_output:
        assert target.read_bytes() == previous
    else:
        assert not target.exists()
    assert len(residuals) == 1
    assert list(tmp_path.glob(".ui-report-*.tmp")) == residuals
    content = residuals[0].read_bytes()
    assert b"RAW_PRIVATE_CANARY" not in content
    if stage == "partial_write":
        assert content == b'{"schema_version":'
    else:
        assert json.loads(content) == exporter.project_report(report, COMMIT)
    assert len(descriptors) == 1
    with pytest.raises(OSError):
        os.fstat(descriptors[0])
    assert_safe_failure(capsys)


@pytest.mark.parametrize("kind", ["symlink", "same", "hardlink", "directory", "missing_parent"])
def test_unsafe_output_is_rejected(tmp_path, report, capsys, kind):
    source = write_report(tmp_path, report)
    target = tmp_path / "out.json"
    if kind == "symlink":
        target.symlink_to(source)
    elif kind == "same":
        target = source
    elif kind == "hardlink":
        os.link(source, target)
    elif kind == "directory":
        target.mkdir()
    else:
        target = tmp_path / "PRIVATE_SENTINEL" / "out.json"
    original = source.read_bytes()
    assert invoke(source, target) == 1
    assert source.read_bytes() == original
    assert_safe_failure(capsys)


@pytest.mark.parametrize("args", [[], ["--PRIVATE_SENTINEL"], ["--commit", "PRIVATE_SENTINEL"]])
def test_argument_errors_do_not_echo_values(capsys, args):
    assert exporter.main(args) == 1
    assert_safe_failure(capsys)


@pytest.mark.parametrize("option", ["--report", "--out", "--commit"])
@pytest.mark.parametrize("same_value", [True, False])
@pytest.mark.parametrize("equals_form", [True, False])
def test_duplicate_cli_options_rejected_before_io(monkeypatch, capsys, option, same_value, equals_form):
    values = {"--report": "synthetic.json", "--out": "out.json", "--commit": COMMIT}
    args = [item for pair in values.items() for item in pair]
    duplicate = values[option] if same_value else ("b2" * 20 if option == "--commit" else "PRIVATE_SENTINEL")
    args += [f"{option}={duplicate}"] if equals_form else [option, duplicate]
    touched = []

    def unexpected_io(*args, **kwargs):
        touched.append(True)
        raise AssertionError("duplicate arguments must fail before filesystem access")

    # Restore shared pathlib methods before pytest formats any expected red failure.
    with monkeypatch.context() as patch:
        for name in ("exists", "samefile", "lstat"):
            patch.setattr(Path, name, unexpected_io)
        patch.setattr(exporter, "read_report", unexpected_io)
        patch.setattr(exporter, "atomic_write", unexpected_io)
        result = exporter.main(args)
    assert result == 1
    assert touched == []
    assert_safe_failure(capsys)


def test_schema_version_is_strict(report):
    for value in (True, 2.0, "2", 1):
        report["schema_version"] = value
        with pytest.raises(exporter.ReportError):
            exporter.project_report(report, COMMIT)


def test_empty_report(report):
    report["tasks"] = []
    report["aggregate"].update(total_tasks=0, passed_tasks=0, Turns=0, Tokens=0, KnownTokens=0)
    result = exporter.project_report(report, COMMIT)
    assert result["summary"]["total"] == 0
    assert result["tasks"] == []


def test_actual_cli_entrypoint(tmp_path, report):
    source = write_report(tmp_path, report)
    result = subprocess.run([
        sys.executable, "-B", str(ROOT / "scripts" / "export_ui_report.py"),
        "--report", str(source), "--out", str(tmp_path / "out.json"), "--commit", COMMIT,
    ], capture_output=True, text=True, check=False, timeout=15)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_actual_ui_validate_report_accepts_projection(report):
    node = shutil.which("node")
    if node is None:
        pytest.skip("未安装 Node，无法执行真实 UI validateReport")
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    validator = app[app.index("function tokenSourceLabel(value) {"):app.index("function activateView(")]
    variants = [exporter.project_report(report, COMMIT)]
    for source in sorted(exporter.TOKEN_SOURCES):
        variant = copy.deepcopy(report)
        variant["token_source"] = source
        variants.append(exporter.project_report(variant, COMMIT))
    legacy = copy.deepcopy(variants[0])
    legacy["source"].pop("token_source")
    variants.append(legacy)
    unknown = copy.deepcopy(report)
    unknown["tasks"][0].update(tokens=None, usage_complete=False, passed=False, failure_class="llm_error")
    unknown["aggregate"].update(Tokens=None, UsageComplete=False, passed_tasks=0, failure_counts={"llm_error": 1})
    variants.append(exporter.project_report(unknown, COMMIT))
    missing = copy.deepcopy(report)
    missing.pop("elapsed_s")
    for key in ("Turns", "KnownTokens"):
        missing["aggregate"].pop(key)
    for key in ("calls", "elapsed_s", "repetition", "crashed"):
        missing["tasks"][0].pop(key)
    variants.append(exporter.project_report(missing, COMMIT))
    script = (
        "const fs = require('fs'); const gateLabels = new Map(["
        "['blocked',''], ['pending','']]);\n" + validator +
        "\nconst variants = JSON.parse(fs.readFileSync(0, 'utf8')); variants.forEach(validateReport);"
        "\nfor (const value of [null, true, 1, [], {}, 'PRIVATE_SENTINEL', '<script>']) {"
        " const bad = JSON.parse(JSON.stringify(variants[0])); bad.source.token_source = value;"
        " let rejected = false; try { validateReport(bad); } catch { rejected = true; }"
        " if (!rejected) throw new Error('invalid token source accepted'); }"
        "\nconst assert = require('node:assert/strict');"
        " assert.equal(tokenSourceLabel(undefined), '来源未知');"
        " assert.equal(tokenSourceLabel('unknown'), '来源未知');"
        " assert.match(tokenSourceLabel('synthetic_fixture'), /合成用量/);"
        " assert.match(tokenSourceLabel('provider_usage_or_conservative_reservation'), /保守预留/);"
        " assert.equal(tokenSourceLabel('none'), '无模型计量');"
        " for (const value of [undefined, null]) { const data = structuredClone(variants[0]);"
        " data.budget = value; validateReport(data); }"
        " for (const value of [false, 0, [], 'PRIVATE_SENTINEL', {}]) {"
        " const data = structuredClone(variants[0]); data.budget = value;"
        " assert.throws(() => validateReport(data)); }"
        " for (const key of ['max_turns','max_calls','max_tokens','max_repairs',"
        " 'max_output_tokens','stall_limit']) {"
        " for (const value of [null, 0, 7, Number.MAX_SAFE_INTEGER]) {"
        " const data = structuredClone(variants[0]); data.budget[key] = value; validateReport(data); }"
        " for (const value of [undefined, true, false, -1, 1.5, '8', [], {}, 2 ** 53]) {"
        " const data = structuredClone(variants[0]); data.budget[key] = value;"
        " assert.throws(() => validateReport(data)); } }"
        " for (const [key, good, bad] of ["
        " ['feedback_mode', [null, 'plain', 'structured'], [undefined, false, 'PRIVATE_SENTINEL', []]],"
        " ['multi_agent', [null, false, true], [undefined, 0, 'false', {}]]]) {"
        " for (const value of good) { const data = structuredClone(variants[0]);"
        " data.budget[key] = value; validateReport(data); }"
        " for (const value of bad) { const data = structuredClone(variants[0]);"
        " data.budget[key] = value; assert.throws(() => validateReport(data)); } }"
        "\nfor (const [scope, key] of [['summary','calls'], ['summary','known_tokens'],"
        " ['summary','elapsed_s'], ['task','calls'], ['task','elapsed_s'], ['task','repetition']]) {"
        " for (const value of [null, 0, 7]) {"
        " const data = structuredClone(variants[0]);"
        " const record = scope === 'task' ? data.tasks[0] : data.summary;"
        " record[key] = value; validateReport(data); }"
        " for (const value of [undefined, true, false, '0', -1, Infinity, NaN, 2 ** 53, [], {}]) {"
        " const data = structuredClone(variants[0]);"
        " const record = scope === 'task' ? data.tasks[0] : data.summary;"
        " record[key] = value; assert.throws(() => validateReport(data)); } }"
        " for (const value of [null, false, true]) { const data = structuredClone(variants[0]);"
        " data.tasks[0].crashed = value; validateReport(data); }"
        " for (const value of [undefined, 0, 1, 'false', [], {}]) {"
        " const data = structuredClone(variants[0]); data.tasks[0].crashed = value;"
        " assert.throws(() => validateReport(data)); }"
    )
    result = subprocess.run([node, "-e", script], input=json.dumps(variants),
                            capture_output=True, text=True, check=False, timeout=15)
    assert result.returncode == 0
    assert result.stdout == ""


@pytest.mark.parametrize("gate_id", ["baseline", "docker", "multi-agent", "memory"])
@pytest.mark.parametrize("status", ["passed", "pending", "blocked"])
def test_ui_import_cannot_claim_gate_pass(report, gate_id, status):
    node = shutil.which("node")
    assert node is not None, "Node is required for this security regression"
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    labels = app[app.index("const gateLabels ="):app.index("const viewLabels =")]
    validator = app[app.index("function validateReport("):app.index("function activateView(")]
    projected = exporter.project_report(report, COMMIT)
    for gate in projected["gates"]:
        if gate["id"] == gate_id:
            gate["status"] = status
    script = (
        "const assert = require('node:assert/strict');" + labels + validator
        + "const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));"
        + ("assert.throws(()=>validateReport(data));" if status == "passed"
           else "assert.equal(validateReport(data),data);")
    )
    result = subprocess.run([node, "-e", script], input=json.dumps(projected),
                            capture_output=True, text=True, check=False, timeout=15)
    assert result.returncode == 0, "UI gate trust-boundary regression failed"


@pytest.mark.parametrize("ids", [
    [], ["baseline", "docker", "multi-agent"],
    ["baseline", "docker", "multi-agent", "docker"],
    ["baseline", "docker", "multi-agent", "unknown"],
    ["baseline", "docker", "multi-agent", "memory", "memory"],
    ["baseline", "docker", "multi-agent", "memory", "unknown"],
    ["baseline", "docker", "multi-agent", "memory"],
    ["memory", "multi-agent", "docker", "baseline"],
])
def test_ui_gate_inventory_is_complete_and_unique(report, ids):
    node = shutil.which("node")
    assert node is not None, "Node is required for this security regression"
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    labels = app[app.index("const gateLabels ="):app.index("const viewLabels =")]
    validator = app[app.index("function validateReport("):app.index("function activateView(")]
    projected = exporter.project_report(report, COMMIT)
    by_id = {gate["id"]: gate for gate in projected["gates"]}
    projected["gates"] = [by_id.get(gate_id, {
        "id": gate_id, "title": "synthetic", "status": "pending", "detail": "synthetic",
    }) for gate_id in ids]
    valid = len(ids) == 4 and set(ids) == set(by_id)
    script = (
        "const assert = require('node:assert/strict');" + labels + validator
        + "const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));"
        + ("assert.equal(validateReport(data),data);" if valid
           else "assert.throws(()=>validateReport(data),/gates/);")
    )
    result = subprocess.run([node, "-e", script], input=json.dumps(projected),
                            capture_output=True, text=True, check=False, timeout=15)
    assert result.returncode == 0, "UI gate inventory regression failed"


def test_ui_binding_warning_is_static_not_report_controlled():
    from html.parser import HTMLParser

    class WarningParser(HTMLParser):
        active = False
        content = ""

        def handle_starttag(self, tag, attrs):
            if dict(attrs).get("id") == "source-trust-warning":
                self.active = True

        def handle_endtag(self, tag):
            if tag == "p":
                self.active = False

        def handle_data(self, data):
            if self.active:
                self.content += data

    parser = WarningParser()
    parser.feed((ROOT / "ui" / "index.html").read_text(encoding="utf-8"))
    assert "操作者声明" in parser.content
    assert "未核验报告与提交的绑定" in parser.content
    assert "不能解锁门禁" in parser.content
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    assert "source-trust-warning" not in app


def test_actual_ui_task_status_unknown_is_independent():
    node = shutil.which("node")
    if node is None:
        pytest.skip("未安装 Node，无法执行 UI 状态契约")
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    functions = app[app.index("function taskStatus("):app.index("function badge(")]
    script = (
        "const assert = require('node:assert/strict');" + functions +
        "for (const passed of [false, true]) { for (const crashed of [null, false, true]) {"
        " const task = {passed, crashed}; const state = taskStatus(task);"
        " assert.equal(state.key, crashed === true ? 'crashed' : passed ? 'passed' : 'failed');"
        " assert.equal(state.label.includes('崩溃未知'), crashed === null);"
        " assert.equal(matchesTaskStatus(task, 'all'), true);"
        " assert.equal(matchesTaskStatus(task, 'passed'), passed && crashed !== true);"
        " assert.equal(matchesTaskStatus(task, 'failed'), !passed || crashed === true);"
        " assert.equal(matchesTaskStatus(task, 'crashed'), crashed === true);"
        " assert.equal(matchesTaskStatus(task, 'crash-unknown'), crashed === null);"
        " assert.equal(matchesTaskStatus(task, 'invalid'), false); } }"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True,
                            check=False, timeout=15)
    assert result.returncode == 0
    assert result.stdout == ""


@pytest.mark.parametrize("horizontal", [False, True])
def test_actual_ui_navigation_axis(horizontal):
    node = shutil.which("node")
    assert node is not None, "导航回归要求现成 Node，不以 skip 代替验收"
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    navigation = app[app.index("function navigationTarget("):app.index("tabs.forEach((tab, index)")]
    script = (
        "const assert = require('node:assert/strict'); const tabs = [0,1,2,3];"
        + navigation + "const horizontal = " + json.dumps(horizontal) + ";" + """
        for (let index = 0; index < tabs.length; index++) {
          assert.equal(navigationTarget(horizontal ? 'ArrowRight' : 'ArrowDown', index, horizontal), (index + 1) % 4);
          assert.equal(navigationTarget(horizontal ? 'ArrowLeft' : 'ArrowUp', index, horizontal), (index + 3) % 4);
          assert.equal(navigationTarget('Home', index, horizontal), 0);
          assert.equal(navigationTarget('End', index, horizontal), 3);
          for (const key of [...(horizontal ? ['ArrowUp','ArrowDown'] : ['ArrowLeft','ArrowRight']), 'Tab','Enter','Escape',' ']) {
            assert.equal(navigationTarget(key, index, horizontal), undefined);
          }
        }
        """
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True,
                            check=False, timeout=15)
    assert result.returncode == 0
    assert result.stdout == ""


@pytest.mark.parametrize("foreground,background", [
    ("--muted", "--surface"), ("--muted", "--canvas"),
    ("--muted", "#eef2f6"), ("--muted", "#edf1f5"),
    ("--muted", "#f6f8fa"), ("--muted", "#f0f9f7"),
    ("--accent", "--surface"), ("--accent", "--canvas"),
    ("--accent", "--accent-soft"), ("--accent", "#f0f9f7"),
    ("--danger", "--danger-soft"), ("--warning", "--warning-soft"),
    ("--ink", "--surface"), ("#ffffff", "--accent"),
])
def test_ui_normal_text_palette_contrast(foreground, background):
    # Palette guard only; browser computed styles separately verify actual cascade.
    import re
    css = (ROOT / "ui" / "styles.css").read_text(encoding="utf-8")
    palette = dict(re.findall(r"(--[a-z-]+):\s*(#[0-9a-f]{6});", css))

    def luminance(value):
        color = palette.get(value, value).lstrip("#")
        channels = [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in channels]
        return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

    low, high = sorted((luminance(foreground), luminance(background)))
    assert (high + 0.05) / (low + 0.05) >= 4.5


def test_ui_navigation_numbers_do_not_reduce_text_contrast():
    css = (ROOT / "ui" / "styles.css").read_text(encoding="utf-8")
    rule = css.split(".nav-item > span {", 1)[1].split("}", 1)[0]
    assert "opacity: 1;" in rule


def test_reduced_motion_removes_transition_properties():
    # Static guard only; dynamic cancellation is separately checked in a real browser.
    css = (ROOT / "ui" / "styles.css").read_text(encoding="utf-8")
    reduced = css.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    assert "button, a { transition: none; }" in reduced
    assert "button, a { transition: background-color .15s ease, color .15s ease; }" in css


def test_detail_focus_preserves_outline_scroll_margin():
    # Structural guard only; viewport geometry is verified separately in Chromium.
    css = (ROOT / "ui" / "styles.css").read_text(encoding="utf-8")
    assert "#detail-title { scroll-margin: 8px; }" in css
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    selection = app[app.index("function selectTask("):app.index("function renderGates(")]
    focus = selection.index("title.focus();")
    scroll = selection.index("title.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' });")
    assert focus < scroll


def test_actual_ui_numeric_formatting():
    node = shutil.which("node")
    if node is None:
        pytest.skip("未安装 Node，无法执行 UI 数值格式化")
    app = (ROOT / "ui" / "app.js").read_text(encoding="utf-8")
    formatting = app[app.index("function formatNumber("):app.index("function failureLabel(")]
    script = (
        "const assert = require('node:assert/strict');"
        "const numberFormat = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 });"
        + formatting +
        "assert.equal(formatNumber(null), '未知'); assert.equal(formatNumber(0), '0');"
        "assert.equal(tokens(null), '未知'); assert.equal(tokens(0), '0');"
        "assert.equal(elapsed(null, '秒'), '未知'); assert.equal(elapsed(0, '秒'), '0 秒');"
        "assert.equal(elapsed(1.5, 's'), '1.5 s');"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True,
                            check=False, timeout=15)
    assert result.returncode == 0
    assert result.stdout == ""
