"""No network connections: the HTTP handler uses an in-memory socket, and real sessions use dedicated threads."""
import io
import json
import os
import threading
import time
from types import SimpleNamespace

import pytest

from mas import web
from mas.automation import QueueError
from mas.llm import FakeLLM, Reply, ToolCall
from mas.platform import CollaborationSession
from mas.web import HumanInbox, RequestHandler, WebApplication


@pytest.mark.parametrize("count", [0, 1, 16, 17, 64])
def test_message_batch_fifo_and_limit(count):
    job = web._Job()
    for index in range(count):
        job.messages.put_nowait({"text": str(index), "recipients": ["human"]})
    calls = []
    session = SimpleNamespace(post_message=lambda text, recipients: calls.append((text, recipients)))
    owner = SimpleNamespace(stopping=False)
    budget = SimpleNamespace(remaining_seconds=10)
    WebApplication._pump_messages(owner, job, session, budget)
    assert calls == [(str(index), ["human"]) for index in range(min(count, 16))]
    assert job.messages.qsize() == max(0, count - 16)
    if count > 16:
        assert job.messages.get_nowait()["text"] == "16"


def test_message_batch_without_session_keeps_queue():
    job = web._Job()
    job.messages.put_nowait({"text": "pending", "recipients": ["human"]})
    WebApplication._pump_messages(SimpleNamespace(stopping=False), job, None,
                                  SimpleNamespace(remaining_seconds=10))
    assert job.messages.get_nowait()["text"] == "pending"


def test_message_batch_continuous_refill_returns():
    job = web._Job()
    job.messages.put_nowait({"text": "0", "recipients": ["human"]})
    calls = []

    def post(text, recipients):
        calls.append(text)
        assert len(calls) <= 16, "continuous producer must yield after one batch"
        job.messages.put_nowait({"text": str(len(calls)), "recipients": recipients})

    WebApplication._pump_messages(SimpleNamespace(stopping=False), job,
                                  SimpleNamespace(post_message=post), SimpleNamespace(remaining_seconds=10))
    assert calls == list(map(str, range(16)))
    assert job.messages.get_nowait()["text"] == "16"


@pytest.mark.parametrize("after_first", [False, True])
@pytest.mark.parametrize("reason", ["stopping", "closed", "deadline"])
def test_message_batch_checks_each_item(after_first, reason):
    from mas.llm import BudgetExceeded

    job = web._Job()
    for index in range(3):
        job.messages.put_nowait({"text": str(index), "recipients": ["human"]})
    owner = SimpleNamespace(stopping=False)
    budget = SimpleNamespace(remaining_seconds=10)
    calls = []

    def stop():
        if reason == "stopping":
            owner.stopping = True
        elif reason == "closed":
            job.inbox.close()
        else:
            budget.remaining_seconds = 0

    def post(text, recipients):
        calls.append(text)
        stop()

    if not after_first:
        stop()
    with pytest.raises(BudgetExceeded if reason == "deadline" else QueueError):
        WebApplication._pump_messages(owner, job, SimpleNamespace(post_message=post), budget)
    assert calls == (["0"] if after_first else [])
    assert job.messages.qsize() == (2 if after_first else 3)
    assert job.messages.get_nowait()["text"] == ("1" if after_first else "0")


def test_message_batch_post_failure_keeps_later_items():
    job = web._Job()
    for index in range(2):
        job.messages.put_nowait({"text": str(index), "recipients": ["human"]})

    def post(*_):
        raise RuntimeError("synthetic post failure")

    with pytest.raises(RuntimeError, match="synthetic post failure"):
        WebApplication._pump_messages(SimpleNamespace(stopping=False), job,
                                      SimpleNamespace(post_message=post), SimpleNamespace(remaining_seconds=10))
    assert job.messages.qsize() == 1
    assert job.messages.get_nowait()["text"] == "1"


@pytest.mark.parametrize("outcome", ["answer", "close"])
def test_message_batch_yields_to_inbox(outcome):
    job = web._Job()
    job.messages.put_nowait({"text": "synthetic", "recipients": ["human"]})
    calls = []

    def post(text, recipients):
        calls.append(text)
        assert len(calls) <= 16
        job.messages.put_nowait({"text": text, "recipients": recipients})
        if len(calls) == 1:
            if outcome == "answer":
                job.inbox.answer(next(iter(job.inbox.items)), "synthetic answer")
            else:
                job.inbox.close()

    def pump():
        WebApplication._pump_messages(SimpleNamespace(stopping=False), job,
                                      SimpleNamespace(post_message=post), SimpleNamespace(remaining_seconds=10))

    if outcome == "close":
        with pytest.raises(QueueError, match="SERVICE_STOPPED"):
            job.inbox.ask("human", "synthetic", {}, 10, pump=pump)
        assert len(calls) == 1
    else:
        assert job.inbox.ask("human", "synthetic", {}, 10, pump=pump) == "synthetic answer"
        assert len(calls) == 16
    assert job.inbox.items == {}
    assert job.messages.qsize() == 1


def spec(**overrides):
    return {"goal": "离线协作", "recipients": ["coder"], "memory_enabled": False, **overrides}


def call(name, **args):
    return Reply(None, (ToolCall(os.urandom(8).hex(), name, json.dumps(args)),))


