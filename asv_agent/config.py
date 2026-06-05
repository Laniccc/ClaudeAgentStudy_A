"""Agent configuration: DeepSeek via Anthropic-compatible API."""

from __future__ import annotations

import os
from claude_agent_sdk import ClaudeAgentOptions, create_sdk_mcp_server

from asv_agent.paths import WORKSPACE, ensure_workspace
from asv_agent.prompts import SYSTEM_PROMPT
from asv_agent.tools.domain_tools import DOMAIN_TOOLS
from asv_agent.tools.ingest_tools import INGEST_TOOLS

# Built-in Claude Code tools relevant to ASV research
BUILTIN_TOOLS = [
    "Read",
    "Write",
    "Edit",
    "Glob",
    "Grep",
    "WebSearch",
    "WebFetch",
    "Bash",
]

MCP_SERVER_NAME = "asv_research"


def get_deepseek_api_key() -> str | None:
    return os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")


def build_deepseek_env() -> dict[str, str]:
    api_key = get_deepseek_api_key() or ""
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
    base_url = os.environ.get(
        "ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"
    )
    return {
        "ANTHROPIC_BASE_URL": base_url,
        "ANTHROPIC_AUTH_TOKEN": api_key,
        "ANTHROPIC_API_KEY": api_key,
        "ANTHROPIC_MODEL": model,
        "ANTHROPIC_SMALL_FAST_MODEL": os.environ.get(
            "DEEPSEEK_FAST_MODEL", model
        ),
    }


def mcp_allowed_tool_names() -> list[str]:
    tools = INGEST_TOOLS + DOMAIN_TOOLS
    return [f"mcp__{MCP_SERVER_NAME}__{t.name}" for t in tools]


def build_agent_options(
    *,
    max_turns: int | None = None,
    permission_mode: str = "acceptEdits",
) -> ClaudeAgentOptions:
    ensure_workspace()
    mcp_server = create_sdk_mcp_server(
        name=MCP_SERVER_NAME,
        version="1.0.0",
        tools=INGEST_TOOLS + DOMAIN_TOOLS,
    )
    kwargs: dict = {
        "model": os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
        "env": build_deepseek_env(),
        "system_prompt": SYSTEM_PROMPT,
        "cwd": str(WORKSPACE),
        "mcp_servers": {MCP_SERVER_NAME: mcp_server},
        "allowed_tools": BUILTIN_TOOLS + mcp_allowed_tool_names(),
        "permission_mode": permission_mode,
        "max_turns": max_turns or int(os.environ.get("ASV_AGENT_MAX_TURNS", "30")),
    }
    return ClaudeAgentOptions(**kwargs)
