"""Assemble user prompts with staged attachments and optional prefetch."""

from __future__ import annotations

from pathlib import Path

from asv_agent.context.files import stage_file
from asv_agent.context.prefetch import build_prefetch_block
from asv_agent.core.types import UserRequest
from asv_agent.settings import AppSettings
from asv_agent.tools.registry import mcp_tool_name

_SUPPORTED_IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


class PromptAssembler:
    """Context layer: normalize UserRequest → final prompt string."""

    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or AppSettings.from_env()

    def assemble(self, request: UserRequest) -> str:
        sections = [request.query.strip()] if request.query.strip() else []

        if self.settings.prefetch_attachments and (request.pdf_paths or request.urls):
            block = build_prefetch_block(
                pdf_paths=request.pdf_paths,
                urls=request.urls,
            )
            if block:
                sections.append(block)

        attachments = self._attachment_hints(request)
        if attachments:
            sections.append("\n## 用户附件\n" + "\n".join(attachments))

        body = "\n".join(sections).strip()
        return body or "（请根据附件与上下文完成任务）"

    def _attachment_hints(self, request: UserRequest) -> list[str]:
        mcp = mcp_tool_name
        hints: list[str] = []
        for raw in request.pdf_paths:
            p = Path(raw).expanduser()
            if p.exists():
                staged = stage_file(p)
                if self.settings.prefetch_attachments:
                    hints.append(
                        f"- PDF: `{staged}`（正文已预摄取；必要时可用 {mcp('extract_pdf_text')} 核对）"
                    )
                else:
                    hints.append(
                        f"- PDF: `{staged}` — 请用 {mcp('extract_pdf_text')} 读取"
                    )
            else:
                hints.append(f"- PDF（未找到）: {raw}")

        for raw in request.image_paths:
            p = Path(raw).expanduser()
            if p.exists():
                staged = stage_file(p)
                if p.suffix.lower() in _SUPPORTED_IMAGE:
                    hints.append(
                        f"- 图片: `{staged}` — 先用 {mcp('get_image_info')}，再用 Read 分析"
                    )
                else:
                    hints.append(f"- 图片（格式可能不支持）: `{staged}`")
            else:
                hints.append(f"- 图片（未找到）: {raw}")

        for url in request.urls:
            u = url.strip()
            if u:
                if self.settings.prefetch_attachments:
                    hints.append(f"- 链接: {u}（正文已预摄取；必要时可用 {mcp('fetch_url_content')}）")
                else:
                    hints.append(f"- 链接: {u} — 请用 {mcp('fetch_url_content')} 获取")
        for repo in request.github_repos:
            r = repo.strip()
            if r:
                hints.append(
                    f"- GitHub repo: {r} — first inspect README, file tree, "
                    "dependencies, and entry points before giving implementation advice."
                )
        for raw in request.local_dirs:
            p = Path(raw).expanduser()
            if p.exists() and p.is_dir():
                hints.append(
                    f"- Local project folder: `{p}` — scan structure first, then read relevant files."
                )
            else:
                hints.append(f"- Local project folder (not found): {raw}")
        return hints


def build_user_prompt(
    query: str,
    *,
    pdf_paths: list[str] | None = None,
    image_paths: list[str] | None = None,
    urls: list[str] | None = None,
    github_repos: list[str] | None = None,
    local_dirs: list[str] | None = None,
) -> str:
    """Backward-compatible helper."""
    return PromptAssembler().assemble(
        UserRequest(
            query=query,
            pdf_paths=list(pdf_paths or []),
            image_paths=list(image_paths or []),
            urls=list(urls or []),
            github_repos=list(github_repos or []),
            local_dirs=list(local_dirs or []),
        )
    )
