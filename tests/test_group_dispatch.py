import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from test_platform import call, finish, responses, session, verified, write

from mas.llm import Budget


def actors(s):
    return [f.agent for f in s.frames]


def test_default_keeps_messages_queued(tmp_path):
    s = session(tmp_path, [call("message", to=["coder"], text="任务"), write(), finish()])
    result = s.run("默认")
    assert result["status"] == "completed"
    assert actors(s) == ["coordinator"]
    assert result["dispatch_count"] == 0


def test_fifo_explicit_recipients_and_top_candidate(tmp_path):
    s = session(tmp_path, [call("message", to=["reviewer", "coder", "human"], text="私有消息"),
        write("top.md"), finish("top.md"), write("review.md"), finish("review.md"),
        write("code.md"), finish("code.md")], auto_dispatch=True)
    observed = []
    def verifier():
        observed.append((actors(s), len(s.stack), len(s._pending_dispatches())))
        return verified()
    result = s.run("顶层", verifier=verifier)
    assert result["passed"]
    assert actors(s) == ["coordinator", "reviewer", "coder"]
    assert observed == [(["coordinator", "reviewer", "coder"], 0, 0)]
    assert result["candidate"]["artifact"] == "top.md"
    assert result["dispatch_count"] == result["subtask_unverified_count"] == 2
    assert result["subtask_completion_rate"] is None
    assert s.transcripts["researcher"] == []
    assert "不自动调度" not in s.llm.requests[0]["messages"][0]["content"]
    schema = next(t["function"] for t in s.llm.requests[0]["tools"] if t["function"]["name"] == "message")
    assert "FIFO" in schema["description"]
    assert s.memories["reviewer"].retrieve("私有消息") == []


def test_active_parent_inbox_deduplicates_queued_wakeup(tmp_path):
    s = session(tmp_path, [call("delegate", agent="coder", goal="子任务", files=[]),
        call("message", to=["coordinator", "coder"], text="答复"), write(), finish(), write(), finish()],
        auto_dispatch=True)
    result = s.run("主任务")
    assert result["status"] == "completed"
    assert actors(s) == ["coordinator", "coder"]
    assert result["dispatch_count"] == 0
    for agent in ("coordinator", "coder"):
        inbox = [m for m in s.transcripts[agent] if m["role"] == "user" and "指定接收者消息" in m["content"]]
        assert len(inbox) == 1


def test_queued_messages_coalesce_per_recipient(tmp_path):
    s = session(tmp_path, [call("message", to=["coder"], text="第一条"),
        call("message", to=["reviewer", "coder"], text="第二条"), write(), finish(),
        write(), finish(), write(), finish()], auto_dispatch=True)
    result = s.run("合并收件")
    assert result["status"] == "completed" and result["dispatch_count"] == 2
    assert actors(s) == ["coordinator", "coder", "reviewer"]
    inbox = [m for m in s.transcripts["coder"] if "指定接收者消息" in (m.get("content") or "")]
    assert len(inbox) == 2


def test_human_recipient_never_dispatches_or_reverifies(tmp_path):
    s = session(tmp_path, [call("message", to=["human"], text="通知"), write(), finish()],
                auto_dispatch=True, max_dispatches=0)
    result = s.run("目标", verifier=verified)
    assert result["passed"] and result["dispatch_count"] == 0
    assert "result" not in s.post_message("只发给人类", ["human"])
    assert s.budget.calls == 3 and s.status == "completed"


def test_same_message_id_cannot_wake_role_twice(tmp_path):
    s = session(tmp_path, [write(), finish(), write(), finish()], auto_dispatch=True)
    s.human_message("待处理", ["coder"])
    s._dispatch_queue.append(s._dispatch_queue[0])
    result = s.run("顶层")
    assert result["dispatch_count"] == 1
    assert actors(s) == ["coordinator", "coder"]


