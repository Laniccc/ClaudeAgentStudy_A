"""Tool registry: MCP server assembly and allowed_tools manifest."""

from __future__ import annotations

from claude_agent_sdk import create_sdk_mcp_server

from asv_agent.tools.domain_tools import DOMAIN_TOOLS
from asv_agent.tools.ingest_tools import INGEST_TOOLS

MCP_SERVER_NAME = "asv_research"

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

SUBAGENT_TOOLS = ["Agent"]


def mcp_tool_name(short_name: str) -> str:
    return f"mcp__{MCP_SERVER_NAME}__{short_name}"


def mcp_allowed_tool_names() -> list[str]:
    tools = INGEST_TOOLS + DOMAIN_TOOLS
    return [mcp_tool_name(t.name) for t in tools]


def build_allowed_tools() -> list[str]:
    return BUILTIN_TOOLS + SUBAGENT_TOOLS + mcp_allowed_tool_names()


def create_mcp_server():
    return create_sdk_mcp_server(
        name=MCP_SERVER_NAME,
        version="1.0.0",
        tools=INGEST_TOOLS + DOMAIN_TOOLS,
    )
