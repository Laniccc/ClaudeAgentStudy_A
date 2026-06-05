"""Build ClaudeAgentOptions (official SDK configuration facade)."""

from __future__ import annotations

from claude_agent_sdk import ClaudeAgentOptions

from asv_agent.core.hooks import build_hooks
from asv_agent.core.types import SessionConfig
from asv_agent.domain.prompts import SYSTEM_PROMPT
from asv_agent.domain.subagents import build_subagents
from asv_agent.paths import WORKSPACE, ensure_workspace
from asv_agent.settings import AppSettings
from asv_agent.tools.registry import build_allowed_tools, create_mcp_server


class OptionsBuilder:
    """Construct ClaudeAgentOptions aligned with Claude Code defaults."""

    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or AppSettings.from_env()

    def build_system_prompt(self) -> dict | str:
        if self.settings.system_prompt_mode.lower() == "plain":
            return SYSTEM_PROMPT
        return {
            "type": "preset",
            "preset": "claude_code",
            "append": SYSTEM_PROMPT,
        }

    def build(
        self,
        *,
        session: SessionConfig | None = None,
        max_turns: int | None = None,
        permission_mode: str | None = None,
    ) -> ClaudeAgentOptions:
        ensure_workspace()
        session = session or SessionConfig()
        session.validate()

        from asv_agent.tools.registry import MCP_SERVER_NAME

        kwargs: dict = {
            "model": self.settings.model,
            "env": self.settings.build_llm_env(),
            "system_prompt": self.build_system_prompt(),
            "cwd": str(WORKSPACE),
            "mcp_servers": {MCP_SERVER_NAME: create_mcp_server()},
            "agents": build_subagents(),
            "allowed_tools": build_allowed_tools(),
            "permission_mode": permission_mode or self.settings.permission_mode,
            "max_turns": max_turns or self.settings.max_turns,
            "setting_sources": self.settings.setting_sources,
            "hooks": build_hooks(enabled=self.settings.bash_guard),
            "strict_mcp_config": self.settings.strict_mcp_config,
        }

        if self.settings.max_budget_usd is not None:
            kwargs["max_budget_usd"] = self.settings.max_budget_usd
        if session.resume:
            kwargs["resume"] = session.resume
        if session.continue_conversation:
            kwargs["continue_conversation"] = True
        if session.session_id:
            kwargs["session_id"] = session.session_id
        if session.fork_session:
            kwargs["fork_session"] = True
        return ClaudeAgentOptions(**kwargs)
