"""Parse, chunk, and persist curated UX knowledge documents."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.rag.retriever import RagUnavailableError, get_collection


KNOWLEDGE_DIRECTORY = Path(__file__).resolve().parents[2] / "data" / "knowledge"
SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf"}
FRONT_MATTER = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", re.DOTALL)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.MULTILINE)


@dataclass(frozen=True)
class KnowledgeChunk:
    content: str
    source_id: str
    title: str
    section: str
    source_url: str
    retrieval_date: str
    content_type: str
    chunk_index: int
    chunk_id: str

    def metadata(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source": self.source_id,
            "title": self.title,
            "section": self.section,
            "source_url": self.source_url,
            "retrieval_date": self.retrieval_date,
            "content_type": self.content_type,
            "chunk_index": self.chunk_index,
        }


def _parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    match = FRONT_MATTER.match(text)
    if match is None:
        return {}, text
    metadata: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip().lower()] = value.strip().strip("\"'")
    return metadata, text[match.end():]


def _split_section(text: str, chunk_size: int, overlap: int) -> list[str]:
    normalized = re.sub(r"[ \t]+", " ", text)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        if end < len(normalized):
            boundary = max(
                normalized.rfind("\n\n", start + chunk_size // 2, end),
                normalized.rfind(". ", start + chunk_size // 2, end),
                normalized.rfind(" ", start + chunk_size // 2, end),
            )
            if boundary > start:
                end = boundary + (1 if normalized[boundary:boundary + 1] == "." else 0)
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _split_document(
    text: str,
    *,
    source_id: str,
    title: str,
    source_url: str = "",
    retrieval_date: str = "",
    content_type: str = "educational_summary",
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[KnowledgeChunk]:
    settings = get_settings()
    size = chunk_size or settings.rag_chunk_size
    chunk_overlap = settings.rag_chunk_overlap if overlap is None else overlap
    if size < 1 or chunk_overlap < 0 or chunk_overlap >= size:
        raise ValueError("Chunk size must be positive and overlap must be smaller than size.")

    headings = list(HEADING.finditer(text))
    sections: list[tuple[str, str]] = []
    if not headings:
        sections.append(("General", text))
    else:
        preamble = text[:headings[0].start()].strip()
        if preamble:
            sections.append(("Introduction", preamble))
        for index, heading in enumerate(headings):
            section_end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            section_text = text[heading.end():section_end].strip()
            sections.append((heading.group(2).strip(), section_text))

    chunks: list[KnowledgeChunk] = []
    for section, section_text in sections:
        for local_index, content in enumerate(_split_section(section_text, size, chunk_overlap)):
            chunk_index = len(chunks)
            digest = hashlib.sha256(
                f"{source_id}\0{section}\0{local_index}\0{content}".encode("utf-8")
            ).hexdigest()
            chunks.append(
                KnowledgeChunk(
                    content=content,
                    source_id=source_id,
                    title=title,
                    section=section,
                    source_url=source_url,
                    retrieval_date=retrieval_date,
                    content_type=content_type,
                    chunk_index=chunk_index,
                    chunk_id=digest,
                )
            )
    return chunks


def _read_source(path: Path) -> tuple[str, dict[str, str]]:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RagUnavailableError("PDF support requires pypdf. Install backend/requirements-rag.txt.") from exc
        try:
            reader = PdfReader(str(path))
            text = "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
        except Exception as exc:
            from pypdf.errors import PdfReadError

            if isinstance(exc, (PdfReadError, OSError, ValueError)):
                raise ValueError(f"Could not parse PDF knowledge file '{path.name}'.") from exc
            raise
        pdf_metadata = reader.metadata
        metadata = {
            "title": str(pdf_metadata.title or "") if pdf_metadata else "",
            "content_type": "source_document",
        }
        return text, metadata

    raw_text = path.read_text(encoding="utf-8-sig")
    metadata, body = _parse_front_matter(raw_text)
    return body, metadata


def load_knowledge_documents(
    directory: Path = KNOWLEDGE_DIRECTORY,
    *,
    max_file_bytes: int = 10 * 1024 * 1024,
) -> list[KnowledgeChunk]:
    settings = get_settings()
    if not directory.exists():
        return []

    chunks: list[KnowledgeChunk] = []
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.name.lower() == "readme.md":
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if path.stat().st_size > max_file_bytes:
            raise ValueError(
                f"Knowledge file '{path.name}' exceeds the {max_file_bytes}-byte size limit."
            )

        text, metadata = _read_source(path)
        source_id = path.relative_to(directory).as_posix()
        title = metadata.get("title") or path.stem.replace("-", " ").replace("_", " ").title()
        chunks.extend(
            _split_document(
                text,
                source_id=source_id,
                title=title,
                source_url=metadata.get("source_url", ""),
                retrieval_date=metadata.get("retrieval_date", ""),
                content_type=metadata.get("content_type", "educational_summary"),
                chunk_size=settings.rag_chunk_size,
                overlap=settings.rag_chunk_overlap,
            )
        )
    return chunks


def reindex_knowledge(
    directory: Path = KNOWLEDGE_DIRECTORY,
    *,
    collection: Any = None,
) -> dict[str, Any]:
    chunks = load_knowledge_documents(directory)
    target_collection = collection or get_collection()
    existing = target_collection.get(include=["metadatas"])
    existing_ids = existing.get("ids", [])
    if chunks:
        target_collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            metadatas=[chunk.metadata() for chunk in chunks],
        )
    desired_ids = {chunk.chunk_id for chunk in chunks}
    stale_ids = [item_id for item_id in existing_ids if item_id not in desired_ids]
    if stale_ids:
        target_collection.delete(ids=stale_ids)
    return {
        "source_count": len({chunk.source_id for chunk in chunks}),
        "chunk_count": len(chunks),
        "embedding_model": get_settings().embedding_model,
    }


def index_knowledge() -> int:
    """Backward-compatible command wrapper returning the indexed chunk count."""
    return int(reindex_knowledge()["chunk_count"])


if __name__ == "__main__":
    report = reindex_knowledge()
    print(
        f"Indexed {report['chunk_count']} chunks from {report['source_count']} sources "
        f"using {report['embedding_model']}."
    )
