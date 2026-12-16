from __future__ import annotations

import math

import pytest

from fakes import index_for
from staff_assistant.knowledge import Snippet
from staff_assistant.retrieval import SnippetIndex, cosine_similarity, rank

S = [Snippet(id=f"T-0{n}", category="c", title=f"t{n}", text="x") for n in range(1, 5)]


def test_cosine_similarity_basics() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == pytest.approx(-1.0)
    assert cosine_similarity([3.0, 4.0], [6.0, 8.0]) == pytest.approx(1.0)  # length does not matter


def test_zero_vectors_score_zero_instead_of_dividing_by_zero() -> None:
    assert cosine_similarity([0.0, 0.0], [1.0, 2.0]) == 0.0


def test_mismatched_dimensions_are_an_error() -> None:
    with pytest.raises(ValueError, match="dimensions"):
        cosine_similarity([1.0], [1.0, 2.0])


def test_rank_orders_best_first_and_cuts_at_top_k() -> None:
    index = SnippetIndex.build(S, [[1, 0], [0.9, 0.1], [0, 1], [0.5, 0.5]])
    ranked = rank([1.0, 0.0], index, top_k=2)
    assert [item.snippet.id for item in ranked] == ["T-01", "T-02"]
    assert ranked[0].score == pytest.approx(1.0)
    assert ranked[1].score == pytest.approx(0.9 / math.sqrt(0.82))


def test_ties_keep_file_order() -> None:
    index = SnippetIndex.build(S, [[1, 0], [1, 0], [1, 0], [0, 1]])
    assert [item.snippet.id for item in rank([1.0, 0.0], index, top_k=3)] == ["T-01", "T-02", "T-03"]


def test_top_k_larger_than_the_index_returns_everything() -> None:
    index = SnippetIndex.build(S, [[1, 0], [0, 1], [1, 1], [0, 0]])
    assert len(rank([1.0, 0.0], index, top_k=10)) == 4


def test_invalid_inputs_are_rejected() -> None:
    index = SnippetIndex.build(S, [[1, 0], [0, 1], [1, 1], [0, 0]])
    with pytest.raises(ValueError, match="top_k"):
        rank([1.0, 0.0], index, top_k=0)
    with pytest.raises(ValueError, match="dimensions"):
        rank([1.0, 0.0, 0.0], index, top_k=1)
    with pytest.raises(ValueError, match="embeddings"):
        SnippetIndex.build(S, [[1, 0]])
    with pytest.raises(ValueError, match="mixed"):
        SnippetIndex.build(S[:2], [[1, 0], [1, 0, 0]])


@pytest.mark.parametrize(
    ("question", "expected_top"),
    [
        ("How do I request annual leave?", "LEAVE-01"),
        ("I'm unwell and can't come in for my shift, who do I phone?", "LEAVE-02"),
        ("I lost my laptop on the train", "IT-03"),
        ("I lost my badge, how do I get a new one?", "BADGE-02"),
        ("Where can night staff park, and is there a shuttle?", "PARK-02"),
        ("Can I swap a shift with a colleague?", "ROTA-01"),
    ],
)
def test_real_snippets_rank_as_expected(snippets: tuple[Snippet, ...], question: str, expected_top: str) -> None:
    index, embed = index_for(snippets)
    assert rank(embed(question), index, top_k=3)[0].snippet.id == expected_top
