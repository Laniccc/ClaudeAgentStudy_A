#!/usr/bin/env python3
"""CLI for the voice anti-spoofing research agent."""

from __future__ import annotations

import argparse
import asyncio
import sys

from dotenv import load_dotenv

from asv_agent.input_handler import build_user_prompt
from asv_agent.runner import run_research_agent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="语音鉴伪研究 Agent（claude-agent-sdk + DeepSeek）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run_asv_agent.py "综述 ASVspoof 2021 LA 的主流方法"
  python run_asv_agent.py "分析这篇论文" --pdf paper.pdf
  python run_asv_agent.py "解读谱图异常" --image spec.png
  python run_asv_agent.py "总结该页面" --url https://www.asvspoof.org/
  python run_asv_agent.py -i   # 从 stdin 读取任务描述
        """,
    )
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="研究任务描述（中文或英文）",
    )
    parser.add_argument(
        "-i",
        "--stdin",
        action="store_true",
        help="从标准输入读取任务描述（可与 positional query 拼接）",
    )
    parser.add_argument(
        "--pdf",
        action="append",
        default=[],
        metavar="PATH",
        help="附加 PDF（可多次指定）",
    )
    parser.add_argument(
        "--image",
        action="append",
        default=[],
        metavar="PATH",
        help="附加图片：谱图、ROC、架构图等（可多次指定）",
    )
    parser.add_argument(
        "--url",
        action="append",
        default=[],
        metavar="URL",
        help="附加网页/论文链接（可多次指定）",
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=None,
        help="最大 agent 轮次（默认 30，或环境变量 ASV_AGENT_MAX_TURNS）",
    )
    return parser.parse_args()


def read_query(args: argparse.Namespace) -> str:
    parts: list[str] = []
    if args.query:
        parts.append(args.query)
    if args.stdin:
        if sys.stdin.isatty():
            print("请输入任务描述（Ctrl+Z 回车结束 Windows / Ctrl+D Unix）:")
        parts.append(sys.stdin.read())
    text = "\n".join(p.strip() for p in parts if p.strip())
    if not text:
        print("错误: 请提供任务描述，或使用 -i 从 stdin 输入。", file=sys.stderr)
        sys.exit(1)
    return text


async def main() -> None:
    load_dotenv()
    args = parse_args()
    query = read_query(args)
    prompt = build_user_prompt(
        query,
        pdf_paths=args.pdf,
        image_paths=args.image,
        urls=args.url,
    )
    try:
        await run_research_agent(prompt, max_turns=args.max_turns)
    except KeyboardInterrupt:
        print("\n已中断。", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print(f"错误: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