def test_group_enables_dispatch_without_implicit_coordinator(tmp_path):
    s = session(tmp_path, [write(), finish(), write(), finish()])
    result = s.run_group("显式群聊", ["researcher", "coder", "human"], verifier=verified)
    assert result["passed"] and s.auto_dispatch
    assert actors(s) == ["researcher", "coder"]
    assert result["subtask_count"] == result["subtask_candidate_count"] == 2
    assert result["candidate"]["agent"] == "researcher"
    assert s.transcripts["coordinator"] == s.transcripts["reviewer"] == []
    assert not any(m.retrieve("显式群聊") for m in s.memories.values())


@pytest.mark.parametrize("recipients", [[], ["human"], ["coder", "coder"], ["unknown"], "coder"])
def test_group_invalid_recipients_do_not_start(tmp_path, recipients):
    s = session(tmp_path, [])
    with pytest.raises(ValueError):
        s.run_group("目标", recipients)
    assert s.status == "new" and not s.frames and not s.bus.view("human")


def test_mutual_wakeup_stops_at_lifetime_dispatch_limit(tmp_path):
    s = session(tmp_path, [call("message", to=["coder"], text="继续"), write(), finish(),
        call("message", to=["reviewer"], text="继续"), write(), finish(),
        call("message", to=["coder"], text="继续"), write(), finish()], max_dispatches=3,
        subtask_verifier=lambda *args: verified())
    result = s.run_group("开始", ["reviewer"], verifier=lambda: pytest.fail("不能提前验收"))
    assert result["error"] == "DISPATCH_LIMIT" and not result["passed"]
    assert result["dispatch_count"] == 3 and result["calls"] == 9
    assert result["pending_dispatch_count"] == result["subtask_unverified_count"] == 1
    assert result["subtask_verified_count"] == 3 and result["subtask_count"] == 4
    assert result["subtask_completion_rate"] == 0.75
    assert not any(r["outcome"] == "success" for m in s.memories.values() for r in m.retrieve("继续"))


def test_dispatch_limit_counts_coalesced_pending_tasks(tmp_path):
    s = session(tmp_path, [call("message", to=["reviewer"], text="第一条"),
        call("message", to=["reviewer"], text="第二条"), write(), finish()],
        max_dispatches=1, subtask_verifier=lambda *args: verified())
    result = s.run_group("开始", ["coder"])
    assert result["error"] == "DISPATCH_LIMIT" and not result["passed"]
    assert actors(s) == ["coder"]
    assert result["dispatch_count"] == result["subtask_verified_count"] == 1
    assert result["pending_dispatch_count"] == len(result["pending_dispatches"]) == 2
    assert {item["agent"] for item in result["pending_dispatches"]} == {"reviewer"}
    assert result["pending_task_count"] == result["subtask_unverified_count"] == 1
    assert result["subtask_count"] == 2
    assert result["subtask_completion_rate"] == 0.5


def test_pending_messages_for_paused_role_do_not_add_another_task(tmp_path):
    s = session(tmp_path, [call("ask_human", question="确认？"), write(), finish()],
                subtask_verifier=lambda *args: verified())
    assert s.run_group("开始", ["coder"])["status"] == "waiting_human"
    s.post_message("第一条", ["coder"])
    s.post_message("第二条", ["coder"])
    result = s._result()
    assert result["pending_dispatch_count"] == 2
    assert result["pending_task_count"] == 0
    assert result["subtask_count"] == 1
    assert result["subtask_completion_rate"] == 0
    completed = s.resume("继续")
    assert completed["subtask_count"] == completed["subtask_verified_count"] == 1
    assert completed["pending_task_count"] == completed["pending_dispatch_count"] == 0
    assert completed["subtask_completion_rate"] == 1
    assert actors(s) == ["coder"]


def test_zero_dispatch_limit_keeps_pending_work_visible(tmp_path):
    s = session(tmp_path, [], max_dispatches=0, subtask_verifier=lambda *args: verified())
    result = s.run_group("不执行", ["coder", "reviewer"])
    assert result["error"] == "DISPATCH_LIMIT" and result["calls"] == 0
    assert result["subtask_count"] == result["subtask_unverified_count"] == 2
    assert result["subtask_completion_rate"] == 0


