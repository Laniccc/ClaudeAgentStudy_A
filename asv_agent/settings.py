"""Application settings loaded from environment (configuration layer)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AppSettings:
    deepseek_api_key: str | None
    model: str
    fast_model: str
    anthropic_base_url: str
    max_turns: int
    permission_mode: str
    system_prompt_mode: str
    setting_sources: list[str]
    max_budget_usd: float | None
    strict_mcp_config: bool
    prefetch_attachments: bool
    bash_guard: bool

    @classmethod
    def from_env(cls) -> AppSettings:
        model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
        budget_raw = os.environ.get("ASV_MAX_BUDGET_USD", "").strip()
        budget = float(budget_raw) if budget_raw else None
        # Default "project" only: load workspace/CLAUDE.md + workspace/.claude/*,
        # isolated from user-global ~/.claude settings.
        sources_raw = os.environ.get("ASV_SETTING_SOURCES", "project")
        if sources_raw.strip().lower() in ("", "none", "off"):
            sources: list[str] = []
        else:
            sources = [s.strip() for s in sources_raw.split(",") if s.strip()]

        return cls(
            deepseek_api_key=os.environ.get("DEEPSEEK_API_KEY")
            or os.environ.get("ANTHROPIC_API_KEY"),
            model=model,
            fast_model=os.environ.get("DEEPSEEK_FAST_MODEL", model),
            anthropic_base_url=os.environ.get(
                "ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"
            ),
            max_turns=int(os.environ.get("ASV_AGENT_MAX_TURNS", "30")),
            permission_mode=os.environ.get("ASV_PERMISSION_MODE", "acceptEdits"),
            system_prompt_mode=os.environ.get("ASV_SYSTEM_PROMPT_MODE", "preset"),
            setting_sources=sources,
            max_budget_usd=budget,
            strict_mcp_config=os.environ.get("ASV_STRICT_MCP", "").lower()
            in ("1", "true", "yes"),
            prefetch_attachments=os.environ.get("ASV_PREFETCH_ATTACHMENTS", "1").lower()
            not in ("0", "false", "no"),
            bash_guard=os.environ.get("ASV_BASH_GUARD", "1").lower()
            not in ("0", "false", "no"),
        )

    def build_llm_env(self) -> dict[str, str]:
        key = self.deepseek_api_key or ""
        return {
            "ANTHROPIC_BASE_URL": self.anthropic_base_url,
            "ANTHROPIC_AUTH_TOKEN": key,
            "ANTHROPIC_API_KEY": key,
            "ANTHROPIC_MODEL": self.model,
            "ANTHROPIC_SMALL_FAST_MODEL": self.fast_model,
        }
