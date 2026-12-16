from __future__ import annotations

from pathlib import Path

import pytest

from staff_assistant.knowledge import KnowledgeError, Snippet, load_snippets


def test_the_policy_file_has_twelve_unique_snippets(snippets: tuple[Snippet, ...]) -> None:
    assert len(snippets) == 12
    assert len({snippet.id for snippet in snippets}) == 12


def test_the_policy_file_covers_the_admin_topics(snippets: tuple[Snippet, ...]) -> None:
    categories = {snippet.category for snippet in snippets}
    assert {"leave", "it-access", "badges", "parking"} <= categories


def test_snippets_are_short_and_whitespace_normalised(snippets: tuple[Snippet, ...]) -> None:
    for snippet in snippets:
        assert "\n" not in snippet.text
        assert len(snippet.text.split()) <= 80, snippet.id
        assert snippet.embedding_input.startswith(snippet.title)


def _write(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "policies.yaml"
    path.write_text(content, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("snippets: nope", "snippets"),
        ("snippets: []", "no snippets"),
        ("snippets:\n  - {id: LEAVE-01, category: leave, title: t}", "text"),
        ("snippets:\n  - {id: leave1, category: leave, title: t, text: x}", "LEAVE-01"),
        (
            "snippets:\n  - {id: LEAVE-01, category: a, title: t, text: x}\n  - {id: LEAVE-01, category: a, title: t, "
            "text: y}",
            "duplicate",
        ),
        ("snippets: [", "cannot read"),
    ],
)
def test_broken_policy_files_fail_at_start_up(tmp_path: Path, content: str, message: str) -> None:
    with pytest.raises(KnowledgeError, match=message):
        load_snippets(_write(tmp_path, content))


def test_missing_file_fails(tmp_path: Path) -> None:
    with pytest.raises(KnowledgeError, match="cannot read"):
        load_snippets(tmp_path / "absent.yaml")
