"""The synthetic document corpus (ska ADR-0106, ADR-0119).

Each document is Markdown with a YAML front matter block. The front matter becomes blob metadata (which the
Search indexer exposes as document fields); the body is uploaded as the blob content.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DOC_ID_PATTERN = re.compile(r"^(POL|SOP|FRM)-\d{3}$")
CATEGORY_BY_PREFIX = {"POL": "policy", "SOP": "sop", "FRM": "formulary"}
CONTAINER_BY_CATEGORY = {"policy": "policies", "sop": "sops", "formulary": "formulary"}
REQUIRED_FIELDS = ("doc_id", "title", "category", "department", "owner_role", "version", "effective_date", "audience")
METADATA_FIELDS = ("doc_id", "title", "category", "department", "version", "effective_date", "audience")
SYNTHETIC_BANNER = "SYNTHETIC DOCUMENT."
AUDIENCES = ("all-staff", "clinical-staff")


class CorpusError(ValueError):
    """Raised when a document breaks the corpus rules."""


@dataclass(frozen=True)
class Document:
    path: Path
    container: str
    blob_name: str
    front_matter: dict
    body: str
    metadata: dict = field(repr=False)

    @property
    def doc_id(self) -> str:
        return self.front_matter["doc_id"]

    @property
    def content(self) -> bytes:
        return self.body.encode("utf-8")

    @property
    def md5(self) -> bytes:
        return hashlib.md5(self.content, usedforsecurity=False).digest()


def split_front_matter(text: str) -> tuple[dict, str]:
    """Split '---' YAML front matter from the Markdown body."""
    if not text.startswith("---\n"):
        raise CorpusError("missing front matter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise CorpusError("unterminated front matter")
    meta = yaml.safe_load(text[4:end]) or {}
    if not isinstance(meta, dict):
        raise CorpusError("front matter is not a mapping")
    return meta, text[end + 5 :].lstrip("\n")


def _ascii(value: str, key: str, path: Path) -> str:
    try:
        value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise CorpusError(f"{path.name}: metadata {key} must be ASCII (blob metadata)") from exc
    return value


def load_document(path: Path) -> Document:
    meta, body = split_front_matter(path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_FIELDS if not meta.get(k)]
    if missing:
        raise CorpusError(f"{path.name}: front matter lacks {', '.join(missing)}")
    meta = {k: str(v) for k, v in meta.items()}
    doc_id = meta["doc_id"]
    if not DOC_ID_PATTERN.match(doc_id):
        raise CorpusError(f"{path.name}: doc_id {doc_id!r} must look like POL-001, SOP-001 or FRM-001")
    category = CATEGORY_BY_PREFIX[doc_id[:3]]
    if meta["category"] != category:
        raise CorpusError(f"{path.name}: category must be {category!r} for {doc_id}")
    if meta["audience"] not in AUDIENCES:
        raise CorpusError(f"{path.name}: audience must be one of {AUDIENCES}")
    if SYNTHETIC_BANNER not in body[:400]:
        raise CorpusError(f"{path.name}: the synthetic-content banner must open the document (ska ADR-0119)")
    if not path.name.startswith(doc_id.lower()):
        raise CorpusError(f"{path.name}: file name must start with {doc_id.lower()}")

    metadata = {k: _ascii(meta[k], k, path) for k in METADATA_FIELDS}
    # Citations show the title; prefixing the ID lets answers and evaluations name the source exactly.
    metadata["title"] = f"{doc_id}: {meta['title']}"
    metadata["is_deleted"] = "false"
    container = CONTAINER_BY_CATEGORY[category]
    return Document(path=path, container=container, blob_name=path.name, front_matter=meta, body=body, metadata=metadata)


def load_corpus(root: Path) -> list[Document]:
    """Load every document under documents/<container>/ and check corpus-wide rules."""
    docs: list[Document] = []
    for path in sorted(root.glob("*/*.md")):
        doc = load_document(path)
        if path.parent.name != doc.container:
            raise CorpusError(f"{path}: a {doc.front_matter['category']} belongs in {doc.container}/")
        docs.append(doc)
    ids = [d.doc_id for d in docs]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise CorpusError(f"duplicate doc_id: {', '.join(duplicates)}")
    if not docs:
        raise CorpusError(f"no documents under {root}")
    return docs
