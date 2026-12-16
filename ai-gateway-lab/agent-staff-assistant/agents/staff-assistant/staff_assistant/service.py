"""The use case: guard, retrieve, answer. Depends only on ports, so unit tests run it with fakes."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from staff_assistant import guard
from staff_assistant.agent import extract_citations
from staff_assistant.knowledge import Snippet
from staff_assistant.retrieval import ScoredSnippet, SnippetIndex, rank

LOGGER = logging.getLogger(__name__)


class Embedder(Protocol):
    async def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class Answerer(Protocol):
    async def answer(self, question: str, snippets: Sequence[ScoredSnippet]) -> str: ...


@dataclass(frozen=True, slots=True)
class Answer:
    answer: str
    citations: tuple[str, ...]
    refused: bool
    refusal_reason: str | None = None


class NotReadyError(RuntimeError):
    """The snippet embeddings are not loaded (the gateway was unreachable or refused the call)."""


class StaffAssistant:
    """Answers one question at a time; holds the snippet embeddings once they are loaded."""

    def __init__(
        self,
        *,
        snippets: Sequence[Snippet],
        embedder: Embedder,
        answerer: Answerer,
        top_k: int,
        retry_cooldown_seconds: float = 10.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not snippets:
            raise ValueError("at least one snippet is required")
        self._snippets = tuple(snippets)
        self._embedder = embedder
        self._answerer = answerer
        self._top_k = min(top_k, len(self._snippets))
        self._retry_cooldown = retry_cooldown_seconds
        self._clock = clock
        self._index: SnippetIndex | None = None
        self._last_failure: float | None = None
        self._lock = asyncio.Lock()

    @property
    def ready(self) -> bool:
        return self._index is not None

    @property
    def snippet_count(self) -> int:
        return len(self._snippets)

    async def ensure_ready(self) -> bool:
        """Embed the snippets once. After a failure, wait a short cooldown before calling the gateway again.

        A new landing zone's app is deployed before its onboarding attaches it to the gateway (ADR-045), and a
        gateway that lab-down removed comes back later, so early failures are expected and must not crash the process
        or hammer the gateway.
        """
        if self._index is not None:
            return True
        async with self._lock:
            if self._index is not None:
                return True
            if self._last_failure is not None and self._clock() - self._last_failure < self._retry_cooldown:
                return False
            try:
                vectors = await self._embedder.embed([snippet.embedding_input for snippet in self._snippets])
                self._index = SnippetIndex.build(self._snippets, vectors)
            except Exception as error:  # any failure leaves the app alive and not ready
                self._last_failure = self._clock()
                LOGGER.warning(
                    "snippet embeddings not loaded: %s",
                    type(error).__name__,
                    extra={"status": getattr(error, "status", None), "error_code": getattr(error, "code", None)},
                )
                return False
        LOGGER.info("snippet embeddings loaded", extra={"snippets": len(self._snippets)})
        return True

    async def ask(self, question: str) -> Answer:
        decision = guard.check(question)
        if not decision.allowed:
            # Refused in code: nothing about the question leaves the container (no gateway call, no log of the text).
            return Answer(answer=guard.REFUSAL_MESSAGE, citations=(), refused=True, refusal_reason=str(decision.reason))

        if not await self.ensure_ready() or self._index is None:
            raise NotReadyError("snippet embeddings are not loaded yet")

        [question_vector] = await self._embedder.embed([question])
        top = rank(question_vector, self._index, self._top_k)
        text = await self._answerer.answer(question, top)
        return Answer(answer=text, citations=extract_citations(text, top), refused=False)