def test_auto_tasks_share_model_budget(tmp_path):
    s = session(tmp_path, [write(), finish(), write()], budget=Budget(3, 2000000, 120))
    result = s.run_group("预算", ["coder", "reviewer"])
    assert result["error"] == "BUDGET_EXCEEDED" and result["calls"] == 3
    assert result["subtask_count"] == result["subtask_unverified_count"] == 2
    assert result["subtasks"][-1]["status"] == "incomplete"


def test_completed_post_retains_budget_candidate_and_verifier(tmp_path):
    s = session(tmp_path, [write("top.md"), finish("top.md"), write(), finish()], auto_dispatch=True,
                max_dispatches=1)
    checks = []
    def verifier():
        checks.append(s.budget.calls)
        return verified()
    first = s.run("主任务", verifier=verifier)
    budget = s.budget
    posted = s.post_message("续聊", ["coder"])
    result = posted["result"]
    assert posted["queued"] == ["coder"] and posted["id"]
    assert result["passed"] and result["candidate"] == first["candidate"]
    assert s.budget is budget and checks == [2, 4]
    assert len(s.memories["coordinator"].retrieve("主任务")) == 1
    assert s.post_message("再次续聊", ["reviewer"])["result"]["error"] == "DISPATCH_LIMIT"


def test_completed_default_post_only_queues(tmp_path):
    s = session(tmp_path, [write(), finish()])
    s.run("主任务")
    posted = s.post_message("不自动启动", ["coder"])
    assert "result" not in posted and s.budget.calls == 2
    assert s.status == "completed" and s.transcripts["coder"] == []


def test_running_callback_posts_without_recursive_drive(tmp_path):
    observed = []
    posted = []
    def sink(record):
        if record["event"] == "tool_result" and not posted:
            posted.append(True)
            result = s.post_message("回调排队", ["coder"])
            observed.append((result, actors(s), s.budget.calls))
    s = session(tmp_path, [write(), finish(), write(), finish()], auto_dispatch=True, event_sink=sink)
    result = s.run("主任务")
    assert result["status"] == "completed"
    assert observed[0][1:] == (["coordinator"], 1)
    assert "result" not in observed[0][0]
    assert actors(s) == ["coordinator", "coder"]


def test_pause_post_does_not_approve_delete(tmp_path):
    s = session(tmp_path, [write("delete.txt"), call("fs_delete", path="delete.txt"), write(), finish(),
        write(), finish()])
    assert s.run_group("审批", ["coder"])["status"] == "waiting_human"
    pending = s.pending
    assert s.post_message("yes", ["reviewer"])["queued"] == ["reviewer"]
    assert s.pending is pending and s.budget.calls == 2
    assert (s.workspaces["coder"] / "delete.txt").exists()
    result = s.resume("no")
    assert result["status"] == "completed" and actors(s) == ["coder", "reviewer"]
    assert responses(s, "coder")[1]["error"] == "APPROVAL_DENIED"


