"""Fixtures for the unit tests. Fakes live in fakes.py."""

from __future__ import annotations

import pytest

from fakes import APP_CLIENT_ID, KEY_SECRET_URI
from staff_assistant.config import DEFAULT_POLICIES_PATH
from staff_assistant.knowledge import Snippet, load_snippets


@pytest.fixture(scope="session")
def snippets() -> tuple[Snippet, ...]:
    return load_snippets(DEFAULT_POLICIES_PATH)


@pytest.fixture
def app_env() -> dict[str, str]:
    return {
        "GATEWAY_URL": "https://apim-aiplz-dev-eus2-abcde.azure-api.net",
        "GATEWAY_AUDIENCE": "api://app-aigw-dev",
        "AZURE_CLIENT_ID": APP_CLIENT_ID,
        "GATEWAY_KEY_SECRET_URI": KEY_SECRET_URI,
        "CHAT_DEPLOYMENT": "gpt-5-mini",
        "EMBEDDING_DEPLOYMENT": "text-embedding-3-small",
        "OPENAI_API_VERSION": "2024-10-21",
        "TOP_K": "3",
    }
