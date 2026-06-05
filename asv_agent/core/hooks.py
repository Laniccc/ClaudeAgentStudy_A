"""Claude Agent SDK hooks (permission / safety layer)."""

from __future__ import annotations

from asv_agent.paths import WORKSPACE


def _workspace_posix() -> str:
    return WORKSPACE.resolve().as_posix().lower()


async def guard_bash_workspace(
    input_data: dict,
    tool_use_id: str | None,
    context: object,
) -> dict:
    """Deny Bash commands that clearly target paths outside workspace."""
    if input_data.get("tool_name") != "Bash":
        return {}
    command = (input_data.get("tool_input") or {}).get("command", "")
    if not command:
        return {}

    ws = _workspace_posix()
    lowered = command.lower()
    risky_prefixes = (
        "cd /",
        "cd \\",
        "rm -rf /",
        "rm -rf \\",
        "format ",
        "diskpart",
    )
    for prefix in risky_prefixes:
        if prefix in lowered:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        f"Bash 命令被策略拒绝：仅允许在 workspace ({ws}) 内操作。"
                    ),
                }
            }
    return {}


def build_hooks(*, enabled: bool = True) -> dict | None:
    if not enabled:
        return None
    from claude_agent_sdk import HookMatcher

    return {
        "PreToolUse": [
            HookMatcher(matcher="Bash", hooks=[guard_bash_workspace]),
        ],
    }