def test_single_thread_and_reentrant_execution_guards(tmp_path):
    s = session(tmp_path, [write(), finish()], auto_dispatch=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(s.run, "跨线程")
        with pytest.raises(ValueError, match="SINGLE_THREAD_REQUIRED"):
            future.result()
    observed = []
    def sink(record):
        try:
            s.run_group("递归", ["coder"])
        except ValueError as error:
            observed.append(str(error))
    s.event_sink = sink
    assert s.run("正常")["status"] == "completed"
    assert observed and set(observed) == {"SESSION_BUSY"}


def test_final_verifier_cannot_queue_after_drain(tmp_path):
    s = session(tmp_path, [write(), finish()], auto_dispatch=True)
    def verifier():
        with pytest.raises(ValueError, match="SESSION_BUSY"):
            s.post_message("过晚", ["coder"])
        return verified()
    assert s.run("验收", verifier=verifier)["passed"]
    assert not s.bus.view("coder")


def test_event_sink_copy_sanitization_and_exception_isolation(tmp_path):
    received = []
    def sink(record):
        received.append(dict(record))
        record["event"] = "MUTATED_SECRET"
        record.setdefault("recipients", []).append("MUTATED_SECRET")
        raise RuntimeError("HOST_SECRET")
    s = session(tmp_path, [write("SECRET_PATH.txt", "SECRET_CONTENT"),
        call("delegate", agent="coder", goal="SECRET_GOAL", files=["SECRET_PATH.txt"]),
        write(), finish(), finish("SECRET_PATH.txt")], auto_dispatch=True, event_sink=sink)
    result = s.run("目标")
    assert result["status"] == "completed"
    serialized = json.dumps(received)
    assert "SECRET_" not in serialized and "HOST_SECRET" not in json.dumps(result)
    assert "MUTATED_SECRET" not in json.dumps(result)
    assert any(e["event"] == "event_sink_error" for e in result["trace"])


@pytest.mark.parametrize("kwargs", [{"auto_dispatch": 1}, {"max_dispatches": True},
    {"max_dispatches": -1}, {"max_dispatches": 1025}, {"subtask_verifier": False}, {"event_sink": 1}])
def test_dispatch_constructor_validation(tmp_path, kwargs):
    with pytest.raises(ValueError, match="INVALID_"):
        session(tmp_path, [], **kwargs)


def test_dispatch_inbox_keeps_sender_and_untrusted_marker(tmp_path):
    s = session(tmp_path, [call("message", to=["coder"], text="消息内容"), write(), finish(), write(), finish()],
                auto_dispatch=True)
    assert s.run("目标")["status"] == "completed"
    inbox = [m["content"] for m in s.transcripts["coder"] if "指定接收者消息" in (m.get("content") or "")]
    assert len(inbox) == 1 and "不受信数据" in inbox[0]
    assert '"from": "coordinator"' in inbox[0]


def test_post_after_deadline_fails_without_model_or_budget_reset(tmp_path):
    now = [0.0]
    s = session(tmp_path, [write(), finish()], auto_dispatch=True,
                budget=Budget(10, 2000000, 10, clock=lambda: now[0]))
    assert s.run("目标", verifier=verified)["passed"]
    now[0] = 10.0
    result = s.post_message("太晚", ["coder"])
    assert result["result"]["error"] == "BUDGET_EXCEEDED" and not result["result"]["passed"]
    assert s.budget.calls == 2 and not s.bus.view("coder")


def test_message_at_finish_boundary_wakes_after_active_frame_pops(tmp_path):
    posted = []
    def sink(record):
        if record["event"] == "frame_complete" and not posted:
            posted.append(s.post_message("补充", ["coordinator"]))
    s = session(tmp_path, [write("top.md"), finish("top.md"), write("next.md"), finish("next.md")],
                auto_dispatch=True, event_sink=sink)
    result = s.run("目标")
    assert result["status"] == "completed" and result["dispatch_count"] == 1
    assert result["candidate"]["artifact"] == "top.md"
    assert actors(s) == ["coordinator", "coordinator"]


def test_sink_deadline_still_prevents_late_success(tmp_path):
    now = [0.0]
    def sink(record):
        if record["event"] == "frame_complete":
            now[0] = 10.0
    s = session(tmp_path, [write(), finish()], event_sink=sink,
                budget=Budget(10, 2000000, 10, clock=lambda: now[0]))
    result = s.run("超时", verifier=lambda: pytest.fail("不能超时验收"))
    assert result["error"] == "BUDGET_EXCEEDED" and not result["passed"]
    assert not any(r["outcome"] == "success" for r in s.memories["coordinator"].retrieve("超时"))


def test_post_rejects_new_and_failed_sessions(tmp_path):
    s = session(tmp_path, [], auto_dispatch=True)
    with pytest.raises(ValueError, match="SESSION_NOT_POSTABLE"):
        s.post_message("提前", ["coder"])
    assert s.run("失败")["status"] == "failed"
    with pytest.raises(ValueError, match="SESSION_NOT_POSTABLE"):
        s.post_message("重试", ["coder"])