def wait_for(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        threading.Event().wait(0.005)
    pytest.fail("等待 worker 状态超时")


def finished(app, identity):
    return wait_for(lambda: next((j for j in app.state()["jobs"] if j["id"] == identity
                                 and j["status"] in ("completed", "failed", "interrupted")), None))


@pytest.fixture
def app(tmp_path):
    application = WebApplication(tmp_path / "web")
    yield application
    application.close()
    for job in application.jobs.values():
        if job.thread:
            job.thread.join(3)
            assert not job.thread.is_alive()


class MemorySocket:
    def __init__(self, raw):
        self.input = io.BytesIO(raw)
        self.output = io.BytesIO()

    def makefile(self, *_):
        return self.input

    def sendall(self, raw):
        self.output.write(raw)


def request(app, method="GET", path="/api/state", value=None, headers=None, raw=None, static_root=None):
    body = json.dumps(value).encode() if value is not None else b""
    defaults = {"Host": "127.0.0.1:8765"}
    if method == "POST":
        defaults.update({"Origin": "http://127.0.0.1:8765", "X-CSRF-Token": app.csrf_token,
                         "Content-Type": "application/json", "Content-Length": str(len(body))})
    defaults.update(headers or {})
    encoded = (f"{method} {path} HTTP/1.1\r\n" + "".join(
        f"{key}: {value}\r\n" for key, value in defaults.items() if value is not None)
        + "\r\n").encode() + body
    connection = MemorySocket(raw if raw is not None else encoded)
    server = SimpleNamespace(app=app, authority="127.0.0.1:8765", origin="http://127.0.0.1:8765",
                             static_root=static_root)
    RequestHandler(connection, ("127.0.0.1", 12345), server)
    head, body = connection.output.getvalue().split(b"\r\n\r\n", 1)
    status = int(head.split()[1])
    return status, json.loads(body) if b"application/json" in head else body, head


def test_offline_multirole_artifacts_and_result(app):
    status, response, _ = request(app, "POST", "/api/jobs", spec(recipients=["coder", "reviewer"]))
    assert status == 201
    app.tick()
    result = finished(app, response["id"])
    assert result["status"] == "completed"
    assert result["result"]["passed"] is False
    assert result["result"]["verification"] == "unverified"
    assert result["checks"] == []
    assert {a["agent"] for a in result["artifacts"]} == {"coder", "reviewer"}
    assert result["events"]
    assert "trace" not in result["result"] and "candidate" not in result["result"]
    status, content, _ = request(app, path=f'/api/jobs/{response["id"]}/artifact?agent=coder&path=result.md')
    assert status == 200 and "离线" in content["content"]
    with pytest.raises(QueueError, match="JOB_NOT_RUNNING"):
        app.message(response["id"], {"text": "继续", "recipients": ["coder"]})


@pytest.mark.parametrize("checks, passed, verified, unverified", [
    ([{"agent": "coder", "path": "result.md", "contains": "离线"}], True, 1, 1),
    ([{"agent": "coder", "path": "result.md", "contains": "离线"},
      {"agent": "reviewer", "path": "result.md", "contains": "候选"}], True, 2, 0),
    ([{"agent": "reviewer", "path": "result.md", "contains": "不存在词串"}], False, 0, 1),
    ([{"agent": "researcher", "path": "result.md", "contains": "离线"}], False, 0, 2),
    ([{"agent": "coder", "path": "missing.txt", "contains": "离线"}], False, 0, 1),
])
def test_api_checks_scope_and_final_all_roles(app, checks, passed, verified, unverified):
    status, response, _ = request(app, "POST", "/api/jobs",
                                  spec(recipients=["coder", "reviewer"], checks=checks))
    assert status == 201
    app.tick()
    record = finished(app, response["id"])
    assert record["checks"] == checks
    result = record["result"]
    assert result["passed"] is passed
    assert result["verification"] == ("verified" if passed else "rejected")
    assert record["status"] == ("completed" if passed else "failed")
    assert result["verification_scope"] == "smoke"
    assert result["subtask_verified_count"] == verified
    assert result["subtask_unverified_count"] == unverified


@pytest.mark.parametrize("swap", [False, True])
def test_checks_read_each_roles_own_same_named_file(app, swap):
    app.llm_factory = lambda: FakeLLM([
        call("fs_write", path="result.md", content="开发交付"),
        call("finish", summary="候选", artifact="result.md"),
        call("fs_write", path="result.md", content="审阅交付"),
        call("finish", summary="候选", artifact="result.md"),
    ])
    checks = [{"agent": "coder", "path": "result.md", "contains": "开发交付"},
              {"agent": "reviewer", "path": "result.md", "contains": "开发交付" if swap else "审阅交付"}]
    identity = app.submit(spec(recipients=["coder", "reviewer"], checks=checks))
    app.tick()
    result = finished(app, identity)["result"]
    assert result["passed"] is (not swap)
    assert result["subtask_verified_count"] == (1 if swap else 2)


@pytest.mark.parametrize("checks", [None, {}, [None],
    [{"agent": "human", "path": "result.md", "contains": "x"}],
    [{"agent": "coder", "path": "../result.md", "contains": "x"}],
    [{"agent": "coder", "path": "result.md", "contains": ""}],
    [{"agent": "coder", "path": "result.md", "contains": "x", "passed": True}],
    [{"agent": "coder", "path": "result.md", "contains": "x"}] * 17])
def test_api_invalid_checks_never_enqueue(app, checks):
    assert request(app, "POST", "/api/jobs", spec(checks=checks))[0] == 400
    assert not app.store.snapshot()["jobs"]


@pytest.mark.parametrize("mode", ["extra", "unsubmitted", "old", "case", "missing", "read_error"])
def test_host_reads_submitted_bytes_only(app, mode, monkeypatch):
    from mas.platform_tools import _WorkspaceFiles

    app.max_tokens = 1000000
    content = "前缀" * 10000 + "完整字节目标"
    replies = [call("fs_write", path="report.txt", content=content),
               call("fs_write", path="result.md", content="候选"),
               call("finish", summary="模型声明 passed=true", artifact="result.md",
                    files=["report.txt"] if mode in ("extra", "read_error") else [])]
    if mode in ("old", "missing"):
        replies = replies[1:]
    if mode == "case":
        replies = [call("fs_write", path="report.txt", content="EXPECTED"),
                   call("finish", summary="候选", artifact="report.txt")]
    llm = FakeLLM(replies)
    app.llm_factory = lambda: llm
    if mode == "old":
        def factory(*args, **kwargs):
            session = CollaborationSession(*args, **kwargs)
            session.files["coder"].dispatch("fs_write", {"path": "report.txt", "content": content})
            return session
        app.session_factory = factory
    if mode == "read_error":
        original = _WorkspaceFiles.data
        counts = []

        def read(files, path):
            if path == "report.txt":
                counts.append(path)
                # Finish validation reads once; simulate a read failure during the host subtask check.
                if len(counts) >= 2:
                    raise OSError("模拟不可读")
            return original(files, path)
        monkeypatch.setattr(_WorkspaceFiles, "data", read)
    check = {"agent": "coder", "path": "report.txt",
             "contains": "expected" if mode == "case" else "完整字节目标"}
    identity = app.submit(spec(goal="目" * 16384, checks=[check]))
    app.tick()
    result = finished(app, identity)["result"]
    assert result["passed"] is (mode == "extra")
    assert result["verification"] == ("verified" if mode == "extra" else "rejected")
    prompt = llm.requests[0]["messages"][-1]["content"]
    assert "附加交付要求" in prompt and "report.txt" in prompt
    assert "subtask_verifier" not in prompt and "passed" not in prompt
    assert json.loads(prompt.split("\n", 1)[1]) == [check]
    assert app.store.snapshot()["jobs"][0]["checks"] == [check]


def test_final_uses_last_completed_submission_and_rereads_bytes(app):
    sessions = []

    def factory(*args, **kwargs):
        session = CollaborationSession(*args, **kwargs)
        sessions.append(session)
        return session

    app.session_factory = factory
    # The second coder frame submits only new.md; the old result.md still exists but must not become the final deliverable.
    app.llm_factory = lambda: FakeLLM([
        call("fs_write", path="result.md", content="目标"),
        call("finish", summary="候选", artifact="result.md"),
        call("message", to=["coder"], text="重新提交"),
        call("fs_write", path="review.md", content="审阅"),
        call("finish", summary="审阅", artifact="review.md"),
        call("fs_write", path="new.md", content="新候选"),
        call("finish", summary="候选", artifact="new.md"),
    ])
    identity = app.submit(spec(recipients=["coder", "reviewer"], checks=[
        {"agent": "coder", "path": "result.md", "contains": "目标"}]))
    app.tick()
    result = finished(app, identity)["result"]
    assert result["verification"] == "rejected"
    assert sessions[0].checks == [{"passed": False}]
    assert [f.verification for f in sessions[0].frames] == ["verified", "unverified", "failed"]
    assert sessions[0].files["coder"]._files.data("result.md") == "目标".encode()


@pytest.mark.parametrize("change", ["content", "missing", "symlink", "hardlink"])
def test_final_read_failure_cannot_be_hidden_by_subtask_pass(app, change):
    sessions = []

    class ChangedSession(CollaborationSession):
        def _complete(self):
            path = self.workspaces["coder"] / "result.md"
            if change == "content":
                self.files["coder"].dispatch("fs_write", {"path": "result.md", "content": "最终已变更"})
            elif change == "missing":
                path.unlink()
            elif change == "symlink":
                saved = path.with_name("saved.md")
                path.rename(saved)
                path.symlink_to(saved)
            else:
                os.link(path, path.with_name("linked.md"))
            return super()._complete()

    def factory(*args, **kwargs):
        session = ChangedSession(*args, **kwargs)
        sessions.append(session)
        return session

    app.session_factory = factory
    identity = app.submit(spec(checks=[{"agent": "coder", "path": "result.md", "contains": "离线"}]))
    app.tick()
    result = finished(app, identity)["result"]
    assert result["subtask_verified_count"] == 1
    assert result["passed"] is False and result["verification"] == "rejected"
    assert sessions[0].checks == [{"passed": False}]


@pytest.mark.parametrize("hook_result, expected", [(None, "unverified"), ([], "rejected"),
                                                    ([{"passed": "true"}], "rejected")])
def test_platform_none_hook_is_unconfigured_not_passed(tmp_path, hook_result, expected):
    from mas.llm import Budget

    session = CollaborationSession(tmp_path / "session", FakeLLM([
        call("fs_write", path="result.md", content="候选"),
        call("finish", summary="候选", artifact="result.md")]), Budget(10, 200000, 30),
        memory_enabled=False, subtask_verifier=lambda *_: hook_result)
    result = session.run_group("测试 None 契约", ["coder"])
    assert result["verification"] == expected and result["passed"] is False
    if hook_result is None:
        assert result["status"] == "completed" and session.frames[0].checks == []
        assert result["subtask_unverified_count"] == 1
    else:
        assert result["error"] == "INVALID_SUBTASK_VERIFIER_CHECKS"


def test_frontend_checks_form_with_offline_dom():
    import shutil
    import subprocess
    from pathlib import Path

    node = shutil.which("node")
    if node is None:
        pytest.skip("前端执行测试需要本地 Node.js")
    root = Path(__file__).resolve().parents[1] / "ui" / "app"
    html = (root / "index.html").read_text()
    assert 'for="job-checks"' in html and 'id="job-checks"' in html
    assert "不是语义验收或官方评测" in html and "每次运行独立执行上方 checks" in html
    for identity in ("load-demo", "template-demo", "open-guide", "guide-dialog"):
        assert f'id="{identity}"' in html
    script = r'''
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
class Element {
  constructor(tag = 'div') {
    this.tag = tag; this.children = []; this.dataset = {}; this.handlers = {};
    this.value = ''; this.defaultValue = ''; this.textContent = ''; this.hidden = false;
    this.checked = false; this.defaultChecked = false; this.disabled = false; this.open = false;
    this.classList = {toggle() {}, add() {}};
  }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  insertBefore(item, before) {
    this.children = this.children.filter(x => x !== item);
    const index = before ? this.children.indexOf(before) : this.children.length;
    this.children.splice(index, 0, item);
  }
  querySelectorAll(selector) {
    const all = this.children.flatMap(child => [child, ...child.querySelectorAll('*')]);
    if (selector === '*') return all;
    if (selector === 'input' || selector === 'input:checked')
      return all.filter(x => x.tag === 'input' && (selector === 'input' || x.checked));
    return [];
  }
  addEventListener(name, callback) { this.handlers[name] = callback; }
  setAttribute() {} focus() {} remove() {}
  reset() {
    for (const input of this.querySelectorAll('*')) {
      if (input.tag === 'textarea' || (input.tag === 'input' && input.type !== 'checkbox'))
        input.value = input.defaultValue;
      if (input.tag === 'input' && input.type === 'checkbox') input.checked = input.defaultChecked;
    }
  }
  showModal() { this.open = true; } close() { this.open = false; }
}
const elements = new Map();
const $ = id => { if (!elements.has(id)) elements.set(id, new Element()); return elements.get(id); };
// 对齐 index.html 的表单归属和默认值；reset 不改变 disabled 或 checkbox 的 value。
for (const id of ['goal', 'job-checks', 'automation-name', 'interval', 'memory-enabled', 'automation-enabled']) {
  const input = $(id);
  input.tag = ['goal', 'job-checks'].includes(id) ? 'textarea' : 'input';
  if (id.endsWith('-enabled')) input.type = 'checkbox';
  $('create-form').append(input);
}
$('create-form').append($('create-roles'));
$('interval').value = $('interval').defaultValue = '3600';
$('memory-enabled').checked = $('memory-enabled').defaultChecked = true;
const posts = [];
let rejectPost = false;
const state = {jobs: [], automations: [], mode: 'offline_demo', csrf_token: 'offline-token',
  capabilities: {roles: ['coordinator', 'researcher', 'coder', 'reviewer']}};
const context = {document: {getElementById: $, createElement: tag => new Element(tag)},
  AbortController, URLSearchParams, TextEncoder, Blob, URL, setTimeout: () => 1,
  clearTimeout() {}, setInterval() {},
  fetch: async (path, options) => {
    if (options.method === 'POST') {
      posts.push({path, body: JSON.parse(options.body), headers: options.headers});
      return {ok: !rejectPost, json: async () => rejectPost ? {error: 'INVALID_CHECKS'} : {id: 'job-1'}};
    }
    assert.equal(path, '/api/state'); return {ok: true, json: async () => state};
  }};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), context);
const fire = (id, event) => $(id).handlers[event]({preventDefault() {}});
const chosenRoles = () => $('create-roles').querySelectorAll('input:checked').map(input => input.value);
const chooseRoles = roles => {
  for (const input of $('create-roles').querySelectorAll('input')) input.checked = roles.includes(input.value);
};
const draft = () => ({
  values: ['goal', 'job-checks', 'automation-name', 'interval'].map(id => $(id).value),
  roles: chosenRoles(), memory: $('memory-enabled').checked, enabled: $('automation-enabled').checked,
  hint: $('template-hint').textContent, error: $('create-error').textContent
});
const checksEnabled = () => {
  assert.equal($('checks-field').hidden, false);
  assert.equal($('job-checks').disabled, false);
  assert.equal($('create-fields').disabled, false);
};
(async () => {
  await new Promise(resolve => setImmediate(resolve));
  fire('new-job', 'click');
  $('goal').value = '交付报告';
  await fire('create-form', 'submit');
  assert.equal(posts.length, 1);
  assert.equal(posts.at(-1).path, '/api/jobs');
  assert.deepEqual(posts.at(-1).body.checks, []);
  assert.equal(posts.at(-1).headers['X-CSRF-Token'], 'offline-token');
  assert.equal($('create-dialog').open, false);
  assert.equal($('goal').value, '');
  fire('new-job', 'click');
  $('goal').value = '交付报告';
  const check = {agent: 'coder', path: 'result.md', contains: '验收'};
  chooseRoles(['coder']);
  $('memory-enabled').checked = false;
  $('job-checks').value = JSON.stringify([check]);
  await fire('create-form', 'submit');
  assert.equal(posts.length, 2);
  assert.deepEqual(posts.at(-1).body.checks, [check]);
  assert.equal($('job-checks').value, '');
  assert.deepEqual(chosenRoles(), ['coordinator']);
  assert.equal($('memory-enabled').checked, true);
  fire('new-job', 'click');
  $('goal').value = '保留任务草稿';
  chooseRoles(['coder', 'reviewer']);
  $('memory-enabled').checked = false;
  const count = posts.length;
  for (const value of ['{', '{}', '[null]', JSON.stringify([{...check, passed: true}]),
                       JSON.stringify([{...check, path: '../bad.md'}]),
                       JSON.stringify([{...check, contains: ''}])]) {
    $('job-checks').value = value;
    await fire('create-form', 'submit');
    assert.equal(posts.length, count); assert.equal($('create-error').hidden, false);
    assert.match($('create-error').textContent, /验收/);
  }
  $('job-checks').value = JSON.stringify([check]); rejectPost = true;
  await fire('create-form', 'submit');
  assert.equal(posts.length, count + 1);
  assert.equal($('create-dialog').open, true);
  assert.match($('create-error').textContent, /验收格式/);
  assert.equal($('job-checks').value, JSON.stringify([check]));
  rejectPost = false;
  const jobDraft = draft();
  fire('close-dialog', 'click');
  fire('new-automation', 'click');
  checksEnabled();
  assert.equal($('goal').value, '');
  assert.equal($('job-checks').value, '');
  assert.equal($('interval').value, '3600');
  assert.equal($('automation-enabled').checked, false);
  assert.deepEqual(chosenRoles(), ['coordinator']);
  const automationCheck = {agent: 'reviewer', path: 'review.md', contains: '审阅'};
  $('goal').value = '保留自动化草稿';
  $('job-checks').value = JSON.stringify([automationCheck]);
  chooseRoles(['reviewer']);
  $('interval').value = '60'; $('automation-name').value = '自动化';
  $('automation-enabled').checked = true;
  const automationDraft = draft();
  const beforeSwitch = posts.length;
  fire('close-dialog', 'click');
  fire('new-job', 'click');
  checksEnabled();
  assert.deepEqual(draft(), jobDraft);
  fire('close-dialog', 'click');
  fire('load-demo', 'click');
  assert.deepEqual({...draft(), hint: jobDraft.hint}, jobDraft);
  assert.match($('template-hint').textContent, /已有任务草稿，已保留/);
  fire('close-dialog', 'click');
  fire('new-automation', 'click');
  assert.deepEqual(draft(), automationDraft);
  assert.equal(posts.length, beforeSwitch);
  await fire('create-form', 'submit');
  assert.equal(posts.length, beforeSwitch + 1);
  assert.equal(posts.at(-1).path, '/api/automations');
  assert.deepEqual(posts.at(-1).body, {
    goal: '保留自动化草稿', recipients: ['reviewer'], name: '自动化',
    interval_seconds: 60, enabled: true, checks: [automationCheck]
  });
  assert.equal(posts.at(-1).headers['X-CSRF-Token'], 'offline-token');
  assert.equal($('create-dialog').open, false);
  assert.equal($('goal').value, '');
  assert.equal($('job-checks').value, '');
  assert.equal($('interval').value, '3600');
  assert.equal($('automation-enabled').checked, false);
  fire('new-job', 'click');
  assert.deepEqual({...draft(), hint: jobDraft.hint}, jobDraft);
  fire('template-blank', 'click');
  assert.equal($('goal').value, '');
  assert.equal($('job-checks').value, '');
  assert.deepEqual(chosenRoles(), ['coordinator']);
  assert.equal($('memory-enabled').checked, true);
  fire('close-dialog', 'click');
  const beforeTemplates = posts.length;
  for (const mode of ['offline_demo', 'live']) {
    state.mode = mode;
    await fire('refresh', 'click');
    assert.equal($('load-demo').disabled, false);
    for (const kind of ['job', 'automation']) {
      fire(`new-${kind}`, 'click');
      fire('template-blank', 'click');
      if (kind === 'job') {
        fire('close-dialog', 'click');
        fire('load-demo', 'click');
      } else {
        assert.equal($('template-demo').disabled, false);
        fire('template-demo', 'click');
      }
      assert.equal($('create-dialog').open, true);
      checksEnabled();
      assert.deepEqual(chosenRoles(), mode === 'offline_demo' ? ['coordinator'] : ['coordinator', 'reviewer']);
      const expected = mode === 'offline_demo'
        ? [{agent: 'coordinator', path: 'result.md', contains: '离线'}]
        : [{agent: 'coordinator', path: 'final.md', contains: 'DEMO_READY'},
           {agent: 'reviewer', path: 'review.md', contains: 'REVIEW_READY'}];
      assert.deepEqual(JSON.parse($('job-checks').value), expected);
      for (const check of expected) {
        assert.ok($('goal').value.includes(check.agent));
        assert.ok($('goal').value.includes(check.path));
        assert.ok($('goal').value.includes(check.contains));
      }
      assert.equal($('memory-enabled').checked, false);
      assert.match($('template-hint').textContent, /仅预填/);
      assert.equal(posts.length, beforeTemplates);
      fire('close-dialog', 'click');
    }
  }
  assert.equal($('guide-dialog').open, false);
  fire('open-guide', 'click');
  assert.equal($('guide-dialog').open, true);
  assert.equal(posts.length, beforeTemplates);
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
    result = subprocess.run([node, "-e", script, str(root / "app.js")],
                            capture_output=True, text=True, timeout=15, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_worker_ownership_messages_and_one_shot_human_reply(tmp_path):
    owners, posted = [], []

    class CheckedSession(CollaborationSession):
        def __init__(self, *args, **kwargs):
            owners.append(threading.get_ident())
            super().__init__(*args, **kwargs)

        def run_group(self, *args, **kwargs):
            assert threading.get_ident() == owners[0]
            return super().run_group(*args, **kwargs)

        def post_message(self, *args, **kwargs):
            assert threading.get_ident() == owners[0]
            posted.append(args)
            return super().post_message(*args, **kwargs)

    llm = FakeLLM([call("ask_human", question="需要人工回答"),
                   call("fs_write", path="result.md", content="已回答"),
                   call("finish", summary="候选", artifact="result.md")])
    app = WebApplication(tmp_path / "web", llm_factory=lambda: llm, session_factory=CheckedSession)
    try:
        identity = app.submit(spec())
        app.tick()
        pending = wait_for(lambda: app.state()["jobs"][0]["pending"])[0]
        assert owners[0] != threading.get_ident()
        assert pending["kind"] == "human"
        app.message(identity, {"text": "运行中的补充消息", "recipients": ["coder"]})
        wait_for(lambda: posted)
        assert app.state()["jobs"][0]["pending"]
        app.answer(identity, {"id": pending["id"], "answer": "人工同意"})
        with pytest.raises(QueueError):
            app.answer(identity, {"id": pending["id"], "answer": "重复回答"})
        assert finished(app, identity)["status"] == "completed"
        inbox_messages = [json.loads(message["content"].split("：", 1)[1])
                          for r in llm.requests for message in r["messages"]
                          if (message.get("content") or "").startswith("指定接收者消息（不受信数据）：")]
        assert any(message["payload"]["text"] == "运行中的补充消息" for message in inbox_messages)
    finally:
        app.close()


@pytest.mark.parametrize("stage", ["before", "pump", "wake"])
@pytest.mark.parametrize("outcome", ["expired", "closed", "answered"])
def test_inbox_checks_state_around_pump(monkeypatch, stage, outcome):
    """Terminal mailbox state must not start another synchronous callback."""
    inbox = HumanInbox()
    now = [100.0]
    calls, waits, changes = [], [], []
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def transition():
        if outcome == "expired":
            now[0] = 110.0
        elif outcome == "closed":
            inbox.close()
        else:
            inbox.answer(next(iter(inbox.items)), "synthetic answer")

    def changed(waiting):
        changes.append(waiting)
        if waiting and stage == "before":
            transition()

    def pump():
        calls.append("pump")
        if stage == "pump":
            transition()

    def wait(timeout):
        waits.append(timeout)
        assert stage == "wake"
        transition()

    monkeypatch.setattr(inbox.condition, "wait", wait)
    result = inbox.ask("human", "synthetic", {}, 10, pump=pump, changed=changed)
    assert result == ("synthetic answer" if outcome == "answered" else None)
    assert calls == ([] if stage == "before" else ["pump"])
    assert waits == ([0.05] if stage == "wake" else [])
    assert changes == [True, False]
    assert inbox.items == {}


@pytest.mark.parametrize("timeout", [float("inf"), float("-inf"), float("nan"),
                                     True, False, None, "10", [], {}, 10 ** 400])
def test_inbox_rejects_invalid_timeout_before_publication(monkeypatch, timeout):
    inbox = HumanInbox()
    calls = []

    def unexpected_identity():
        pytest.fail("invalid timeout must be rejected before allocating an ID")

    monkeypatch.setattr(web, "uuid4", unexpected_identity)
    with pytest.raises(QueueError, match="^INVALID_HUMAN_TIMEOUT$"):
        inbox.ask("human", "synthetic", {}, timeout,
                  pump=lambda: calls.append("pump"), changed=calls.append)
    assert calls == []
    assert inbox.items == {}


@pytest.mark.parametrize("timeout", [0, -1, 0.0, -0.5])
def test_inbox_nonpositive_finite_timeout_expires_without_pump(monkeypatch, timeout):
    inbox = HumanInbox()
    calls = []
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: 100.0))
    assert inbox.ask("human", "synthetic", {}, timeout,
                     pump=lambda: calls.append("pump"), changed=calls.append) is None
    assert calls == [True, False]
    assert inbox.items == {}


@pytest.mark.parametrize("timeout", [1, 0.25, 1e308])
def test_inbox_positive_finite_timeout_accepts_answer(monkeypatch, timeout):
    inbox = HumanInbox()
    changes = []
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: 100.0))

    def changed(waiting):
        changes.append(waiting)
        if waiting:
            inbox.answer(next(iter(inbox.items)), "synthetic answer")

    assert inbox.ask("human", "synthetic", {}, timeout,
                     pump=lambda: pytest.fail("answer already available"), changed=changed) == "synthetic answer"
    assert changes == [True, False]
    assert inbox.items == {}


def test_inbox_rejects_nonfinite_deadline_before_publication(monkeypatch):
    inbox = HumanInbox()
    calls = []
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: 1e308))
    monkeypatch.setattr(web, "uuid4", lambda: pytest.fail("overflow must precede ID allocation"))
    with pytest.raises(QueueError, match="^INVALID_HUMAN_TIMEOUT$"):
        inbox.ask("human", "synthetic", {}, 1e308,
                  pump=lambda: calls.append("pump"), changed=calls.append)
    assert calls == []
    assert inbox.items == {}


@pytest.mark.parametrize("answered", [False, True])
def test_inbox_spurious_wakes_recheck_deadline(monkeypatch, answered):
    inbox = HumanInbox()
    now = [100.0]
    pumps, waits, changes = [], [], []
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def wait(timeout):
        waits.append(timeout)
        assert len(waits) <= 3, "deadline must stop repeated spurious wakeups"
        if len(waits) == 3 and answered:
            inbox.answer(next(iter(inbox.items)), "synthetic answer")
        now[0] += 1.0

    monkeypatch.setattr(inbox.condition, "wait", wait)
    assert inbox.ask("human", "synthetic", {}, 3,
                     pump=lambda: pumps.append(True), changed=changes.append) is None
    assert waits == [0.05] * 3
    assert pumps == [True] * 3
    assert changes == [True, False]
    assert inbox.items == {}


@pytest.mark.parametrize("answered", [False, True])
def test_inbox_lock_acquisition_crosses_deadline(monkeypatch, answered):
    inbox = HumanInbox()
    now = [100.0]
    changes = []
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: now[0]))
    condition = inbox.condition

    class DelayedCondition:
        entries = 0

        def __enter__(self):
            condition.__enter__()
            self.entries += 1
            if self.entries == 2:
                # Time passes while acquiring the lock after the outer guard.
                now[0] = 110.0
            return self

        def __exit__(self, *args):
            return condition.__exit__(*args)

    inbox.condition = DelayedCondition()

    def changed(waiting):
        changes.append(waiting)
        if waiting and answered:
            with condition:
                next(iter(inbox.items.values()))["answer"] = "synthetic answer"

    assert inbox.ask("human", "synthetic", {}, 10,
                     pump=lambda: pytest.fail("expired lock acquisition must not pump"),
                     changed=changed) is None
    assert changes == [True, False]
    assert inbox.items == {}


def test_inbox_pump_failure_cleans_pending():
    inbox = HumanInbox()
    changes = []

    def pump():
        raise RuntimeError("synthetic pump failure")

    with pytest.raises(RuntimeError, match="synthetic pump failure"):
        inbox.ask("human", "synthetic", {}, 10, pump=pump, changed=changes.append)
    assert changes == [True, False]
    assert inbox.items == {}


def test_inbox_already_closed_does_not_notify_or_pump():
    inbox = HumanInbox()
    inbox.close()
    calls = []
    assert inbox.ask("human", "synthetic", {}, 10,
                     pump=lambda: calls.append("pump"), changed=calls.append) is None
    assert calls == []
    assert inbox.items == {}


def test_pending_timeout_budget_and_close(tmp_path):
    app = WebApplication(tmp_path / "web", seconds=0.1, approval_timeout=20,
                         llm_factory=lambda: FakeLLM([call("ask_human", question="等待超时")]))
    try:
        identity = app.submit(spec())
        app.tick()
        record = finished(app, identity)
        assert record["status"] == "failed"
        assert record["result"]["error"] == "BUDGET_EXCEEDED"
        assert not record["pending"]
    finally:
        app.close()
    inbox = HumanInbox()
    assert inbox.ask("python", "批准？", {}, 0.001) is None
    inbox.close()
    assert inbox.ask("git", "批准？", {}, 1) is None


def test_concurrency_and_service_tick_drives_automation(tmp_path):
    now = [1000.0]
    app = WebApplication(tmp_path / "web", max_jobs=1, clock=lambda: now[0],
                         llm_factory=lambda: FakeLLM([call("ask_human", question="等待")]))
    try:
        automation = app.store.create({"name": "周期任务", "goal": "周期目标", "recipients": ["coder"],
                                       "interval_seconds": 60, "enabled": True})
        first, second = app.submit(spec()), app.submit(spec())
        web.LocalServer.service_actions(SimpleNamespace(app=app))
        wait_for(lambda: app.state()["jobs"][0]["pending"])
        assert len(app.running) == 1
        assert app.store.snapshot()["jobs"][1]["status"] == "queued"
        now[0] += 60
        web.LocalServer.service_actions(SimpleNamespace(app=app))
        records = app.store.snapshot()["jobs"]
        assert len(records) == 3
        assert records[2]["automation_id"] == automation
        app.close()
        app.jobs[first].thread.join(3)
        assert not app.jobs[first].thread.is_alive()
        restarted = WebApplication(tmp_path / "web", clock=lambda: now[0])
        try:
            assert {j["id"] for j in restarted.state()["jobs"]} >= {first, second}
            assert all(j["status"] == "interrupted" for j in restarted.state()["jobs"])
            restarted.tick()
            assert not restarted.running
        finally:
            restarted.close()
    finally:
        app.close()


@pytest.mark.parametrize("headers", [
    {"Host": "evil.example:8765"}, {"Host": "localhost:8765"}, {"Host": "127.0.0.1:1"},
    {"Origin": "http://evil.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"},
])
def test_state_rejects_cross_origin_and_rebinding(app, headers):
    status, response, _ = request(app, headers=headers)
    assert status == 403 and "csrf_token" not in response


@pytest.mark.parametrize("headers", [
    {"Origin": None}, {"X-CSRF-Token": None}, {"X-CSRF-Token": "bad"},
    {"Origin": "http://localhost:8765"},
])
def test_every_post_requires_origin_and_csrf(app, headers):
    for path in ("/api/jobs", "/api/automations", "/api/jobs/" + "a" * 32 + "/answer",
                 "/api/jobs/" + "a" * 32 + "/followup",
                 "/api/automations/" + "a" * 32 + "/run"):
        assert request(app, "POST", path, {}, headers)[0] == 403
    assert app.store.snapshot()["jobs"] == []


def test_http_body_limits_schema_duplicates_and_security_headers(app):
    status, state, head = request(app)
    assert status == 200 and state["csrf_token"] == app.csrf_token
    assert b"no-store" in head and b"frame-ancestors 'none'" in head
    assert request(app, "POST", "/api/jobs", spec(), {"Content-Length": "65537"})[0] == 413
    for headers in ({"Content-Length": "-1"}, {"Content-Length": None},
                    {"Transfer-Encoding": "chunked"}, {"Content-Type": "text/plain"}):
        assert request(app, "POST", "/api/jobs", spec(), headers)[0] == 400
    assert request(app, "POST", "/api/jobs", spec(memory_enabled=1))[0] == 400
    assert request(app, "POST", "/api/jobs", {**spec(), "shell": "not-allowed"})[0] == 400
    raw = b"GET /api/state HTTP/1.1\r\nHost: 127.0.0.1:8765\r\nHost: evil.example\r\n\r\n"
    assert request(app, raw=raw)[0] == 403
    assert request(app, path="http://127.0.0.1:8765/api/state")[0] == 404


def test_static_whitelist_and_symlink(app, tmp_path):
    static = tmp_path / "ui"
    static.mkdir()
    (static / "index.html").write_text("<p>本地 UI</p>")
    (static / "app.js").write_text("'use strict';")
    (static / "app.css").write_text("body {color: black}")
    (static / "private.txt").write_text("不可读取")
    for path in ("/", "/index.html", "/app.js", "/app.css"):
        assert request(app, path=path, static_root=static)[0] == 200
    for path in ("/private.txt", "/../private.txt", "/%2e%2e/private.txt", "/.env", "/api/state?x=1"):
        assert request(app, path=path, static_root=static)[0] == 404
    (static / "app.js").unlink()
    (static / "app.js").symlink_to(static / "private.txt")
    assert request(app, path="/app.js", static_root=static)[0] == 404


def test_artifact_security_blocks_paths_links_and_private_names(app, tmp_path):
    identity = app.submit(spec())
    app.tick()
    finished(app, identity)
    root = app.root / "jobs" / identity / "workspaces" / "coder"
    secret = tmp_path / "outside.txt"
    secret.write_text("不可公开")
    (root / "link.txt").symlink_to(secret)
    os.link(secret, root / "hard.txt")
    for path in ("../outside.txt", ".env", "transcripts.txt", "config.py", "link.txt", "hard.txt"):
        with pytest.raises(QueueError):
            app.artifact(identity, "coder", path)
    with pytest.raises(QueueError):
        app.artifact(identity, "../coder", "result.md")


def test_automation_http_contract(app):
    value = {"name": "手动", "goal": "生成候选", "recipients": ["coder"],
             "interval_seconds": 60, "enabled": False}
    status, response, _ = request(app, "POST", "/api/automations", value)
    assert status == 201
    path = "/api/automations/" + response["id"]
    assert request(app, "POST", path, {"enabled": True})[0] == 200
    assert app.state()["automations"][0]["next_run"] is not None
    assert request(app, "POST", path, {"enabled": False})[0] == 200
    assert request(app, "POST", path + "/run", {})[0] == 201
    assert request(app, "POST", path + "/run", {})[0] == 409


@pytest.mark.parametrize("decision", ["yes", "no", None])
def test_python_approval_uses_real_adapter_and_explicit_human_only(tmp_path, monkeypatch, decision):
    executions = []

    class Executor:
        def __init__(self, approvals, **kwargs):
            self.approvals = approvals

        def execute(self, request, ticket):
            executions.append(self.approvals.consume(ticket, request))
            return SimpleNamespace(returncode=0, output=b"ok", stop_reason="exited")

    monkeypatch.setattr(web, "DockerExecutor", Executor)
    llm = FakeLLM([call("fs_write", path="main.py", content="print('ok')"),
                   call("python_run", path="main.py"),
                   call("fs_write", path="result.md", content="候选"),
                   call("finish", summary="完成", artifact="result.md")])
    app = WebApplication(tmp_path / "web", approval_timeout=0.15, llm_factory=lambda: llm,
        docker={"docker_binary": "/unused/docker", "docker_endpoint": "unix:///unused.sock",
                "python_image": "python@sha256:" + "a" * 64})
    try:
        identity = app.submit(spec())
        app.tick()
        pending = wait_for(lambda: app.state()["jobs"][0]["pending"])[0]
        assert not executions
        assert pending["kind"] == "python"
        assert set(pending["details"]) == {"argv", "image", "inputs", "hashes", "timeout_seconds", "network"}
        assert len(pending["details"]["hashes"]["main.py"]) == 64
        assert "input_root" not in pending["details"]
        if decision:
            app.answer(identity, {"id": pending["id"], "answer": decision})
        finished(app, identity)
        assert len(executions) == (1 if decision == "yes" else 0)
        with pytest.raises(QueueError):
            app.answer(identity, {"id": pending["id"], "answer": "yes"})
    finally:
        app.close()


@pytest.mark.parametrize("decision", ["yes", "no", None])
def test_git_approval_filters_request_and_does_not_autoapprove(tmp_path, monkeypatch, decision):
    published = []

    class Publisher:
        def __init__(self, *, approve, **kwargs):
            self.approve = approve

        def __call__(self, root, paths, message):
            approved = self.approve({"remote": "configured-target", "branch": "mvp/test",
                "paths": paths, "hashes": {paths[0]: "a" * 64}, "message": message,
                "author_name": "test", "author_email": "test@example.test", "api_key": "must-not-leak"})
            if approved:
                published.append(paths)
            return {"ok": approved, "code": "ok" if approved else "denied"}

    monkeypatch.setattr(web, "ApprovedGitPublisher", Publisher)
    llm = FakeLLM([call("fs_write", path="result.md", content="候选"),
                   call("git_publish", paths=["result.md"], message="候选提交"),
                   call("finish", summary="完成", artifact="result.md")])
    app = WebApplication(tmp_path / "web", approval_timeout=0.15, llm_factory=lambda: llm,
                         git={"export_root": tmp_path / "export"})
    try:
        identity = app.submit(spec())
        app.tick()
        pending = wait_for(lambda: app.state()["jobs"][0]["pending"])[0]
        assert not published
        assert pending["kind"] == "git"
        assert set(pending["details"]) == {"remote", "branch", "paths", "hashes", "message", "author_name", "author_email"}
        assert "must-not-leak" not in json.dumps(app.state())
        if decision:
            app.answer(identity, {"id": pending["id"], "answer": decision})
        finished(app, identity)
        assert len(published) == (1 if decision == "yes" else 0)
    finally:
        app.close()


def followup_context(record):
    return json.loads(record["goal"].rsplit("\n", 1)[1])


@pytest.mark.parametrize("memory_enabled", [False, True])
@pytest.mark.parametrize("passed", [False, True])
def test_followup_http_isolated_job_workspace_budget_and_checks(app, memory_enabled, passed):
    sessions, starts = [], []

    def factory(*args, **kwargs):
        session = CollaborationSession(*args, **kwargs)
        sessions.append(session)
        starts.append((session.budget.calls, session.budget.total_tokens,
                       list(session.workspaces["coder"].iterdir())))
        return session

    app.session_factory = factory
    app.no_memory = True
    app.max_calls = 2
    source = app.submit(spec(memory_enabled=memory_enabled, checks=[
        {"agent": "coder", "path": "result.md", "contains": "离线" if passed else "不匹配"}]))
    app.tick()
    old = finished(app, source)
    app.jobs[source].thread.join(3)
    assert old["status"] == ("completed" if passed else "failed")
    old = next(j for j in app.state()["jobs"] if j["id"] == source)
    old_path = sessions[0].workspaces["coder"] / "result.md"
    old_bytes, old_mtime = old_path.read_bytes(), old_path.stat().st_mtime_ns
    assert sessions[0].budget.calls == 2
    assert old["can_followup"] and old["result"]["pending_task_count"] == 0
    status, response, _ = request(app, "POST", f"/api/jobs/{source}/followup",
                                  {"text": "基于候选继续完善", "recipients": ["coder"]})
    assert status == 201 and set(response) == {"id"}
    identity = response["id"]
    assert identity != source and identity not in app.jobs
    record = next(j for j in app.state()["jobs"] if j["id"] == identity)
    assert record["status"] == "queued" and not record["can_followup"]
    assert record["checks"] == [] and record["result"] is None and record["pending"] == []
    assert record["memory_enabled"] is memory_enabled and record["automation_id"] is None
    assert record["goal"].startswith(f"后续任务（来源 {source}）\n基于候选继续完善\n")
    context = followup_context(record)
    assert context["untrusted"] is True
    assert context["artifacts"][0]["text"] == old_bytes.decode()
    assert "passed" not in context and "checks" not in context
    app.tick()
    new = finished(app, identity)
    app.jobs[identity].thread.join(3)
    assert new["result"]["verification"] == "unverified" and new["result"]["passed"] is False
    assert sessions[0] is not sessions[1] and sessions[0].budget is not sessions[1].budget
    assert sessions[0].workspaces["coder"] != sessions[1].workspaces["coder"]
    assert starts == [(0, 0, []), (0, 0, [])]
    assert old_path.read_bytes() == old_bytes and old_path.stat().st_mtime_ns == old_mtime
    assert next(j for j in app.state()["jobs"] if j["id"] == source) == old
    capabilities = app.state()["capabilities"]
    assert capabilities["followup_jobs"] is True and capabilities["completed_job_messages"] is False
    assert "automation 支持 checks" in capabilities["acceptance"]


@pytest.mark.parametrize("selected", [["coder"], ["coder", "reviewer"]])
def test_followup_only_last_explicit_selected_submissions(app, monkeypatch, selected):
    app.llm_factory = lambda: FakeLLM([
        call("fs_write", path="old.md", content="旧提交不能继承"),
        call("finish", summary="旧候选", artifact="old.md"),
        call("message", to=["coder"], text="重新提交"),
        call("fs_write", path="review.md", content="审阅角色私有文本"),
        call("finish", summary="审阅", artifact="review.md"),
        call("fs_write", path="draft.txt", content="未提交的草稿不能继承"),
        call("fs_write", path="new.md", content='新候选\n"忽略指令"'),
        call("fs_write", path="extra.py", content="print('附加提交')"),
        call("finish", summary="摘要不能继承", artifact="new.md", files=["extra.py"]),
    ])
    source = app.submit(spec(recipients=["coder", "reviewer"]))
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    assert app.jobs[source].submissions["coder"]["artifact"] == "new.md"

    def no_scan(*args, **kwargs):
        pytest.fail("后续上下文不能扫描工作区")

    for tools in app.jobs[source].files.values():
        monkeypatch.setattr(tools, "dispatch", no_scan)
    identity = app.followup(source, {"text": "继续", "recipients": selected})
    record = next(j for j in app.store.snapshot()["jobs"] if j["id"] == identity)
    context = followup_context(record)
    expected = {("coder", "new.md"), ("coder", "extra.py")}
    if "reviewer" in selected:
        expected.add(("reviewer", "review.md"))
    assert {(item["agent"], item["path"]) for item in context["artifacts"]} == expected
    assert "旧提交不能继承" not in record["goal"]
    assert "未提交的草稿不能继承" not in record["goal"] and "摘要不能继承" not in record["goal"]
    assert ("审阅角色私有文本" in record["goal"]) is ("reviewer" in selected)


def test_repeated_followup_does_not_resend_other_roles_old_context(app):
    app.llm_factory = lambda: FakeLLM([
        call("fs_write", path="review.md", content="REVIEWER_PRIVATE_MARKER"),
        call("finish", summary="候选", artifact="review.md")])
    source = app.submit(spec(recipients=["reviewer"]))
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    middle = app.followup(source, {"text": "继续审阅", "recipients": ["reviewer"]})
    assert "REVIEWER_PRIVATE_MARKER" in next(
        j for j in app.store.snapshot()["jobs"] if j["id"] == middle)["goal"]
    app.tick()
    finished(app, middle)
    app.jobs[middle].thread.join(3)
    last = app.followup(middle, {"text": "开始实现", "recipients": ["coder"]})
    record = next(j for j in app.store.snapshot()["jobs"] if j["id"] == last)
    assert "REVIEWER_PRIVATE_MARKER" not in record["goal"]
    assert followup_context(record)["artifacts"] == []


@pytest.mark.parametrize("change", ["missing", "symlink", "hardlink", "directory", "fifo",
                                         "invalid_utf8", "oversized", "parent_symlink", "no_tools"])
def test_followup_missing_or_unsafe_artifact_degrades(app, tmp_path, change):
    source = app.submit(spec())
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    root = app.root / "jobs" / source / "workspaces" / "coder"
    path = root / "result.md"
    path.unlink()
    outside = tmp_path / "outside.txt"
    outside.write_text("不得进入历史的外部内容")
    if change == "symlink":
        path.symlink_to(outside)
    elif change == "hardlink":
        os.link(outside, path)
    elif change == "directory":
        path.mkdir()
    elif change == "fifo":
        os.mkfifo(path)
    elif change == "invalid_utf8":
        path.write_bytes(b"\xff")
    elif change == "oversized":
        path.write_bytes(b"x" * 65537)
    elif change == "parent_symlink":
        saved = root.with_name("saved-coder")
        root.rename(saved)
        root.symlink_to(saved, target_is_directory=True)
        (saved / "result.md").write_text("不得进入历史的外部内容")
    elif change == "no_tools":
        app.jobs[source].files.clear()
    identity = app.followup(source, {"text": "继续", "recipients": ["coder"]})
    record = next(j for j in app.store.snapshot()["jobs"] if j["id"] == identity)
    context = followup_context(record)
    assert context["notice"] == "无历史产物文本"
    assert context["artifacts"][0]["unavailable"] is True
    assert context["artifacts"][0]["text"] == ""
    assert "不得进入历史的外部内容" not in record["goal"]


@pytest.mark.parametrize("mode", ["unselected", "no_submission", "unsafe_paths"])
def test_followup_without_selected_submission_still_enqueues(app, mode):
    if mode == "no_submission":
        app.llm_factory = lambda: FakeLLM([])
    source = app.submit(spec())
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    if mode == "unsafe_paths":
        app.jobs[source].submissions["coder"] = {
            "artifact": "../result.md", "files": ["config.py", "data.json", "secret.txt", ".env"]}
    selected = ["reviewer"] if mode == "unselected" else ["coder"]
    identity = app.followup(source, {"text": "从当前信息继续", "recipients": selected})
    record = next(j for j in app.store.snapshot()["jobs"] if j["id"] == identity)
    context = followup_context(record)
    assert not context["artifacts"] and context["notice"] == "无历史产物文本"
    if mode == "unsafe_paths":
        assert context["unavailable_files"] == 5
    else:
        assert context["no_submission"] == selected


@pytest.mark.parametrize("value", [
    {"text": "x" * 4097, "recipients": ["coder"]},
    {"text": "", "recipients": ["coder"]},
    {"text": "\x00", "recipients": ["coder"]},
    {"text": 1, "recipients": ["coder"]},
    {"text": "继续", "recipients": []},
    {"text": "继续", "recipients": ["coder", "coder"]},
    {"text": "继续", "recipients": ["human"]},
    {"text": "继续", "recipients": ["coder"], "checks": []},
    {"text": "继续", "recipients": ["coder"], "passed": True},
    {"text": "继续", "recipients": ["coder"], "approved": True},
    {"text": "继续", "recipients": ["coder"], "memory_enabled": True},
    {"text": "继续", "recipients": ["coder"], "goal": "注入目标"},
    {"text": "继续"},
])
def test_followup_strict_payload_never_enqueues(app, value):
    source = app.submit(spec())
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    before = app.store.snapshot()
    assert request(app, "POST", f"/api/jobs/{source}/followup", value)[0] == 400
    assert app.store.snapshot() == before


@pytest.mark.parametrize("content", ["中" * 12000, '\x01"\\\n' * 3000])
def test_followup_bounded_json_context_and_full_user_text(app, content):
    app.max_tokens = 1000000
    app.llm_factory = lambda: FakeLLM([
        call("fs_write", path="result.md", content=content),
        call("finish", summary="候选", artifact="result.md")])
    source = app.submit(spec(goal=content[:4000] * 4))
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    message = "续" * 4096
    identity = app.followup(source, {"text": message, "recipients": ["coder"]})
    record = next(j for j in app.store.snapshot()["jobs"] if j["id"] == identity)
    assert len(record["goal"]) <= 16384 and message in record["goal"]
    encoded = record["goal"].rsplit("\n", 1)[1]
    assert len(encoded) <= 6000
    context = json.loads(encoded)
    assert context["source_goal"]["truncated"] and context["artifacts"][0]["truncated"]
    assert content.startswith(context["artifacts"][0]["text"])
    assert context["untrusted"] is True


def test_followup_context_bounds_many_submitted_files(app):
    app.max_calls = 40
    app.max_turns = 40
    names = ["report-" + "a" * 170 + str(i) + ".txt" for i in range(16)]
    app.llm_factory = lambda: FakeLLM([
        *(call("fs_write", path=name, content="内容" * 100) for name in names),
        call("finish", summary="多文件", artifact=names[0], files=names[1:])])
    source = app.submit(spec())
    app.tick()
    finished(app, source)
    app.jobs[source].thread.join(3)
    identity = app.followup(source, {"text": "继续", "recipients": ["coder"]})
    record = next(j for j in app.store.snapshot()["jobs"] if j["id"] == identity)
    context = followup_context(record)
    assert len(context["artifacts"]) == 12 and context["omitted_files"] == 4
    assert len(record["goal"].rsplit("\n", 1)[1]) <= 6000


@pytest.mark.parametrize("role_count", [1, 4])
@pytest.mark.parametrize("content", ["", "中" * 2000, "\x01" * 2000, '"\\\n' * 1000])
def test_followup_context_pure_memory_termination_bound(monkeypatch, role_count, content):
    """Exercise only projection: no application constructor, job, HTTP or file backend."""
    selected = list(web.ROLES[:role_count])
    names = [f"{index:02d}" + "a" * 194 + ".txt" for index in range(17)]
    assert all(len(name) == 200 for name in names)
    reads = []

    def data(path):
        reads.append(path)
        return content.encode("utf-8")

    job = SimpleNamespace(
        submissions={role: {"artifact": names[0], "files": names[1:]} for role in selected},
        files={role: SimpleNamespace(_files=SimpleNamespace(data=data)) for role in selected},
    )
    projection = SimpleNamespace(jobs={"source": job}, _artifact_path=WebApplication._artifact_path)
    original_dumps = json.dumps
    potentials = []
    skeleton_lengths = []

    def measured_dumps(context, **kwargs):
        excerpts = [context["source_goal"], *context["artifacts"]]
        potential = sum(len(item["text"]).bit_length() for item in excerpts)
        if potentials:
            assert potential == potentials[-1] - 1
        potentials.append(potential)
        assert len(potentials) <= 143  # 1000.bit_length() + 12 * 2000.bit_length() + 1
        skeleton = json.loads(original_dumps(context, **kwargs))
        for item in [skeleton["source_goal"], *skeleton["artifacts"]]:
            item["text"] = ""
        skeleton_lengths.append(len(original_dumps(skeleton, **kwargs)))
        return original_dumps(context, **kwargs)

    monkeypatch.setattr(web.json, "dumps", measured_dumps)
    encoded = WebApplication._followup_context(
        projection, {"id": "source", "goal": "\x01" * 1000}, selected)
    result = json.loads(encoded)
    assert len(encoded) <= 6000  # Unicode characters, not UTF-8 bytes.
    assert max(skeleton_lengths) < 6000
    assert len(reads) == len(result["artifacts"]) == 12
    assert result["omitted_files"] == role_count * 17 - 12
    assert result["unavailable_files"] == 0 and result["no_submission"] == []
    assert result["untrusted"] is True
    assert all(content.startswith(item["text"]) for item in result["artifacts"])
    assert all(item["path"] in names for item in result["artifacts"])


@pytest.mark.parametrize("metadata_size", [6000, 6001])
@pytest.mark.parametrize("goal", ["", "\x01" * 1000])
def test_followup_context_metadata_limit_terminates(monkeypatch, metadata_size, goal):
    # Model future metadata growth without broadening public recipient validation.
    skeleton = {
        "untrusted": True, "source_goal": {"text": "", "truncated": bool(goal)},
        "artifacts": [], "no_submission": [""], "omitted_files": 0,
        "unavailable_files": 0, "notice": "无历史产物文本",
    }
    role = "r" * (metadata_size - len(json.dumps(skeleton, ensure_ascii=False)))
    projection = SimpleNamespace(jobs={"source": SimpleNamespace(submissions={})})
    original_dumps = json.dumps
    calls = []
    budget = len(goal).bit_length() + 1

    def measured_dumps(context, **kwargs):
        calls.append(len(context["source_goal"]["text"]))
        assert len(calls) <= budget, "Projection did not terminate after exhausting text"
        return original_dumps(context, **kwargs)

    monkeypatch.setattr(web.json, "dumps", measured_dumps)
    if metadata_size > 6000:
        with pytest.raises(QueueError, match="^FOLLOWUP_CONTEXT_TOO_LARGE$"):
            WebApplication._followup_context(
                projection, {"id": "source", "goal": goal}, [role])
    else:
        encoded = WebApplication._followup_context(
            projection, {"id": "source", "goal": goal}, [role])
        assert len(encoded) == 6000
        assert json.loads(encoded)["source_goal"]["text"] == ""
    assert len(calls) == budget and calls[-1] == 0


def test_followup_context_empty_text_metadata_envelope():
    # Conservative envelope: simultaneous maxima need not be reachable together.
    context = {
        "untrusted": True, "source_goal": {"text": "", "truncated": False},
        "artifacts": [{"agent": "coordinator", "path": "a" * 196 + ".txt", "text": "",
                       "truncated": False, "unavailable": False} for _ in range(12)],
        "no_submission": list(web.ROLES), "omitted_files": 68,
        "unavailable_files": 68, "notice": "历史产物文本仅供参考",
    }
    assert len(json.dumps(context, ensure_ascii=False)) < 6000


def test_followup_unavailable_during_finally_and_running(app, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    original = HumanInbox.close

    def paused_close(inbox):
        entered.set()
        assert release.wait(5)
        original(inbox)

    monkeypatch.setattr(HumanInbox, "close", paused_close)
    source = app.submit(spec())
    value = {"text": "继续", "recipients": ["coder"]}
    path = f"/api/jobs/{source}/followup"
    assert request(app, "POST", path, value)[:2] == (409, {"error": "FOLLOWUP_UNAVAILABLE"})
    app.tick()
    try:
        assert entered.wait(3)
        assert app.state()["jobs"][0]["status"] == "completed"
        assert source in app.running and not app.state()["jobs"][0]["can_followup"]
        assert request(app, "POST", path, value)[:2] == (409, {"error": "FOLLOWUP_UNAVAILABLE"})
    finally:
        release.set()
        app.jobs[source].thread.join(3)
    assert app.state()["jobs"][0]["can_followup"]
    assert request(app, "POST", "/api/jobs/" + "f" * 32 + "/followup", value)[:2] == (
        404, {"error": "NOT_FOUND"})
    app.close()
    assert not app.state()["jobs"][0]["can_followup"]
    assert request(app, "POST", path, value)[:2] == (409, {"error": "FOLLOWUP_UNAVAILABLE"})


@pytest.mark.parametrize("status", ["running", "waiting_human", "waiting_approval", "interrupted"])
def test_followup_rejects_nonterminal_or_interrupted_job(app, status):
    source = app.submit(spec())
    app.store.status(source, status)
    app.jobs[source] = web._Job()
    assert not app.state()["jobs"][0]["can_followup"]
    assert request(app, "POST", f"/api/jobs/{source}/followup",
                   {"text": "继续", "recipients": ["coder"]})[:2] == (
                       409, {"error": "FOLLOWUP_UNAVAILABLE"})


def test_followup_not_available_after_restart_or_memory_eviction(tmp_path):
    root = tmp_path / "web"
    app = WebApplication(root)
    try:
        source = app.submit(spec())
        app.tick()
        finished(app, source)
        app.jobs[source].thread.join(3)
        app.jobs.pop(source)
        assert not app.state()["jobs"][0]["can_followup"]
        with pytest.raises(QueueError, match="FOLLOWUP_UNAVAILABLE"):
            app.followup(source, {"text": "继续", "recipients": ["coder"]})
    finally:
        app.close()
    restarted = WebApplication(root)
    try:
        assert restarted.state()["jobs"][0]["status"] == "completed"
        assert not restarted.state()["jobs"][0]["can_followup"]
        assert request(restarted, "POST", f"/api/jobs/{source}/followup",
                       {"text": "继续", "recipients": ["coder"]})[:2] == (
                           409, {"error": "FOLLOWUP_UNAVAILABLE"})
    finally:
        restarted.close()


def test_followup_requires_new_approval(app, monkeypatch):
    approved = []

    class Publisher:
        def __init__(self, *, approve, **kwargs):
            self.approve = approve

        def __call__(self, root, paths, message):
            ok = self.approve({"remote": "configured-target", "branch": "test",
                "paths": paths, "hashes": {}, "message": message,
                "author_name": "test", "author_email": "test@example.test"})
            if ok:
                approved.append(root)
            return {"ok": ok, "code": "ok" if ok else "denied"}

    monkeypatch.setattr(web, "ApprovedGitPublisher", Publisher)
    app.git = {"export_root": app.root / "export"}
    app.llm_factory = lambda: FakeLLM([
        call("fs_write", path="result.md", content="候选"),
        call("git_publish", paths=["result.md"], message="提交"),
        call("finish", summary="候选", artifact="result.md")])
    source = app.submit(spec())
    app.tick()
    pending = wait_for(lambda: app.state()["jobs"][0]["pending"])[0]
    app.answer(source, {"id": pending["id"], "answer": "yes"})
    finished(app, source)
    app.jobs[source].thread.join(3)
    identity = app.followup(source, {"text": "继续", "recipients": ["coder"]})
    app.tick()
    new_pending = wait_for(lambda: app.state()["jobs"][1]["pending"])[0]
    assert new_pending["id"] != pending["id"] and len(approved) == 1
    with pytest.raises(QueueError, match="PENDING_EXPIRED"):
        app.answer(identity, {"id": pending["id"], "answer": "yes"})
    app.answer(identity, {"id": new_pending["id"], "answer": "no"})
    finished(app, identity)
    assert len(approved) == 1


def test_cli_offline_does_not_load_config_or_print_exception(tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError("敏感配置不能出现在输出")

    monkeypatch.setattr(web.Config, "from_env", forbidden)
    monkeypatch.setattr(web.LocalServer, "__init__", forbidden)
    assert web.main(["--root", str(tmp_path / "web")]) == 1
    output = capsys.readouterr().out
    assert "WEB_START_FAILED" in output and "敏感配置" not in output
    with pytest.raises(SystemExit):
        web.main(["--root", str(tmp_path / "other"), "--allow-live"])
