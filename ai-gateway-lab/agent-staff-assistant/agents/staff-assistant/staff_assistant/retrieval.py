"""Retrieval: rank snippets by cosine similarity to the question (pure functions, no I/O).

Twelve snippets of 1,536 dimensions are ranked in well under a millisecond in plain Python, so there is no vector store
and no numpy: fewer moving parts in the image and in the threat model (ADR-046).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from staff_assistant.knowledge import Snippet

Vector = Sequence[float]


@dataclass(frozen=True, slots=True)
class ScoredSnippet:
    """A snippet with its similarity to the question."""

    snippet: Snippet
    score: float


@dataclass(frozen=True, slots=True)
class SnippetIndex:
    """Snippets and their embeddings, aligned by position."""

    snippets: tuple[Snippet, ...]
    vectors: tuple[tuple[float, ...], ...]

    def __post_init__(self) -> None:
        if len(self.snippets) != len(self.vectors):
            raise ValueError(f"{len(self.snippets)} snippets but {len(self.vectors)} embeddings")
        dimensions = {len(vector) for vector in self.vectors}
        if len(dimensions) > 1:
            raise ValueError(f"embeddings have mixed dimensions: {sorted(dimensions)}")

    @classmethod
    def build(cls, snippets: Sequence[Snippet], vectors: Sequence[Vector]) -> SnippetIndex:
        return cls(tuple(snippets), tuple(tuple(float(x) for x in vector) for vector in vectors))

    @property
    def dimensions(self) -> int:
        return len(self.vectors[0]) if self.vectors else 0


def cosine_similarity(a: Vector, b: Vector) -> float:
    """Cosine similarity in [-1, 1]; 0.0 when either vector is all zeros (nothing to compare)."""
    if len(a) != len(b):
        raise ValueError(f"vector dimensions differ: {len(a)} != {len(b)}")
    dot = math.fsum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(math.fsum(x * x for x in a)) * math.sqrt(math.fsum(y * y for y in b))
    return dot / norm if norm else 0.0


def rank(question_vector: Vector, index: SnippetIndex, top_k: int) -> list[ScoredSnippet]:
    """Return the top_k snippets, best first. Ties keep the policy file's order, so results are deterministic."""
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    if index.snippets and len(question_vector) != index.dimensions:
        raise ValueError(f"question has {len(question_vector)} dimensions, index has {index.dimensions}")
    scored = [
        (cosine_similarity(question_vector, vector), position, snippet)
        for position, (snippet, vector) in enumerate(zip(index.snippets, index.vectors, strict=True))
    ]
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [ScoredSnippet(snippet=snippet, score=score) for score, _, snippet in scored[:top_k]]
