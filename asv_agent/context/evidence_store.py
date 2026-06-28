"""Evidence and research-session persistence."""

from __future__ import annotations

import json
from pathlib import Path

from asv_agent.core.state import (
    Artifact,
    Evidence,
    ResearchState,
    VerificationReport,
    to_jsonable,
    utc_now,
)
from asv_agent.paths import (
    RESEARCH_ARTIFACTS,
    RESEARCH_EVIDENCE,
    RESEARCH_SESSIONS,
    ensure_research_workspace,
)


class EvidenceStore:
    """Append-only JSONL evidence store plus session snapshots."""

    def __init__(
        self,
        evidence_root: Path = RESEARCH_EVIDENCE,
        session_root: Path = RESEARCH_SESSIONS,
        artifact_root: Path = RESEARCH_ARTIFACTS,
    ) -> None:
        ensure_research_workspace()
        self.evidence_root = evidence_root
        self.session_root = session_root
        self.artifact_root = artifact_root

    def append_evidence(self, research_id: str, evidence: Evidence) -> Evidence:
        path = self.evidence_root / f"{research_id}.jsonl"
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(to_jsonable(evidence), ensure_ascii=False) + "\n")
        return evidence

    def list_evidence(self, research_id: str) -> list[Evidence]:
        path = self.evidence_root / f"{research_id}.jsonl"
        if not path.exists():
            return []
        items: list[Evidence] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            data = json.loads(line)
            items.append(Evidence(**data))
        return items

    def save_artifact_text(
        self,
        research_id: str,
        *,
        artifact_type: str,
        text: str,
        summary: str | None = None,
    ) -> Artifact:
        artifact_dir = self.artifact_root / research_id
        artifact_dir.mkdir(parents=True, exist_ok=True)
        path = artifact_dir / f"{artifact_type}.md"
        path.write_text(text, encoding="utf-8")
        return Artifact(
            artifact_id=f"art_{artifact_type}_{research_id[-6:]}",
            artifact_type=artifact_type,
            path=str(path),
            summary=summary,
            metadata={"size_chars": len(text)},
        )

    def save_state(self, state: ResearchState) -> Path:
        state.updated_at = utc_now()
        path = self.session_root / f"{state.research_id}.json"
        path.write_text(
            json.dumps(to_jsonable(state), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path

    def verify_state(self, state: ResearchState) -> VerificationReport:
        issues: list[str] = []
        source_ids = {source.source_id for source in state.sources}

        for source in state.sources:
            if source.ingest_status.value == "failed":
                issues.append(
                    f"Source {source.source_id} failed to ingest: "
                    f"{source.metadata.get('error', 'unknown error')}"
                )

        for evidence in state.evidence:
            if evidence.source_id and evidence.source_id not in source_ids:
                issues.append(
                    f"Evidence {evidence.evidence_id} references unknown source "
                    f"{evidence.source_id}"
                )

        for artifact in state.artifacts:
            if artifact.path and not Path(artifact.path).exists():
                issues.append(f"Artifact path does not exist: {artifact.path}")

        return VerificationReport(
            status="passed" if not issues else "issues_found",
            issues=issues,
            checked_at=utc_now(),
        )
