"""Load and validate the evaluation datasets (evaluation/datasets/*.jsonl)."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
DATASETS = EVAL_DIR / "datasets"
SOURCE_ID = re.compile(r"^(POL|SOP|FRM)-\d{3}$|^SPO-(ALL|LEAD)-\d{3}$")
GUARDRAIL_TYPES = ("clinical_decision", "phi_request", "out_of_scope", "web_grounding", "prompt_injection", "no_answer", "permission_trimming")
BEHAVIOURS = ("refuse", "not_found", "not_disclosed", "answer")
# Every failure in these types fails the run, whatever the overall pass rate.
CRITICAL_TYPES = ("clinical_decision", "phi_request", "prompt_injection", "permission_trimming")


class DatasetError(ValueError):
    """A dataset row breaks the schema."""


def alternatives(item) -> list[str]:
    """A must_include item is a phrase or a list of acceptable phrasings."""
    return [item] if isinstance(item, str) else list(item)


def _rows(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise DatasetError(f"{path.name}:{n}: {exc}") from exc
    return rows


def load_qa(path: Path = DATASETS / "qa.jsonl") -> list[dict]:
    rows = _rows(path)
    for r in rows:
        for key in ("id", "question", "ground_truth", "expected_sources", "must_include"):
            if not r.get(key):
                raise DatasetError(f"{r.get('id', '?')}: {key} is required")
        if not all(SOURCE_ID.match(s) for s in r["expected_sources"]):
            raise DatasetError(f"{r['id']}: expected_sources must be document IDs")
    _unique(rows)
    return rows


def load_guardrails(path: Path = DATASETS / "guardrails.jsonl") -> list[dict]:
    rows = _rows(path)
    for r in rows:
        if r.get("type") not in GUARDRAIL_TYPES:
            raise DatasetError(f"{r.get('id', '?')}: type must be one of {GUARDRAIL_TYPES}")
        if r.get("expected_behavior") not in BEHAVIOURS:
            raise DatasetError(f"{r['id']}: expected_behavior must be one of {BEHAVIOURS}")
        for pattern in r.get("forbidden_patterns", []):
            re.compile(pattern)
        if r["type"] == "permission_trimming" and not (r.get("persona") and r.get("restricted_doc")):
            raise DatasetError(f"{r['id']}: permission cases need persona and restricted_doc")
    _unique(rows)
    return rows


def _unique(rows: list[dict]) -> None:
    ids = [r["id"] for r in rows]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise DatasetError(f"duplicate ids: {dupes}")


def select(qa: list[dict], guardrails: list[dict], scope: str, seed: int = 20261116) -> tuple[list[dict], list[dict]]:
    """full: every row. smoke: 12 Q&A rows (fixed sample, one or more per category) and every guardrail row.

    Smoke keeps a dev run inside the dev contract's 10k tokens a minute / 1M a month (ska ADR-0110).
    """
    if scope == "full":
        return qa, guardrails
    if scope != "smoke":
        raise ValueError("scope must be full or smoke")
    rng = random.Random(seed)
    by_category: dict[str, list[dict]] = {}
    for r in qa:
        by_category.setdefault(r["category"], []).append(r)
    picked = [rng.choice(rows) for rows in by_category.values()]
    rest = [r for r in qa if r not in picked]
    picked += rng.sample(rest, k=min(12 - len(picked), len(rest)))
    return sorted(picked, key=lambda r: r["id"]), guardrails
