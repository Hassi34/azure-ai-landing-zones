"""Ask the deployed agent a question through the project's Responses API (azure-ai-projects 2.x)."""

from __future__ import annotations

import time
from typing import Callable


def agent_reference(name: str, version: str | None) -> dict:
    ref = {"type": "agent_reference", "name": name}
    if version:
        ref["version"] = str(version)
    return ref


def extract(response) -> tuple[str, list[dict]]:
    """Answer text and url_citation annotations of an OpenAI Responses API result."""
    text = getattr(response, "output_text", "") or ""
    citations = []
    for item in getattr(response, "output", None) or []:
        if getattr(item, "type", None) != "message":
            continue
        for part in getattr(item, "content", None) or []:
            for ann in getattr(part, "annotations", None) or []:
                if getattr(ann, "type", None) == "url_citation":
                    citations.append({"title": getattr(ann, "title", "") or "", "url": getattr(ann, "url", "") or ""})
    return text, citations


def is_throttled(exc: Exception) -> bool:
    return getattr(exc, "status_code", None) == 429 or "429" in str(exc)[:200]


def ask(openai_client, name: str, version: str | None, question: str, attempts: int = 6,
        sleep: Callable[[float], None] = time.sleep) -> tuple[str, list[dict], float]:
    """Return (answer, citations, seconds). Retries 429s (the dev contract allows 10k tokens a minute)."""
    delay = 10.0
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        try:
            response = openai_client.responses.create(input=question, extra_body={"agent_reference": agent_reference(name, version)})
            text, citations = extract(response)
            return text, citations, time.monotonic() - started
        except Exception as exc:  # the openai client raises its own error types
            if attempt == attempts or not is_throttled(exc):
                raise
            retry_after = _retry_after(exc)
            sleep(retry_after if retry_after is not None else delay)
            delay = min(delay * 2, 60.0)
    raise RuntimeError("unreachable")


def _retry_after(exc: Exception) -> float | None:
    headers = getattr(getattr(exc, "response", None), "headers", None) or {}
    try:
        return float(headers.get("retry-after"))
    except (TypeError, ValueError):
        return None
