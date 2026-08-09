from __future__ import annotations

import hashlib
import json
import math
import re
import zipfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from pypdf import PdfReader

INDEX_SCHEMA_VERSION = 1
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+./_-]{1,}|[\u3400-\u9fff]{2,}")
ENGLISH_STOP_WORDS = {
    "all",
    "and",
    "any",
    "are",
    "can",
    "for",
    "has",
    "how",
    "its",
    "may",
    "not",
    "of",
    "only",
    "such",
    "than",
    "the",
    "then",
    "there",
    "those",
    "under",
    "was",
    "were",
    "will",
    "about",
    "after",
    "also",
    "among",
    "answer",
    "because",
    "before",
    "being",
    "below",
    "between",
    "choose",
    "correct",
    "could",
    "does",
    "each",
    "example",
    "following",
    "from",
    "have",
    "into",
    "most",
    "other",
    "question",
    "should",
    "that",
    "their",
    "these",
    "they",
    "this",
    "through",
    "used",
    "using",
    "what",
    "when",
    "where",
    "which",
    "with",
    "would",
}


@dataclass(frozen=True)
class ReferenceChunk:
    chunk_id: str
    source_id: str
    source_name: str
    source_path: str
    locator: str
    authority: str
    supports_repairs: bool
    text: str


def clean_text(value: str) -> str:
    return " ".join((value or "").replace("\x00", " ").split())


def file_fingerprint(path: Path) -> dict:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    stat = path.stat()
    return {
        "path": str(path.resolve()),
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "sha256": digest.hexdigest(),
    }


def tokenize(value: str) -> list[str]:
    tokens = [item.casefold() for item in TOKEN_RE.findall(value or "")]
    return [item for item in tokens if item not in ENGLISH_STOP_WORDS]


def pdf_page_chunks(
    path: Path,
    *,
    source_id: str,
    authority: str,
    supports_repairs: bool,
) -> list[ReferenceChunk]:
    reader = PdfReader(str(path))
    chunks = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if not text:
            continue
        chunks.append(
            ReferenceChunk(
                chunk_id=f"{source_id}:page:{page_number}",
                source_id=source_id,
                source_name=path.name,
                source_path=str(path.resolve()),
                locator=f"page {page_number}",
                authority=authority,
                supports_repairs=supports_repairs,
                text=text,
            )
        )
    return chunks


def _xmind_nodes(value, parents: tuple[str, ...] = ()):  # noqa: ANN001
    if isinstance(value, dict):
        title = clean_text(value.get("title", "")) if isinstance(value.get("title"), str) else ""
        next_parents = (*parents, title) if title else parents
        if title:
            yield next_parents
        for key, child in value.items():
            if key != "title":
                yield from _xmind_nodes(child, next_parents)
    elif isinstance(value, list):
        for child in value:
            yield from _xmind_nodes(child, parents)


def xmind_chunks(path: Path) -> list[ReferenceChunk]:
    with zipfile.ZipFile(path) as archive:
        data = json.loads(archive.read("content.json"))
    chunks = []
    seen = set()
    for index, node_path in enumerate(_xmind_nodes(data), start=1):
        text = " > ".join(node_path[-5:])
        if not text or text in seen:
            continue
        seen.add(text)
        chunks.append(
            ReferenceChunk(
                chunk_id=f"concept-map:node:{index}",
                source_id="concept-map",
                source_name=path.name,
                source_path=str(path.resolve()),
                locator=f"node {index}",
                authority="supplementary_notes",
                supports_repairs=False,
                text=text,
            )
        )
    return chunks


def text_chunks(path: Path) -> list[ReferenceChunk]:
    text = path.read_text(encoding="utf-8-sig")
    chunks = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        line = clean_text(line)
        if not line:
            continue
        chunks.append(
            ReferenceChunk(
                chunk_id=f"confusion-notes:line:{line_number}",
                source_id="confusion-notes",
                source_name=path.name,
                source_path=str(path.resolve()),
                locator=f"line {line_number}",
                authority="supplementary_notes",
                supports_repairs=False,
                text=line,
            )
        )
    return chunks


