"""Stream and normalize SDK messages (transport / presentation layer)."""

from __future__ import annotations

import sys
from dataclasses import dataclass

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
)

from asv_agent.context.session import save_session


@dataclass
class RunOutcome:
    text: str
    session_id: str | None = None
    subtype: str | None = None
    is_error: bool = False
    total_cost_usd: float | None = None
    num_turns: int | None = None


class ResponseStreamer:
    """Print and collect one agent turn ending at ResultMessage."""

    def __init__(self, *, verbose: bool = True) -> None:
        self.verbose = verbose

    async def consume(
        self,
        client: ClaudeSDKClient,
        *,
        preview_for_save: str = "",
    ) -> RunOutcome:
        final_text: list[str] = []
        session_id: str | None = None
        subtype: str | None = None
        is_error = False
        total_cost: float | None = None
        num_turns: int | None = None

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock) and block.text:
                        if self.verbose:
                            print(block.text, end="", flush=True)
                        final_text.append(block.text)
                    elif isinstance(block, ToolUseBlock) and self.verbose:
                        print(f"\n[工具] {block.name}\n", flush=True)
                if message.session_id:
                    session_id = message.session_id
            elif isinstance(message, ResultMessage):
                session_id = message.session_id or session_id
                subtype = message.subtype
                is_error = message.is_error
                total_cost = message.total_cost_usd
                num_turns = message.num_turns
                if self.verbose:
                    cost = f" | ${total_cost:.4f}" if total_cost is not None else ""
                    print(
                        f"\n\n--- 完成: {subtype} | session: {session_id}{cost} ---",
                        flush=True,
                    )
                if message.result and message.subtype == "success":
                    final_text.append(message.result)
                if message.is_error and message.errors:
                    for err in message.errors:
                        print(f"[错误] {err}", file=sys.stderr)

        if session_id:
            save_session(session_id, preview=preview_for_save or "".join(final_text))

        return RunOutcome(
            text="".join(final_text),
            session_id=session_id,
            subtype=subtype,
            is_error=is_error,
            total_cost_usd=total_cost,
            num_turns=num_turns,
        )
