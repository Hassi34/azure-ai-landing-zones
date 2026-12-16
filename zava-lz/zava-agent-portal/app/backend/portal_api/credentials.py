"""Azure credentials: the backend's user-assigned managed identity everywhere (portal ADR-0104).

In Azure the container app sets AZURE_CLIENT_ID to the identity's client ID, so the managed identity is used
explicitly. Without it (a developer laptop) DefaultAzureCredential falls back to the Azure CLI sign-in.
"""

from __future__ import annotations

from azure.core.credentials import TokenCredential
from azure.core.credentials_async import AsyncTokenCredential
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential
from azure.identity.aio import ManagedIdentityCredential as AsyncManagedIdentityCredential

from .settings import Settings

# Audience of a managed identity token used as a federated credential of an app registration.
TOKEN_EXCHANGE_SCOPE = "api://AzureADTokenExchange/.default"  # noqa: S105 (an audience, not a secret)


def async_credential(settings: Settings) -> AsyncTokenCredential:
    if settings.managed_identity_client_id:
        return AsyncManagedIdentityCredential(client_id=settings.managed_identity_client_id)
    return AsyncDefaultAzureCredential(exclude_interactive_browser_credential=True)


def sync_credential(settings: Settings) -> TokenCredential:
    if settings.managed_identity_client_id:
        return ManagedIdentityCredential(client_id=settings.managed_identity_client_id)
    return DefaultAzureCredential(exclude_interactive_browser_credential=True)


class ManagedIdentityAssertion:
    """Client assertion for app-portal-<env>: a managed identity token for api://AzureADTokenExchange.

    identity/portal.tf trusts the backend identity through a federated credential, so the app needs no
    secret or certificate. MSAL calls this only when it sends a token request; azure-identity caches the
    managed identity token.
    """

    def __init__(self, credential: TokenCredential) -> None:
        self._credential = credential

    def __call__(self) -> str:
        return self._credential.get_token(TOKEN_EXCHANGE_SCOPE).token
