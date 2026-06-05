"""Session registry and Claude Code session listing (cross-run context)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from asv_agent.paths import WORKSPACE, ensure_workspace

SESSION_DIR = WORKSPACE / ".session"
LAST_SESSION_FILE = SESSION_DIR / "last.json"
HISTORY_FILE = SESSION_DIR / "history.json"
_MAX_HISTORY = 30


@dataclass
class SessionRecord:
    session_id: str
    updated_at: str
    preview: str = ""
    title: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_session_dir() -> Path:
    ensure_workspace()
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    (WORKSPACE / "notes").mkdir(exist_ok=True)
    (WORKSPACE / "scripts").mkdir(exist_ok=True)
    return SESSION_DIR


def save_session(
    session_id: str,
    *,
    preview: str = "",
    title: str = "",
) -> SessionRecord:
    ensure_session_dir()
    record = SessionRecord(
        session_id=session_id,
        updated_at=_now_iso(),
        preview=(preview[:200] + "…") if len(preview) > 200 else preview,
        title=title[:120],
    )
    LAST_SESSION_FILE.write_text(
        json.dumps(record.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    history: list[dict[str, Any]] = []
    if HISTORY_FILE.exists():
        try:
            history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            history = []
    history = [h for h in history if h.get("session_id") != session_id]
    history.insert(0, record.to_dict())
    HISTORY_FILE.write_text(
        json.dumps(history[:_MAX_HISTORY], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return record


def load_last_session_id() -> str | None:
    if not LAST_SESSION_FILE.exists():
        return None
    try:
        data = json.loads(LAST_SESSION_FILE.read_text(encoding="utf-8"))
        sid = data.get("session_id")
        return sid if isinstance(sid, str) and sid.strip() else None
    except (json.JSONDecodeError, OSError):
        return None


def load_session_history() -> list[SessionRecord]:
    if not HISTORY_FILE.exists():
        return []
    try:
        raw = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    out: list[SessionRecord] = []
    for item in raw:
        if isinstance(item, dict) and item.get("session_id"):
            out.append(
                SessionRecord(
                    session_id=item["session_id"],
                    updated_at=item.get("updated_at", ""),
                    preview=item.get("preview", ""),
                    title=item.get("title", ""),
                )
            )
    return out


def list_claude_sessions(*, limit: int = 20) -> list[dict[str, Any]]:
    try:
        from claude_agent_sdk import list_sessions
    except ImportError:
        return []

    ensure_workspace()
    try:
        sessions = list_sessions(directory=str(WORKSPACE.resolve()), limit=limit)
    except Exception:
        return []

    rows: list[dict[str, Any]] = []
    for s in sessions:
        rows.append(
            {
                "session_id": s.session_id,
                "summary": getattr(s, "summary", "") or "",
                "first_prompt": getattr(s, "first_prompt", "") or "",
                "last_modified": getattr(s, "last_modified", None),
            }
        )
    return rows


def format_sessions_table(
    local_history: list[SessionRecord],
    claude_sessions: list[dict[str, Any]],
) -> str:
    lines = ["## 本地最近会话 (.session/history.json)", ""]
    if not local_history:
        lines.append("（无记录）")
    else:
        for i, r in enumerate(local_history[:10], 1):
            label = r.title or r.preview or "(无标题)"
            lines.append(f"{i}. `{r.session_id}` — {label}")
            lines.append(f"   更新: {r.updated_at}")
    lines.extend(["", "## Claude Code 工作区会话 (workspace cwd)", ""])
    if not claude_sessions:
        lines.append("（未找到或 CLI 会话目录不可用）")
    else:
        for i, s in enumerate(claude_sessions, 1):
            summary = s.get("summary") or s.get("first_prompt") or "(无摘要)"
            lines.append(f"{i}. `{s['session_id']}` — {summary}")
    lines.extend(
        [
            "",
            "续聊: `python run_asv_agent.py --continue \"后续问题\"`",
            "指定: `python run_asv_agent.py --resume <session_id> \"问题\"`",
            "最近: `python run_asv_agent.py --resume-last \"问题\"`",
            "交互: `python run_asv_agent.py --chat --continue`",
        ]
    )
    return "\n".join(lines)
