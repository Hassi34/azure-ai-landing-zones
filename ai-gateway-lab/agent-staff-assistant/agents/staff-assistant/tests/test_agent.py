from __future__ import annotations

from staff_assistant.agent import INSTRUCTIONS, build_message, extract_citations
from staff_assistant.knowledge import Snippet
from staff_assistant.retrieval import ScoredSnippet


def scored(*ids: str) -> list[ScoredSnippet]:
    return [ScoredSnippet(Snippet(id=i, category="c", title=f"Title {i}", text=f"Text {i}."), 0.5) for i in ids]


def test_message_lists_the_snippets_then_the_delimited_question() -> None:
    message = build_message("  How do I park?  ", scored("PARK-01", "PARK-02"))
    lines = message.splitlines()
    assert lines[0] == "Policy snippets:"
    assert lines[1] == "[PARK-01] Title PARK-01: Text PARK-01."
    assert lines[2] == "[PARK-02] Title PARK-02: Text PARK-02."
    assert lines[-1] == "<question>How do I park?</question>"


def test_citations_are_only_ids_that_were_provided_in_order_without_duplicates() -> None:
    provided = scored("LEAVE-01", "LEAVE-02", "IT-01")
    answer = "See [LEAVE-02] and [LEAVE-01], again [LEAVE-02]; not [BADGE-01] or [leave-01]."
    assert extract_citations(answer, provided) == ("LEAVE-02", "LEAVE-01")


def test_no_citations_when_the_model_cites_nothing() -> None:
    assert extract_citations("I don't know.", scored("LEAVE-01")) == ()


def test_instructions_repeat_the_clinical_rule() -> None:
    assert "Never answer clinical or patient questions" in INSTRUCTIONS
    assert "Cite the id" in INSTRUCTIONS
