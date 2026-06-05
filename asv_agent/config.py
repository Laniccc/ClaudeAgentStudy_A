"""Backward-compatible configuration exports."""

from asv_agent.core.options import OptionsBuilder
from asv_agent.core.types import SessionConfig
from asv_agent.settings import AppSettings
from asv_agent.tools.registry import (
    BUILTIN_TOOLS,
    MCP_SERVER_NAME,
    SUBAGENT_TOOLS,
    build_allowed_tools,
    mcp_allowed_tool_names,
)

__all__ = [
    "AppSettings",
    "SessionConfig",
    "OptionsBuilder",
    "BUILTIN_TOOLS",
    "SUBAGENT_TOOLS",
    "MCP_SERVER_NAME",
    "build_allowed_tools",
    "mcp_allowed_tool_names",
    "build_agent_options",
    "build_deepseek_env",
    "get_deepseek_api_key",
]


def get_deepseek_api_key() -> str | None:
    return AppSettings.from_env().deepseek_api_key


def build_deepseek_env() -> dict[str, str]:
    return AppSettings.from_env().build_llm_env()


def build_agent_options(
    *,
    max_turns: int | None = None,
    permission_mode: str = "acceptEdits",
    session: SessionConfig | None = None,
):
    return OptionsBuilder().build(
        session=session,
        max_turns=max_turns,
        permission_mode=permission_mode,
    )
