"""Research agent application service (orchestrates SDK client + context)."""

from __future__ import annotations

import sys

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeSDKError,
    CLIConnectionError,
    ProcessError,
)

from asv_agent.context.input import PromptAssembler
from asv_agent.context.session import (
    format_sessions_table,
    list_claude_sessions,
    load_session_history,
)
from asv_agent.core.options import OptionsBuilder
from asv_agent.core.streaming import ResponseStreamer, RunOutcome
from asv_agent.core.types import SessionConfig, UserRequest
from asv_agent.core.workflow import ResearchWorkflow
from asv_agent.settings import AppSettings


class ResearchAgentService:
    """
    Application-layer facade aligned with Claude Agent SDK patterns:
    - OptionsBuilder → ClaudeAgentOptions
    - PromptAssembler → user message
    - ClaudeSDKClient → bidirectional agent loop
  - ResponseStreamer → outcomes + session persistence
    """

    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or AppSettings.from_env()
        self._options_builder = OptionsBuilder(self.settings)
        self._prompt_assembler = PromptAssembler(self.settings)
        self._streamer = ResponseStreamer(verbose=True)
        self._workflow = ResearchWorkflow()

    def ensure_credentials(self) -> None:
        if not self.settings.deepseek_api_key:
            raise RuntimeError(
                "未设置 DEEPSEEK_API_KEY。请复制 .env.example 为 .env 并填入密钥。"
            )

    def assemble_prompt(self, request: UserRequest) -> str:
        return self._prompt_assembler.assemble(request)

    def format_session_list(self) -> str:
        return format_sessions_table(
            load_session_history(),
            list_claude_sessions(limit=15),
        )

    async def run_turn(
        self,
        request: UserRequest,
        *,
        session: SessionConfig | None = None,
        max_turns: int | None = None,
    ) -> RunOutcome:
        """Single user turn; connection closes after one ResultMessage."""
        self.ensure_credentials()
        research_state = self._workflow.start(request)
        prompt = self.assemble_prompt(request)
        options = self._options_builder.build(session=session, max_turns=max_turns)
        try:
            async with ClaudeSDKClient(options=options) as client:
                await client.query(prompt)
                outcome = await self._streamer.consume(client, preview_for_save=prompt)
                self._workflow.finish(research_state, outcome)
                return outcome
        except (ClaudeSDKError, CLIConnectionError, ProcessError) as exc:
            self._workflow.fail(research_state, str(exc))
            raise RuntimeError(f"Agent 启动或连接失败: {exc}") from exc

    async def run_chat(
        self,
        initial_request: UserRequest | None,
        *,
        session: SessionConfig | None = None,
        max_turns: int | None = None,
    ) -> None:
        """Multi-turn REPL; one ClaudeSDKClient for the whole session."""
        self.ensure_credentials()
        session = session or SessionConfig()
        options = self._options_builder.build(session=session, max_turns=max_turns)

        print(
            "交互模式：输入问题后回车；/exit 退出；/usage 查看上下文占用。",
            flush=True,
        )
        if session.continue_conversation:
            print("（已加载本工作区最近一次 Claude 会话）", flush=True)
        elif session.resume:
            print(f"（恢复会话 {session.resume}）", flush=True)

        first_prompt: str | None = None
        if initial_request and (
            initial_request.query or initial_request.has_attachments
        ):
            first_prompt = self.assemble_prompt(initial_request)

        try:
            async with ClaudeSDKClient(options=options) as client:
                pending = first_prompt
                while True:
                    if pending:
                        user_text = pending
                        pending = None
                    else:
                        try:
                            user_text = input("\n你> ").strip()
                        except EOFError:
                            break
                        if not user_text:
                            continue
                        if user_text.lower() in {"/exit", "/quit", "exit", "quit"}:
                            break
                        if user_text.lower() == "/usage":
                            usage = await client.get_context_usage()
                            print(
                                f"上下文约 {usage.get('percentage', 0):.1f}%",
                                flush=True,
                            )
                            continue

                    await client.query(user_text)
                    outcome = await self._streamer.consume(
                        client, preview_for_save=user_text
                    )
                    if outcome.is_error:
                        print(
                            "本轮返回错误，可继续输入或 /exit 退出。",
                            file=sys.stderr,
                        )
        except (ClaudeSDKError, CLIConnectionError, ProcessError) as exc:
            raise RuntimeError(f"Agent 启动或连接失败: {exc}") from exc
