"""Fakes shared by the unit tests: no network, no Azure, no model."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from staff_assistant.gateway import GatewayError
from staff_assistant.knowledge import Snippet
from staff_assistant.retrieval import ScoredSnippet, SnippetIndex

APP_CLIENT_ID = "11111111-1111-1111-1111-111111111111"
PROBE_CLIENT_ID = "22222222-2222-2222-2222-222222222222"
# The app's gateway key secret (ADR-053) and made-up key values: none of them may ever reach a log or a report.
KEY_VAULT_HOST = "kvagentstadevabcde.vault.azure.net"
KEY_SECRET_URI = f"https://{KEY_VAULT_HOST}/secrets/aiplz-gateway-key-staff-assistant"
GATEWAY_KEY = "gateway-key-0123456789abcdef"
ROTATED_GATEWAY_KEY = "gateway-key-fedcba9876543210"

# A tiny bag-of-words "embedding": one dimension per keyword. Enough to make ranking behave like the real thing.
VOCABULARY = (
    "leave",
    "annual",
    "sick",
    "unwell",
    "parental",
    "carer",
    "access",
    "system",
    "password",
    "locked",
    "lost",
    "stolen",
    "laptop",
    "badge",
    "security",
    "park",
    "permit",
    "night",
    "shuttle",
    "training",
    "mandatory",
    "shift",
    "swap",
)


def keyword_vector(text: str) -> list[float]:
    lowered = text.lower()
    return [float(lowered.count(word)) for word in VOCABULARY]


class FakeEmbedder:
    def __init__(self, *, fail_times: int = 0) -> None:
        self.calls: list[list[str]] = []
        self.fail_times = fail_times

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        if self.fail_times > 0:
            self.fail_times -= 1
            raise GatewayError(status=403, code="caller_not_onboarded")
        return [keyword_vector(text) for text in texts]


class FakeAnswerer:
    """Answers by citing every snippet it was given, like a well-behaved model."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str]]] = []

    async def answer(self, question: str, snippets: Sequence[ScoredSnippet]) -> str:
        ids = [item.snippet.id for item in snippets]
        self.calls.append((question, ids))
        return "Here is what the policy says " + " ".join(f"[{snippet_id}]" for snippet_id in ids)


def index_for(snippets: Sequence[Snippet]) -> tuple[SnippetIndex, Callable[[str], list[float]]]:
    """An index of the real snippets with keyword vectors, and the matching question embedder."""
    return SnippetIndex.build(snippets, [keyword_vector(s.embedding_input) for s in snippets]), keyword_vector
