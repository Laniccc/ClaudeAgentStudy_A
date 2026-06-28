"""Persistent source registry for research inputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

from pypdf import PdfReader

from asv_agent.context.files import stage_file
from asv_agent.core.state import IngestStatus, Source, SourceType, to_jsonable, utc_now
from asv_agent.core.types import UserRequest
from asv_agent.paths import RESEARCH_SOURCES, ensure_research_workspace


class SourceRegistry:
    """Register and persist user-provided research sources."""

    def __init__(self, root: Path = RESEARCH_SOURCES) -> None:
        ensure_research_workspace()
        self.root = root

    def register_request_sources(self, request: UserRequest) -> list[Source]:
        sources: list[Source] = []
        for raw in request.pdf_paths:
            sources.append(self.register_file(raw, SourceType.PDF))
        for raw in request.image_paths:
            sources.append(self.register_file(raw, SourceType.IMAGE))
        for raw in request.urls:
            sources.append(self.register_url(raw, SourceType.URL))
        for raw in request.github_repos:
            sources.append(self.register_url(raw, SourceType.GITHUB_REPO))
        for raw in request.local_dirs:
            sources.append(self.register_local_dir(raw))
        return sources

    def register_file(self, raw_path: str, source_type: SourceType) -> Source:
        original = Path(raw_path).expanduser()
        metadata = {"original_path": str(original)}
        status = IngestStatus.REGISTERED
        location = str(original)
        title = original.name

        try:
            if not original.exists():
                raise FileNotFoundError(raw_path)
            staged = stage_file(original)
            status = IngestStatus.STAGED
            location = str(staged)
            metadata.update(
                {
                    "staged_path": str(staged),
                    "size_bytes": staged.stat().st_size,
                    "suffix": staged.suffix.lower(),
                }
            )
            if source_type == SourceType.PDF:
                metadata.update(_pdf_metadata(staged))
        except Exception as exc:
            status = IngestStatus.FAILED
            metadata["error"] = str(exc)

        source = Source(
            source_id=_stable_source_id(source_type, location),
            source_type=source_type,
            location=location,
            ingest_status=status,
            title=title,
            metadata=metadata,
        )
        return self.save(source)

    def register_url(self, raw_url: str, source_type: SourceType) -> Source:
        url = raw_url.strip()
        parsed = urlparse(url)
        metadata = {
            "scheme": parsed.scheme,
            "netloc": parsed.netloc,
            "path": parsed.path,
        }
        status = IngestStatus.REGISTERED
        if parsed.scheme not in ("http", "https"):
            status = IngestStatus.FAILED
            metadata["error"] = "Only http/https URLs are supported"
        source = Source(
            source_id=_stable_source_id(source_type, url),
            source_type=source_type,
            location=url,
            ingest_status=status,
            title=parsed.path.rstrip("/").split("/")[-1] or parsed.netloc or url,
            metadata=metadata,
        )
        return self.save(source)

    def register_local_dir(self, raw_path: str) -> Source:
        path = Path(raw_path).expanduser()
        metadata = {"original_path": str(path)}
        status = IngestStatus.REGISTERED
        title = path.name
        try:
            if not path.exists():
                raise FileNotFoundError(raw_path)
            if not path.is_dir():
                raise NotADirectoryError(raw_path)
            metadata.update(_local_dir_metadata(path))
        except Exception as exc:
            status = IngestStatus.FAILED
            metadata["error"] = str(exc)

        location_for_id = str(path.resolve()) if path.exists() else raw_path
        source = Source(
            source_id=_stable_source_id(SourceType.LOCAL_DIR, location_for_id),
            source_type=SourceType.LOCAL_DIR,
            location=str(path),
            ingest_status=status,
            title=title,
            metadata=metadata,
        )
        return self.save(source)

    def save(self, source: Source) -> Source:
        source.updated_at = utc_now()
        path = self.root / f"{source.source_id}.json"
        path.write_text(
            json.dumps(to_jsonable(source), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return source

    def list_sources(self) -> list[Source]:
        sources: list[Source] = []
        for path in sorted(self.root.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            sources.append(_source_from_dict(data))
        return sources


def _stable_source_id(source_type: SourceType, location: str) -> str:
    digest = hashlib.sha1(f"{source_type.value}:{location}".encode("utf-8")).hexdigest()
    return f"src_{digest[:12]}"


def _pdf_metadata(path: Path) -> dict:
    reader = PdfReader(str(path))
    info = reader.metadata or {}
    title = getattr(info, "title", None)
    return {
        "page_count": len(reader.pages),
        "pdf_title": title,
    }


def _local_dir_metadata(
    path: Path, *, max_entries: int = 200, max_seen: int = 2000
) -> dict:
    entries: list[str] = []
    file_count = 0
    dir_count = 0
    markers: list[str] = []
    seen = 0
    ignored_dirs = {".git", "__pycache__", ".venv", "node_modules", ".mypy_cache"}
    marker_names = {
        "README.md",
        "pyproject.toml",
        "requirements.txt",
        "package.json",
        "Cargo.toml",
        "go.mod",
        "pom.xml",
    }
    stack = [path]
    while stack and seen < max_seen:
        current = stack.pop()
        try:
            children = sorted(current.iterdir(), key=lambda item: item.name.lower())
        except OSError:
            continue
        for child in children:
            seen += 1
            rel = child.relative_to(path).as_posix()
            if child.is_dir():
                if child.name in ignored_dirs:
                    continue
                dir_count += 1
                stack.append(child)
            else:
                file_count += 1
                if child.name in marker_names:
                    markers.append(rel)
            if len(entries) < max_entries:
                entries.append(rel + ("/" if child.is_dir() else ""))
            if seen >= max_seen:
                break
    return {
        "file_count": file_count,
        "dir_count": dir_count,
        "markers": markers,
        "tree_preview": entries,
        "scan_limited": bool(stack or seen >= max_seen),
    }


def _source_from_dict(data: dict) -> Source:
    return Source(
        source_id=data["source_id"],
        source_type=SourceType(data["source_type"]),
        location=data["location"],
        ingest_status=IngestStatus(data.get("ingest_status", "registered")),
        trust_level=data.get("trust_level", "user_provided"),
        title=data.get("title"),
        metadata=data.get("metadata") or {},
        created_at=data.get("created_at") or utc_now(),
        updated_at=data.get("updated_at") or utc_now(),
    )
