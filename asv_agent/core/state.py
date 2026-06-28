"""Persistent research workflow state.

These models are intentionally storage-friendly: they can be serialized to JSON
without depending on the Claude SDK runtime.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class ResearchStatus(str, Enum):
    CREATED = "created"
    INGESTING = "ingesting"
    TRIAGING = "triaging"
    PLANNING = "planning"
    RESEARCHING = "researching"
    ANALYZING = "analyzing"
    DRAFTING = "drafting"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class SourceType(str, Enum):
    PDF = "pdf"
    IMAGE = "image"
    URL = "url"
    GITHUB_REPO = "github_repo"
    LOCAL_DIR = "local_dir"
    LOCAL_FILE = "local_file"
    NOTE = "note"


class IngestStatus(str, Enum):
    REGISTERED = "registered"
    STAGED = "staged"
    TRIAGED = "triaged"
    FAILED = "failed"


class InferenceType(str, Enum):
    DIRECT = "direct"
    INFERRED = "inferred"
    RECOMMENDATION = "recommendation"


@dataclass
class Source:
    source_id: str
    source_type: SourceType
    location: str
    ingest_status: IngestStatus = IngestStatus.REGISTERED
    trust_level: str = "user_provided"
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)


@dataclass
class ResearchTask:
    task_id: str
    task_type: str
    status: str = "pending"
    owner_agent: str | None = None
    input_sources: list[str] = field(default_factory=list)
    result: str | None = None
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)


@dataclass
class Evidence:
    evidence_id: str
    source_id: str | None
    claim: str
    quote_or_summary: str
    page_or_path: str | None = None
    confidence: float | None = None
    inference_type: InferenceType = InferenceType.DIRECT
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now)


@dataclass
class Artifact:
    artifact_id: str
    artifact_type: str
    path: str | None = None
    summary: str | None = None
    depends_on_evidence: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now)


@dataclass
class VerificationReport:
    status: str = "not_run"
    issues: list[str] = field(default_factory=list)
    checked_at: str | None = None


@dataclass
class ResearchState:
    research_id: str
    request: str
    status: ResearchStatus = ResearchStatus.CREATED
    intent: str | None = None
    constraints: list[str] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    plan: list[str] = field(default_factory=list)
    tasks: list[ResearchTask] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    artifacts: list[Artifact] = field(default_factory=list)
    verification_report: VerificationReport = field(default_factory=VerificationReport)
    session_id: str | None = None
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)

    @classmethod
    def create(cls, request: str) -> ResearchState:
        return cls(research_id=new_id("research"), request=request)

    def transition(self, status: ResearchStatus) -> None:
        self.status = status
        self.updated_at = utc_now()


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return {k: to_jsonable(v) for k, v in asdict(value).items()}
    if isinstance(value, list):
        return [to_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    return value
