"""Project paths."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = PROJECT_ROOT / "workspace"
UPLOADS = WORKSPACE / "uploads"


def ensure_workspace() -> Path:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    return WORKSPACE
