"""Project paths."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = PROJECT_ROOT / "workspace"
UPLOADS = WORKSPACE / "uploads"
RESEARCH_DIR = WORKSPACE / ".research"
RESEARCH_SOURCES = RESEARCH_DIR / "sources"
RESEARCH_EVIDENCE = RESEARCH_DIR / "evidence"
RESEARCH_PLANS = RESEARCH_DIR / "plans"
RESEARCH_ARTIFACTS = RESEARCH_DIR / "artifacts"
RESEARCH_SESSIONS = RESEARCH_DIR / "sessions"


def ensure_workspace() -> Path:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    return WORKSPACE


def ensure_research_workspace() -> Path:
    ensure_workspace()
    for path in (
        RESEARCH_SOURCES,
        RESEARCH_EVIDENCE,
        RESEARCH_PLANS,
        RESEARCH_ARTIFACTS,
        RESEARCH_SESSIONS,
    ):
        path.mkdir(parents=True, exist_ok=True)
    return RESEARCH_DIR
