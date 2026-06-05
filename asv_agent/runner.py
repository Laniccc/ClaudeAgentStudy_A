"""Backward-compatible runner exports."""

from asv_agent.application.service import ResearchAgentService
from asv_agent.core.streaming import RunOutcome
from asv_agent.core.types import SessionConfig

_service = ResearchAgentService()


async def run_research_agent(
    prompt: str,
    *,
    max_turns: int | None = None,
    session: SessionConfig | None = None,
) -> RunOutcome:
    from asv_agent.core.types import UserRequest

    return await _service.run_turn(
        UserRequest(query=prompt),
        session=session,
        max_turns=max_turns,
    )


async def run_interactive_chat(
    initial_prompt: str | None,
    *,
    max_turns: int | None = None,
    session: SessionConfig | None = None,
) -> None:
    from asv_agent.core.types import UserRequest

    req = UserRequest(query=initial_prompt or "") if initial_prompt else None
    await _service.run_chat(req, session=session, max_turns=max_turns)


def print_session_list() -> None:
    print(_service.format_session_list())


__all__ = [
    "RunOutcome",
    "SessionConfig",
    "run_research_agent",
    "run_interactive_chat",
    "print_session_list",
]
