"""Minimal research workflow orchestration.

This is the first persistence layer around the existing agent loop. It records
sources and run outcomes without changing how ClaudeSDKClient is invoked.
"""

from __future__ import annotations

from asv_agent.context.evidence_store import EvidenceStore
from asv_agent.context.source_registry import SourceRegistry
from asv_agent.core.state import (
    ResearchState,
    ResearchStatus,
    VerificationReport,
    utc_now,
)
from asv_agent.core.streaming import RunOutcome
from asv_agent.core.types import UserRequest


class ResearchWorkflow:
    def __init__(
        self,
        *,
        source_registry: SourceRegistry | None = None,
        evidence_store: EvidenceStore | None = None,
    ) -> None:
        self.source_registry = source_registry or SourceRegistry()
        self.evidence_store = evidence_store or EvidenceStore()

    def start(self, request: UserRequest) -> ResearchState:
        state = ResearchState.create(request=request.query or "")
        self.evidence_store.save_state(state)

        state.transition(ResearchStatus.INGESTING)
        state.sources = self.source_registry.register_request_sources(request)

        if state.sources:
            state.transition(ResearchStatus.TRIAGING)
            state.plan = [
                "Review registered sources and user request.",
                "Use the agent loop to acquire detailed evidence as needed.",
                "Draft the requested research answer or artifact.",
                "Run lightweight verification before persisting final output.",
            ]
        else:
            state.transition(ResearchStatus.PLANNING)
            state.plan = [
                "Clarify the research intent from the user request.",
                "Use available tools to gather evidence if needed.",
                "Draft and verify the answer.",
            ]
        self.evidence_store.save_state(state)
        return state

    def fail(self, state: ResearchState, reason: str) -> ResearchState:
        state.transition(ResearchStatus.BLOCKED)
        state.verification_report = VerificationReport(
            status="blocked",
            issues=[reason],
            checked_at=utc_now(),
        )
        self.evidence_store.save_state(state)
        return state

    def finish(self, state: ResearchState, outcome: RunOutcome) -> ResearchState:
        state.session_id = outcome.session_id
        state.transition(ResearchStatus.VERIFYING)
        if outcome.text:
            artifact = self.evidence_store.save_artifact_text(
                state.research_id,
                artifact_type="final_answer",
                text=outcome.text,
                summary="Agent final answer",
            )
            state.artifacts.append(artifact)
        state.verification_report = self.evidence_store.verify_state(state)
        if outcome.is_error:
            state.transition(ResearchStatus.BLOCKED)
        else:
            state.transition(ResearchStatus.COMPLETED)
        self.evidence_store.save_state(state)
        return state
