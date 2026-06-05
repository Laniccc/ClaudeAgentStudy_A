"""Ingest PDF, images, and URLs for research context."""

from __future__ import annotations

import re
from html import unescape
from pathlib import Path
from typing import Annotated

import requests
from claude_agent_sdk import tool
from pypdf import PdfReader

from asv_agent.paths import UPLOADS

_MAX_PDF_PAGES = 80
_MAX_URL_CHARS = 60_000
_FETCH_TIMEOUT = 30


def _resolve_path(file_path: str) -> Path:
    p = Path(file_path).expanduser()
    if not p.is_absolute():
        candidates = [Path.cwd() / p, UPLOADS / p.name, UPLOADS / p]
        for c in candidates:
            if c.exists():
                return c.resolve()
    if not p.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    return p.resolve()


def _strip_html(html: str) -> str:
    text = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", html, flags=re.I)
    text = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(re.sub(r"\s+", " ", text))
    return text.strip()


@tool(
    "extract_pdf_text",
    "从 PDF 论文或报告中提取纯文本，用于文献阅读与综述。",
    {
        "file_path": Annotated[str, "PDF 文件路径（相对或绝对）"],
        "max_pages": Annotated[
            int, "最多提取页数，0 表示全部（上限 80 页）"
        ],
    },
)
async def extract_pdf_text(args: dict) -> dict:
    try:
        path = _resolve_path(args["file_path"])
        if path.suffix.lower() != ".pdf":
            return {
                "content": [{"type": "text", "text": f"非 PDF 文件: {path}"}],
                "is_error": True,
            }
        reader = PdfReader(str(path))
        limit = int(args.get("max_pages") or 0)
        if limit <= 0:
            limit = min(len(reader.pages), _MAX_PDF_PAGES)
        else:
            limit = min(limit, len(reader.pages), _MAX_PDF_PAGES)
        parts: list[str] = []
        for i in range(limit):
            page_text = reader.pages[i].extract_text() or ""
            parts.append(f"--- Page {i + 1} ---\n{page_text}")
        body = "\n\n".join(parts)
        header = f"来源: {path.name} | 页数: {len(reader.pages)} | 已提取: {limit}\n\n"
        return {"content": [{"type": "text", "text": header + body}]}
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"PDF 提取失败: {exc}"}],
            "is_error": True,
        }


@tool(
    "get_image_info",
    "获取鉴伪相关图片（谱图、曲线、架构图）的元数据，便于结合 Read 做视觉分析。",
    {"file_path": Annotated[str, "图片路径（png/jpg/jpeg/webp/gif/bmp）"]},
)
async def get_image_info(args: dict) -> dict:
    try:
        from PIL import Image

        path = _resolve_path(args["file_path"])
        with Image.open(path) as img:
            info = (
                f"文件: {path.name}\n"
                f"路径: {path}\n"
                f"格式: {img.format}\n"
                f"模式: {img.mode}\n"
                f"尺寸: {img.size[0]} x {img.size[1]}\n"
                f"提示: 使用 Read 工具读取该路径可进行谱图/曲线/结构图的详细分析。"
            )
        return {"content": [{"type": "text", "text": info}]}
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"图片信息读取失败: {exc}"}],
            "is_error": True,
        }


@tool(
    "fetch_url_content",
    "抓取网页或论文链接的文本内容（HTML 转纯文本），用于查阅公开资料。",
    {
        "url": Annotated[str, "HTTP/HTTPS 链接"],
        "max_chars": Annotated[int, "返回文本最大字符数，默认 30000"],
    },
)
async def fetch_url_content(args: dict) -> dict:
    url = (args.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        return {
            "content": [{"type": "text", "text": "仅支持 http/https 链接"}],
            "is_error": True,
        }
    max_chars = int(args.get("max_chars") or 30_000)
    max_chars = min(max_chars, _MAX_URL_CHARS)
    try:
        resp = requests.get(
            url,
            timeout=_FETCH_TIMEOUT,
            headers={"User-Agent": "ASV-Research-Agent/1.0"},
        )
        resp.raise_for_status()
        content_type = resp.headers.get("Content-Type", "")
        if "pdf" in content_type.lower() or url.lower().endswith(".pdf"):
            return {
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"链接为 PDF（{url}）。请使用 extract_pdf_text，"
                            "或先将 PDF 下载到 workspace/uploads 后指定路径。"
                        ),
                    }
                ],
            }
        text = _strip_html(resp.text) if "html" in content_type.lower() else resp.text
        if len(text) > max_chars:
            text = text[:max_chars] + f"\n\n...[截断，共约 {len(resp.text)} 字符]"
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"URL: {url}\n状态: {resp.status_code}\n\n{text}",
                }
            ]
        }
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"URL 抓取失败: {exc}"}],
            "is_error": True,
        }


INGEST_TOOLS = [extract_pdf_text, get_image_info, fetch_url_content]
