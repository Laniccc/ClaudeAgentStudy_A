"""CLI entry (presentation layer)."""

from __future__ import annotations

import argparse
import asyncio
import sys

from dotenv import load_dotenv

from asv_agent.application.service import ResearchAgentService
from asv_agent.context.session import load_last_session_id
from asv_agent.core.types import SessionConfig, UserRequest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="语音鉴伪研究 Agent（claude-agent-sdk + DeepSeek）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run_asv_agent.py "综述 ASVspoof 2021 LA 的主流方法"
  python run_asv_agent.py --continue "在上次讨论基础上补充"
  python run_asv_agent.py --chat --continue
  python run_asv_agent.py --sessions
  python run_asv_agent.py "分析论文" --pdf paper.pdf --no-prefetch
        """,
    )
    parser.add_argument("query", nargs="?", default="", help="研究任务描述")
    parser.add_argument("-i", "--stdin", action="store_true", help="从 stdin 读取任务")
    parser.add_argument("--pdf", action="append", default=[], metavar="PATH")
    parser.add_argument("--image", action="append", default=[], metavar="PATH")
    parser.add_argument("--url", action="append", default=[], metavar="URL")
    parser.add_argument("--repo", action="append", default=[], metavar="URL")
    parser.add_argument("--local-dir", action="append", default=[], metavar="PATH")
    parser.add_argument("--max-turns", type=int, default=None)
    parser.add_argument(
        "--no-prefetch",
        action="store_true",
        help="禁用 PDF/URL 预摄取（仅保留附件路径提示）",
    )

    sess = parser.add_argument_group("会话 / 上下文")
    sess.add_argument("--chat", action="store_true", help="交互多轮")
    sess.add_argument(
        "--continue",
        dest="continue_conversation",
        action="store_true",
        help="恢复 workspace 最近 Claude 会话",
    )
    sess.add_argument("--resume", metavar="SESSION_ID", default=None)
    sess.add_argument("--resume-last", action="store_true")
    sess.add_argument("--new", action="store_true", help="强制新会话")
    sess.add_argument("--fork", action="store_true", help="恢复时分叉新 session")
    sess.add_argument("--sessions", action="store_true", help="列出会话后退出")
    return parser


def read_query(args: argparse.Namespace, *, required: bool = True) -> str:
    parts: list[str] = []
    if args.query:
        parts.append(args.query)
    if args.stdin:
        if sys.stdin.isatty():
            print("请输入任务描述（Ctrl+Z+回车 / Ctrl+D 结束）:")
        parts.append(sys.stdin.read())
    text = "\n".join(p.strip() for p in parts if p.strip())
    if required and not text:
        print("错误: 请提供任务描述。", file=sys.stderr)
        sys.exit(1)
    return text


def build_session_config(args: argparse.Namespace) -> SessionConfig:
    if args.new:
        return SessionConfig()
    resume_id = args.resume
    if args.resume_last and not resume_id:
        resume_id = load_last_session_id()
        if not resume_id:
            print("警告: 无 last.json，将开启新会话。", file=sys.stderr)
    return SessionConfig(
        resume=resume_id,
        continue_conversation=bool(args.continue_conversation and not resume_id),
        fork_session=bool(args.fork),
    )


async def run_cli(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = parse_args().parse_args(argv)
    service = ResearchAgentService()
    if args.no_prefetch:
        from dataclasses import replace

        service = ResearchAgentService(
            replace(service.settings, prefetch_attachments=False)
        )

    if args.sessions:
        print(service.format_session_list())
        return 0

    session = build_session_config(args)
    need_query = not args.chat or bool(
        args.query
        or args.stdin
        or args.pdf
        or args.image
        or args.url
        or args.repo
        or args.local_dir
    )
    query = read_query(args, required=need_query and not args.chat)

    if not query and (session.resume or session.continue_conversation):
        query = "请在上次会话基础上继续；如有新附件请一并分析。"

    request = UserRequest(
        query=query or "",
        pdf_paths=list(args.pdf),
        image_paths=list(args.image),
        urls=list(args.url),
        github_repos=list(args.repo),
        local_dirs=list(args.local_dir),
    )

    try:
        if args.chat:
            await service.run_chat(
                request if (request.query or request.has_attachments) else None,
                session=session,
                max_turns=args.max_turns,
            )
        else:
            if not request.query and not request.has_attachments:
                print("错误: 非 --chat 模式需要提供任务或附件。", file=sys.stderr)
                return 1
            await service.run_turn(request, session=session, max_turns=args.max_turns)
        return 0
    except KeyboardInterrupt:
        print("\n已中断。", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1


def main() -> None:
    raise SystemExit(asyncio.run(run_cli()))
