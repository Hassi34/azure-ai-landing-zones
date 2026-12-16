"""Wiring of the backend's collaborators. Tests build `Services` with fakes instead."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import httpx
from azure.keyvault.secrets.aio import SecretClient

from .a2a import A2AClient
from .auth import TokenValidator
from .catalogue import AgentCatalogue
from .conversations import ConversationStore, CosmosConversationStore, InMemoryConversationStore
from .credentials import ManagedIdentityAssertion, async_credential, sync_credential
from .gateway_key import GatewayKeyProvider
from .obo import GatewayTokenProvider
from .settings import Settings


@dataclass
class Services:
    settings: Settings
    tokens: TokenValidator
    gateway_tokens: GatewayTokenProvider
    gateway_keys: GatewayKeyProvider
    catalogue: AgentCatalogue
    a2a: A2AClient
    conversations: ConversationStore
    closers: list[Callable[[], Awaitable[None]]] = field(default_factory=list)

    async def close(self) -> None:
        for close in reversed(self.closers):
            await close()


def build_services(settings: Settings) -> Services:
    credential = async_credential(settings)
    http = httpx.AsyncClient(timeout=httpx.Timeout(settings.agent_request_timeout_seconds, connect=10.0))
    closers: list[Callable[[], Awaitable[None]]] = [credential.close, http.aclose]

    secrets: SecretClient | None = None
    if settings.gateway_key_vault_url and settings.gateway_subscription_key is None:
        secrets = SecretClient(vault_url=settings.gateway_key_vault_url, credential=credential)
        closers.append(secrets.close)

    if settings.conversation_store == "cosmos":
        assert settings.cosmos_endpoint is not None  # checked by Settings
        store: ConversationStore = CosmosConversationStore(
            settings.cosmos_endpoint, credential, settings.cosmos_database, settings.cosmos_container
        )
    else:
        store = InMemoryConversationStore()
    closers.append(store.close)

    return Services(
        settings=settings,
        tokens=TokenValidator(settings),
        gateway_tokens=GatewayTokenProvider(settings, client_assertion=ManagedIdentityAssertion(sync_credential(settings))),
        gateway_keys=GatewayKeyProvider(settings, secrets),
        catalogue=AgentCatalogue(settings, http, credential),
        a2a=A2AClient(http, version=settings.a2a_version, timeout=settings.agent_request_timeout_seconds),
        conversations=store,
        closers=closers,
    )
