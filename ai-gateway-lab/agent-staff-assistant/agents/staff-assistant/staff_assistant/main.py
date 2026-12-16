"""Composition root: wires the real adapters (managed identity, gateway clients, Agent Framework) and serves the API."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
import uvicorn
from fastapi import FastAPI

from staff_assistant.agent import PolicyAgent
from staff_assistant.api import ServiceFactory, create_app
from staff_assistant.config import Settings, load_settings
from staff_assistant.gateway import (
    KEY_VAULT_AUDIENCE,
    KEY_VAULT_TIMEOUT_SECONDS,
    GatewayEmbedder,
    GatewayKey,
    build_chat_client,
    build_gateway_client,
    build_token_provider,
    create_credential,
)
from staff_assistant.knowledge import load_snippets
from staff_assistant.service import StaffAssistant
from staff_assistant.telemetry import configure_logging, configure_telemetry


def service_factory(settings: Settings) -> ServiceFactory:
    """Create the credential and clients inside the running event loop (on start-up), and close them on shutdown."""
    snippets = load_snippets(settings.policies_path)  # fail fast on a broken knowledge base, before serving

    @asynccontextmanager
    async def factory() -> AsyncIterator[StaffAssistant]:
        credential = create_credential(settings.azure_client_id)
        # The gateway key (ADR-053): read from Key Vault with the same identity, over a client of its own, so the key
        # header never goes to Key Vault and the Key Vault token never goes to the gateway.
        key_vault_http = httpx2.AsyncClient(timeout=KEY_VAULT_TIMEOUT_SECONDS, follow_redirects=False)
        gateway_key = GatewayKey(
            settings.gateway_key_secret_uri, build_token_provider(credential, KEY_VAULT_AUDIENCE), key_vault_http
        )
        client = build_gateway_client(
            settings, build_token_provider(credential, settings.gateway_audience), gateway_key
        )
        embedder = GatewayEmbedder(client, settings.embedding_deployment)
        chat_client = build_chat_client(settings, client)
        try:
            yield StaffAssistant(
                snippets=snippets,
                embedder=embedder,
                answerer=PolicyAgent(chat_client, max_completion_tokens=settings.max_completion_tokens),
                top_k=settings.top_k,
            )
        finally:
            await embedder.close()  # closes the one client chat and embeddings share
            await key_vault_http.aclose()
            credential.close()

    return factory


def build_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    configure_telemetry(settings)  # before the FastAPI app exists, so its instrumentation applies
    return create_app(service_factory(settings))


def run() -> None:
    configure_logging()
    settings = load_settings()
    uvicorn.run(
        build_app(settings),
        host=settings.host,
        port=settings.port,
        server_header=False,
        date_header=False,
        access_log=False,  # request spans go to App Insights; access logs would only repeat the probes
        log_config=None,  # keep the logging configured above
    )
