"""File staging for user attachments."""

from __future__ import annotations

import shutil
from pathlib import Path

from asv_agent.paths import UPLOADS, ensure_workspace


def stage_file(src: Path) -> Path:
    ensure_workspace()
    dest = UPLOADS / src.name
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    return dest
