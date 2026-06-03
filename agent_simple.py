"""Minimal one-shot agent (no file edits)."""

import asyncio
import os
import sys

from dotenv import load_dotenv
from claude_agent_sdk import query

load_dotenv()


async def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Set ANTHROPIC_API_KEY in .env", file=sys.stderr)
        sys.exit(1)

    async for message in query(prompt="What is 2 + 2? Briefly explain."):
        print(message)


if __name__ == "__main__":
    asyncio.run(main())
