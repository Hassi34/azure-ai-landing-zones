"""The policy snippets the assistant answers from (data/policies.yaml)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

SNIPPET_ID_PATTERN = re.compile(r"^[A-Z]+-\d{2}$")


@dataclass(frozen=True, slots=True)
class Snippet:
    """One synthetic admin policy snippet."""

    id: str
    category: str
    title: str
    text: str

    @property
    def embedding_input(self) -> str:
        """The text that is embedded: the title carries most of the meaning of a short snippet."""
        return f"{self.title}. {self.text}"


class KnowledgeError(ValueError):
    """The policy file is missing, malformed or inconsistent."""


def load_snippets(path: Path) -> tuple[Snippet, ...]:
    """Load and validate the snippets; fail at start-up rather than answer from a broken knowledge base."""
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise KnowledgeError(f"cannot read policy file {path}: {error}") from error
    if not isinstance(document, dict) or not isinstance(document.get("snippets"), list):
        raise KnowledgeError("policy file must be a mapping with a 'snippets' list")

    snippets: list[Snippet] = []
    for index, item in enumerate(document["snippets"]):
        if not isinstance(item, dict):
            raise KnowledgeError(f"snippet {index} is not a mapping")
        missing = [key for key in ("id", "category", "title", "text") if not str(item.get(key, "")).strip()]
        if missing:
            raise KnowledgeError(f"snippet {index} lacks {', '.join(missing)}")
        snippet = Snippet(
            id=str(item["id"]).strip(),
            category=str(item["category"]).strip(),
            title=str(item["title"]).strip(),
            text=" ".join(str(item["text"]).split()),
        )
        if not SNIPPET_ID_PATTERN.match(snippet.id):
            raise KnowledgeError(f"snippet id {snippet.id!r} must look like LEAVE-01")
        snippets.append(snippet)

    ids = [snippet.id for snippet in snippets]
    duplicates = sorted({snippet_id for snippet_id in ids if ids.count(snippet_id) > 1})
    if duplicates:
        raise KnowledgeError(f"duplicate snippet ids: {', '.join(duplicates)}")
    if not snippets:
        raise KnowledgeError("policy file has no snippets")
    return tuple(snippets)
