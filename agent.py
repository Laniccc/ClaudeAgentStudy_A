"""Claude Agent SDK demo: review and fix bugs in utils.py."""

import asyncio
import os
import sys

from dotenv import load_dotenv

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    query,
)

load_dotenv()

DEFAULT_PROMPT = (
    "Review utils.py for bugs that would cause crashes. Fix any issues you find."
)


async def run_agent(prompt: str = DEFAULT_PROMPT) -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(
            "Error: ANTHROPIC_API_KEY is not set. "
            "Copy .env.example to .env and add your API key.",
            file=sys.stderr,
        )
        sys.exit(1)

    options = ClaudeAgentOptions(
        allowed_tools=["Read", "Edit", "Glob"],
        permission_mode="acceptEdits",
        system_prompt=(
            "You are a senior Python developer. "
            "Follow PEP 8 and add defensive checks for edge cases."
        ),
    )

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    print(block.text)
                elif hasattr(block, "name"):
                    print(f"Tool: {block.name}")
        elif isinstance(message, ResultMessage):
            print(f"Done: {message.subtype}")


def main() -> None:
    prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else DEFAULT_PROMPT
    asyncio.run(run_agent(prompt))


if __name__ == "__main__":
    main()
