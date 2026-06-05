"""Build agent prompts from user text and optional attachments."""

from __future__ import annotations

import shutil
from pathlib import Path

from asv_agent.paths import UPLOADS, ensure_workspace

_SUPPORTED_IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


def _stage_file(src: Path) -> Path:
    ensure_workspace()
    dest = UPLOADS / src.name
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    return dest


def build_user_prompt(
    query: str,
    *,
    pdf_paths: list[str] | None = None,
    image_paths: list[str] | None = None,
    urls: list[str] | None = None,
) -> str:
    """Compose final prompt with attachment hints for the agent."""
    sections = [query.strip()]

    attachments: list[str] = []
    for raw in pdf_paths or []:
        p = Path(raw).expanduser()
        if p.exists():
            staged = _stage_file(p)
            attachments.append(
                f"- PDF: `{staged}` — 请用 `mcp__asv_research__extract_pdf_text` 读取"
            )
        else:
            attachments.append(f"- PDF（未找到）: {raw}")

    for raw in image_paths or []:
        p = Path(raw).expanduser()
        if p.exists():
            staged = _stage_file(p)
            suffix = p.suffix.lower()
            if suffix in _SUPPORTED_IMAGE:
                attachments.append(
                    f"- 图片: `{staged}` — 先用 `mcp__asv_research__get_image_info`，"
                    "再用 Read 分析谱图/曲线/结构"
                )
            else:
                attachments.append(f"- 图片（格式可能不支持）: `{staged}`")
        else:
            attachments.append(f"- 图片（未找到）: {raw}")

    for url in urls or []:
        u = url.strip()
        if u:
            attachments.append(
                f"- 链接: {u} — 请用 `mcp__asv_research__fetch_url_content` 获取内容"
            )

    if attachments:
        sections.append("\n## 用户附件\n" + "\n".join(attachments))

    return "\n".join(sections)