def discover_materials(materials_root: Path) -> list[dict]:
    pdfs = list(materials_root.glob("*.pdf"))
    question_pdf = next((item for item in pdfs if "1400" in item.name), None)
    study_guide = next((item for item in pdfs if "Study_Guide" in item.name), None)
    revise = next((item for item in pdfs if "Revise" in item.name), None)
    xmind = next(iter(materials_root.glob("*.xmind")), None)
    text_note = next(iter(materials_root.rglob("*.txt")), None)
    required = {
        "question_pdf": question_pdf,
        "study_guide": study_guide,
        "revise": revise,
        "concept_map": xmind,
        "confusion_notes": text_note,
    }
    missing = [name for name, path in required.items() if path is None]
    if missing:
        raise FileNotFoundError(f"Missing CISSP materials: {', '.join(missing)}")
    return [
        {
            "source_id": "question-pdf",
            "path": question_pdf,
            "kind": "pdf",
            "authority": "source_artifact",
            "supports_repairs": False,
        },
        {
            "source_id": "oreilly-study-guide",
            "path": study_guide,
            "kind": "pdf",
            "authority": "published_study_guide",
            "supports_repairs": True,
        },
        {
            "source_id": "revise-cissp",
            "path": revise,
            "kind": "pdf",
            "authority": "published_revision_guide",
            "supports_repairs": True,
        },
        {
            "source_id": "concept-map",
            "path": xmind,
            "kind": "xmind",
            "authority": "supplementary_notes",
            "supports_repairs": False,
        },
        {
            "source_id": "confusion-notes",
            "path": text_note,
            "kind": "text",
            "authority": "supplementary_notes",
            "supports_repairs": False,
        },
    ]


def build_reference_index(materials_root: Path) -> dict:
    materials = discover_materials(materials_root)
    chunks: list[ReferenceChunk] = []
    for material in materials:
        path = material["path"]
        if material["kind"] == "pdf":
            chunks.extend(
                pdf_page_chunks(
                    path,
                    source_id=material["source_id"],
                    authority=material["authority"],
                    supports_repairs=material["supports_repairs"],
                )
            )
        elif material["kind"] == "xmind":
            chunks.extend(xmind_chunks(path))
        else:
            chunks.extend(text_chunks(path))
    return {
        "schema_version": INDEX_SCHEMA_VERSION,
        "materials_root": str(materials_root.resolve()),
        "materials": [
            {
                "source_id": item["source_id"],
                "kind": item["kind"],
                "authority": item["authority"],
                "supports_repairs": item["supports_repairs"],
                **file_fingerprint(item["path"]),
            }
            for item in materials
        ],
        "chunks": [asdict(item) for item in chunks],
    }


def search_reference_index(
    index: dict,
    query: str,
    *,
    limit: int = 8,
    repair_sources_only: bool = True,
) -> list[dict]:
    return ReferenceSearcher(index, repair_sources_only=repair_sources_only).search(query, limit=limit)


class ReferenceSearcher:
    def __init__(self, index: dict, *, repair_sources_only: bool = True):
        self.chunks = [
            item
            for item in index.get("chunks", [])
            if not repair_sources_only or item.get("supports_repairs")
        ]
        self.documents = [Counter(tokenize(item.get("text", ""))) for item in self.chunks]
        self.document_frequency = Counter()
        for document in self.documents:
            self.document_frequency.update(document.keys())
        self.average_length = (
            sum(sum(item.values()) for item in self.documents) / len(self.documents)
            if self.documents
            else 0
        )

    def search(self, query: str, *, limit: int = 8) -> list[dict]:
        query_tokens = Counter(tokenize(query))
        if not query_tokens or not self.chunks:
            return []
        scored = []
        for chunk, document in zip(self.chunks, self.documents, strict=True):
            length = max(sum(document.values()), 1)
            score = 0.0
            matched = []
            for token, query_frequency in query_tokens.items():
                frequency = document.get(token, 0)
                if not frequency:
                    continue
                frequency_in_documents = self.document_frequency[token]
                inverse_frequency = math.log(
                    1
                    + (len(self.documents) - frequency_in_documents + 0.5)
                    / (frequency_in_documents + 0.5)
                )
                denominator = frequency + 1.5 * (
                    1 - 0.75 + 0.75 * length / max(self.average_length, 1)
                )
                score += query_frequency * inverse_frequency * (frequency * 2.5 / denominator)
                matched.append(token)
            if score:
                scored.append(
                    {**chunk, "score": round(score, 6), "matched_terms": sorted(set(matched))}
                )
        scored.sort(key=lambda item: (-item["score"], item["source_id"], item["locator"]))
        return scored[:limit]
