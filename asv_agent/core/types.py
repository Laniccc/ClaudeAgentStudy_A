"""Shared domain types for the application layer."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SessionConfig:
    """Claude Code session options (resume / continue / fork)."""

    resume: str | None = None
    continue_conversation: bool = False
    session_id: str | None = None
    fork_session: bool = False

    def validate(self) -> None:
        if self.continue_conversation and self.resume:
            raise ValueError("不能同时使用 continue_conversation 与 resume")


@dataclass
class UserRequest:
    """Normalized user input before prompt assembly."""

    query: str = ""
    pdf_paths: list[str] = field(default_factory=list)
    image_paths: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    github_repos: list[str] = field(default_factory=list)
    local_dirs: list[str] = field(default_factory=list)

    @property
    def has_attachments(self) -> bool:
        return bool(
            self.pdf_paths
            or self.image_paths
            or self.urls
            or self.github_repos
            or self.local_dirs
        )
