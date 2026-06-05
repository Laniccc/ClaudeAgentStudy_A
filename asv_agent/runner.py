"""Run the ASV research agent with streaming output."""

from __future__ import annotations

import sys

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
)

from asv_agent.config import build_agent_options, get_deepseek_api_key


async def run_research_agent(prompt: str, *, max_turns: int | None = None) -> str:
    if not get_deepseek_api_key():
        raise RuntimeError(
            "未设置 DEEPSEEK_API_KEY。请复制 .env.example 为 .env 并填入密钥。"
        )

    options = build_agent_options(max_turns=max_turns)
    final_text: list[str] = []

    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock) and block.text:
                        print(block.text, end="", flush=True)
                        final_text.append(block.text)
                    elif isinstance(block, ToolUseBlock):
                        print(f"\n[工具] {block.name}\n", flush=True)
            elif isinstance(message, ResultMessage):
                print(f"\n\n--- 完成: {message.subtype} ---", flush=True)
                if message.result and message.subtype == "success":
                    final_text.append(message.result)

    return "".join(final_text)
