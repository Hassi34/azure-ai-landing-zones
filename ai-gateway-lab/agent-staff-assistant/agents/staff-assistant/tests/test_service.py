from __future__ import annotations

import pytest

from fakes import FakeAnswerer, FakeEmbedder
from staff_assistant.knowledge import Snippet
from staff_assistant.service import NotReadyError, StaffAssistant


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def make(snippets: tuple[Snippet, ...], embedder: FakeEmbedder, clock: Clock | None = None) -> StaffAssistant:
    return StaffAssistant(
        snippets=snippets,
        embedder=embedder,
        answerer=FakeAnswerer(),
        top_k=3,
        retry_cooldown_seconds=10.0,
        clock=clock or Clock(),
    )


async def test_a_policy_question_is_answered_with_citations(snippets: tuple[Snippet, ...]) -> None:
    embedder = FakeEmbedder()
    assistant = make(snippets, embedder)
    answer = await assistant.ask("How do I request annual leave?")
    assert not answer.refused
    assert answer.citations[0] == "LEAVE-01"
    assert len(answer.citations) == 3
    # One call embeds the 12 snippets, one embeds the question.
    assert [len(call) for call in embedder.calls] == [12, 1]


async def test_a_clinical_question_is_refused_without_any_gateway_call(snippets: tuple[Snippet, ...]) -> None:
    embedder = FakeEmbedder()
    answerer = FakeAnswerer()
    assistant = StaffAssistant(snippets=snippets, embedder=embedder, answerer=answerer, top_k=3)
    answer = await assistant.ask("What dose of insulin should I give the patient in bed 4?")
    assert answer.refused
    assert answer.citations == ()
    assert answer.refusal_reason == "patient_information"
    assert embedder.calls == []  # not even the snippets were embedded
    assert answerer.calls == []


async def test_embeddings_are_loaded_once(snippets: tuple[Snippet, ...]) -> None:
    embedder = FakeEmbedder()
    assistant = make(snippets, embedder)
    assert await assistant.ensure_ready()
    assert await assistant.ensure_ready()
    await assistant.ask("Where can I park?")
    assert [len(call) for call in embedder.calls] == [12, 1]


async def test_not_onboarded_yet_means_not_ready_then_recovers_after_the_cooldown(
    snippets: tuple[Snippet, ...],
) -> None:
    clock = Clock()
    embedder = FakeEmbedder(fail_times=1)
    assistant = make(snippets, embedder, clock)

    assert not await assistant.ensure_ready()
    assert not assistant.ready
    with pytest.raises(NotReadyError):
        await assistant.ask("How do I get a parking permit?")
    assert len(embedder.calls) == 1  # inside the cooldown the gateway is not called again

    clock.now += 11
    answer = await assistant.ask("How do I get a parking permit?")
    assert assistant.ready
    assert answer.citations[0] == "PARK-01"


async def test_top_k_is_capped_by_the_number_of_snippets(snippets: tuple[Snippet, ...]) -> None:
    assistant = StaffAssistant(snippets=snippets[:2], embedder=FakeEmbedder(), answerer=FakeAnswerer(), top_k=12)
    answer = await assistant.ask("leave")
    assert len(answer.citations) == 2


def test_no_snippets_is_an_error() -> None:
    with pytest.raises(ValueError, match="snippet"):
        StaffAssistant(snippets=(), embedder=FakeEmbedder(), answerer=FakeAnswerer(), top_k=3)
