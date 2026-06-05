"""Eager attachment ingestion before the agent loop (context warm-up)."""

from __future__ import annotations

import re
from html import unescape
from pathlib import Path

import requests
from pypdf import PdfReader

from asv_agent.context.files import stage_file
from asv_agent.tools.registry import mcp_tool_name

_MAX_PDF_PAGES = 40
_MAX_PREFETCH_CHARS = 24_000
_FETCH_TIMEOUT = 30


def _strip_html(html: str) -> str:
    text = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", html, flags=re.I)
    text = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return unescape(re.sub(r"\s+", " ", text)).strip()


def _truncate(text: str, limit: int = _MAX_PREFETCH_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n...[预摄取截断，原文约 {len(text)} 字符]"


def prefetch_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    limit = min(len(reader.pages), _MAX_PDF_PAGES)
    parts = []
    for i in range(limit):
        parts.append(f"--- Page {i + 1} ---\n{reader.pages[i].extract_text() or ''}")
    return _truncate(f"### PDF: {path.name}\n\n" + "\n\n".join(parts))


def prefetch_url(url: str) -> str:
    resp = requests.get(
        url,
        timeout=_FETCH_TIMEOUT,
        headers={"User-Agent": "ASV-Research-Agent/1.0"},
    )
    resp.raise_for_status()
    ct = resp.headers.get("Content-Type", "")
    if "pdf" in ct.lower() or url.lower().endswith(".pdf"):
        return f"### URL (PDF): {url}\n请用 {mcp_tool_name('extract_pdf_text')} 读取本地副本。"
    body = _strip_html(resp.text) if "html" in ct.lower() else resp.text
    return _truncate(f"### URL: {url}\n\n{body}")


def build_prefetch_block(
    *,
    pdf_paths: list[str] | None = None,
    urls: list[str] | None = None,
) -> str:
    """Extract PDF/URL text up front so the first turn has full context."""
    blocks: list[str] = []
    for raw in pdf_paths or []:
        p = Path(raw).expanduser()
        if not p.exists():
            blocks.append(f"### PDF（未找到）: {raw}")
            continue
        try:
            staged = stage_file(p)
            blocks.append(prefetch_pdf(staged))
        except Exception as exc:
            blocks.append(f"### PDF 预摄取失败 ({p.name}): {exc}")

    for url in urls or []:
        u = url.strip()
        if not u:
            continue
        try:
            blocks.append(prefetch_url(u))
        except Exception as exc:
            blocks.append(f"### URL 预摄取失败 ({u}): {exc}")

    if not blocks:
        return ""
    return "## 预摄取附件内容\n\n" + "\n\n".join(blocks)
