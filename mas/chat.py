"""Explicitly opt-in collaboration CLI; defaults to a single-role entry-point test and does not automatically read .env."""
from __future__ import annotations

import argparse
import json
import os
from contextlib import ExitStack
from pathlib import Path

from mas.approval import HostApprovals
from mas.execution import DockerExecutor
from mas.git_publish import ApprovedGitPublisher
from mas.llm import Budget, Config, FakeLLM, LiveLLM, Reply, ToolCall
from mas.platform import CollaborationSession
from mas.platform_tools import ApprovedPythonRunner, PublicWebSearch, WorkspaceTools
from mas.roles import default_profiles


def _human(question):
    try:
        # JSON-escape model-provided terminal control characters; input always comes from a human, never from model approval.
        return input(json.dumps(question, ensure_ascii=True) + " ")
    except EOFError:
        return None


def _demo():
    return FakeLLM([
        Reply(None, (ToolCall("demo-write", "fs_write", json.dumps({
            "path": "result.md", "content": "离线单角色入口 smoke demo，仅用于开发检查。\n"})),)),
        Reply(None, (ToolCall("demo-finish", "finish", json.dumps({
            "summary": "离线候选产物已生成", "artifact": "result.md"})),)),
    ])


def _summary_file(path, protected_roots):
    """Accept only host paths and create exclusively; reject symlink ancestors and model-writable trees."""
    path = path.absolute()
    if ".." in path.parts or any(root == path or root in path.parents
                                for root in protected_roots):
        raise ValueError("INVALID_SUMMARY_PATH")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
    finally:
        os.close(directory)
    return os.fdopen(fd, "w", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="多角色协作；默认单角色离线入口测试，候选产物不等于验证通过。")
    parser.add_argument("--env-file", type=Path, help="显式凭据文件；不会打印或自动发现 .env")
    parser.add_argument("--root", type=Path, required=True, help="必须不存在且无 symlink 祖先的会话目录")
    parser.add_argument("--goal", required=True)
    parser.add_argument("--agent", choices=tuple(default_profiles()), default="coordinator")
    parser.add_argument("--group-message", action="append", default=[], help="向四角色入队人类消息；不自动调度，可重复")
    parser.add_argument("--max-calls", type=int, default=24)
    parser.add_argument("--max-turns", type=int, default=12, help="每个任务 frame 的轮数上限（1–128）")
    parser.add_argument("--max-tokens", type=int, default=200000)
    parser.add_argument("--seconds", type=float, default=300)
    parser.add_argument("--allow-live", action="store_true", help="显式启用真实模型与凭据")
    parser.add_argument("--memory-root", type=Path, help="显式跨会话记忆；默认仅本会话")
    parser.add_argument("--no-memory", action="store_true", help="禁用记忆读取与写入")
    parser.add_argument("--result-summary", type=Path, help="宿主指定的新 JSON 文件，父目录须存在；不得位于会话、记忆或导出树内")
    parser.add_argument("--docker-binary")
    parser.add_argument("--docker-endpoint")
    parser.add_argument("--python-image")
    parser.add_argument("--git-remote")
    parser.add_argument("--git-branch")
    parser.add_argument("--git-export-root", type=Path)
    parser.add_argument("--git-author-name")
    parser.add_argument("--git-author-email")
    parser.add_argument("--gh-binary")
    parser.add_argument("--gh-config-dir", type=Path)
    parser.add_argument("--expect-text", help="仅开发 smoke：独立检查 coordinator 最终产物包含文本，不是泛化验收")
    args = parser.parse_args(argv)
    if args.expect_text is not None and (not args.expect_text or args.agent != "coordinator"):
        parser.error("--expect-text 仅接受非空文本且要求 --agent coordinator")
    if not 1 <= args.max_turns <= 128:
        parser.error("--max-turns 必须在 1–128 之间")
    docker_config = (args.docker_binary, args.docker_endpoint, args.python_image)
    if any(value is not None for value in docker_config) and not all(docker_config):
        parser.error("启用 Python 必须同时提供三个 Docker 配置参数")
    git_config = (args.git_remote, args.git_branch, args.git_export_root,
                  args.git_author_name, args.git_author_email)
    if any(value is not None for value in (*git_config, args.gh_binary, args.gh_config_dir)):
        if not all(git_config):
            parser.error("启用 Git 必须同时提供 remote、branch、export-root、author-name、author-email")
        if args.gh_config_dir is not None and not args.gh_binary:
            parser.error("--gh-config-dir 需要 --gh-binary")
    try:
        with ExitStack() as stack:
            output = None
            if args.result_summary is not None:
                protected = [p.absolute() for p in (args.root, args.memory_root, args.git_export_root)
                             if p is not None]
                output = stack.enter_context(_summary_file(args.result_summary, protected))
            runner = publisher = None
            if all(docker_config):
                approvals = HostApprovals()
                executor = DockerExecutor(approvals, docker_binary=args.docker_binary,
                                          endpoint=args.docker_endpoint)
                runner = ApprovedPythonRunner(approvals, executor, args.python_image,
                    lambda request: (_human("按上方 argv、image 和输入 hash 批准执行？输入 yes：") or "")
                    .strip().lower() == "yes")
            if all(git_config):
                git = ApprovedGitPublisher(args.git_export_root,
                    remote=args.git_remote, branch=args.git_branch,
                    author_name=args.git_author_name, author_email=args.git_author_email,
                    credential_helper=args.gh_binary, gh_config_dir=args.gh_config_dir,
                    approve=lambda request: (_human(json.dumps(request, ensure_ascii=True)
                        + "\n确认上述目标、文件 hash 和提交信息，批准发布？输入 yes：") or "")
                    .strip().lower() == "yes")

                def publisher(root, paths, message):
                    # The publisher returns ok/code, while the workspace backend needs ok/stdout/stderr; do not forward arbitrary text.
                    result = git(root, paths, message)
                    ok = result.get("ok") is True
                    return {"ok": ok, "stdout": "", "stderr": "" if ok else (
                        "APPROVAL_DENIED" if result.get("code") == "denied" else "BACKEND_FAILED")}

            llm = LiveLLM(Config.from_env(env_file=args.env_file)) if args.allow_live else _demo()
            session = CollaborationSession(args.root, llm,
                Budget(args.max_calls, args.max_tokens, args.seconds), human=_human,
                max_turns=args.max_turns, memory_enabled=not args.no_memory,
                memory_root=args.memory_root,
                verification_scope="smoke" if args.expect_text is not None else "task",
                tool_factory=lambda agent, workspace: WorkspaceTools(
                    workspace, python_executor=runner, search=PublicWebSearch(), publisher=publisher))
            for text in args.group_message:
                session.human_message(text, list(default_profiles()))

            def smoke_verifier():
                final = session._final
                result = session.files["coordinator"].dispatch("fs_read", {"path": final["artifact"]})
                return [{"passed": result["ok"] is True and args.expect_text in result["stdout"]}]

            result = session.run(args.goal, args.agent,
                                 verifier=smoke_verifier if args.expect_text is not None else None)
            # Do not print model summaries, messages, transcripts, file contents, or raw logs.
            summary = {key: result[key] for key in (
                "status", "passed", "verification", "verification_scope", "calls", "tokens",
                "elapsed_s", "error", "subtask_candidate_count")}
            summary.update({"mode": "live" if args.allow_live else "offline_demo",
                            "acceptance": "开发 smoke，非泛化验收" if args.expect_text is not None
                                          else "candidate 未验证",
                            "python": "approval_required" if runner else "unavailable",
                            "git": "approval_required" if publisher else "unavailable",
                            "restart_resume": False,
                            "group_message": {"status": "queued" if args.group_message else "not_requested",
                                              "count": len(args.group_message), "auto_schedule": False},
                            "trace": [{key: event[key] for key in (
                                "actor", "event", "tool", "recipient", "ok", "error") if key in event}
                                for event in result["trace"]],
                            "pending": ({key: result["pending"][key] for key in ("agent", "question")}
                                        if result["pending"] else None)})
            encoded = json.dumps(summary, ensure_ascii=True, allow_nan=False)
            if output is not None:
                output.write(encoded + "\n")
                output.flush()
            print(encoded)
            return 1 if result["status"] == "failed" else 0
    except Exception:  # noqa: BLE001 — Never print credentials or raw backend exceptions at the CLI boundary.
        print(json.dumps({"status": "failed", "passed": False, "error": "CLI_ERROR"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
