"""Gateway adapters: the managed identity token, the gateway key, and the one Azure OpenAI client both calls use.

Every model call goes to the private AI gateway (APIM) with two credentials that must belong to the same agent
(aiplz-platform ADR-053):
- a bearer token for the gateway's own Entra app (`api://app-aigw-<env>/.default`), never the Cognitive Services
  scope: APIM validates the audience and the caller's object ID (ADR-008), then calls the model with its own identity;
- the agent's gateway key (an APIM subscription key, header `api-key`), read at run time from the landing zone's Key
  Vault secret (GATEWAY_KEY_SECRET_URI) with the same managed identity. The key is never in the environment, a log,
  an exception or a trace; after a 401 subscription_key_invalid (the key was rotated) it is read again, once.

One `AsyncAzureOpenAI` client serves embeddings and Agent Framework's chat client (`async_client=`): its token provider
is our callable, so the scope is ours by construction, and its HTTP client adds the key (ADR-042, amended for ADR-053).

The credential is the synchronous `azure.identity.ManagedIdentityCredential`: the `azure.identity.aio` variant needs
aiohttp, a second HTTP stack in the image for one call an hour. Token refreshes run in a worker thread, so the event
loop never blocks on them.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable, Sequence
from typing import TYPE_CHECKING, Any

import httpx2
import openai
from agent_framework.openai import OpenAIChatCompletionClient
from azure.core.exceptions import ClientAuthenticationError
from azure.identity import ManagedIdentityCredential, get_bearer_token_provider

from staff_assistant.config import Settings, scope_for

if TYPE_CHECKING:
    from azure.core.credentials import TokenCredential

TokenProvider = Callable[[], Awaitable[str]]

# The SDK retries 429 and 5xx twice with back-off; more would only hide a token limit from the caller.
SDK_MAX_RETRIES = 2
REQUEST_TIMEOUT_SECONDS = 30.0

# The gateway key (ADR-053): APIM reads it from this header; Key Vault's data plane serves the secret.
GATEWAY_KEY_HEADER = "api-key"
KEY_VAULT_AUDIENCE = "https://vault.azure.net"
KEY_VAULT_API_VERSION = "7.4"
KEY_VAULT_TIMEOUT_SECONDS = 10.0
# A rejected key is read again at most this often, so a wrong key costs one Key Vault read, not one per request.
KEY_REREAD_MIN_SECONDS = 10.0


def create_credential(client_id: str) -> ManagedIdentityCredential:
    """The app's user-assigned identity (selected by client ID: the job carries two identities). Closed on shutdown."""
    return ManagedIdentityCredential(client_id=client_id)


def build_token_provider(credential: TokenCredential, audience: str) -> TokenProvider:
    """An async callable returning a bearer token for the gateway audience (cached and refreshed by azure-identity)."""
    sync_provider = get_bearer_token_provider(credential, scope_for(audience))

    async def provider() -> str:
        return await asyncio.to_thread(sync_provider)

    return provider


class GatewayError(Exception):
    """A gateway call failed. status is None when the gateway could not be reached at all.

    Carries only the status, the gateway's error code and Retry-After: never a prompt, an answer or a token.
    """

    def __init__(self, status: int | None, code: str, retry_after: str | None = None) -> None:
        super().__init__(f"gateway call failed: status={status} code={code}")
        self.status = status
        self.code = code
        self.retry_after = retry_after


def _uniform_code(body: Any) -> str | None:
    # The gateway answers every refusal with the uniform body {"error": {"code": ..., "message": ...}} (policy 8).
    if isinstance(body, dict):
        inner = body.get("error", body)
        if isinstance(inner, dict) and isinstance(inner.get("code"), str):
            return inner["code"]
    return None


def _error_code(error: openai.APIStatusError) -> str:
    return _uniform_code(error.body) or f"http_{error.status_code}"


def _causes(error: BaseException) -> list[BaseException]:
    chain: list[BaseException] = []
    current: BaseException | None = error
    while current is not None and all(current is not seen for seen in chain):
        chain.append(current)
        current = getattr(current, "inner_exception", None) or current.__cause__
    return chain


def gateway_error_from(error: BaseException) -> GatewayError:
    """Map an openai or Agent Framework exception (which wraps the openai one) to a GatewayError.

    A GatewayError anywhere in the chain wins: the SDK wraps what its HTTP client raises (the key read) in an
    APIConnectionError.
    """
    chain = _causes(error)
    for current in chain:
        if isinstance(current, GatewayError):
            return current
    for current in chain:
        if isinstance(current, openai.APIStatusError):
            return GatewayError(
                status=current.status_code,
                code=_error_code(current),
                retry_after=current.response.headers.get("retry-after"),
            )
        if isinstance(current, openai.APIConnectionError):  # includes APITimeoutError
            return GatewayError(status=None, code="gateway_unreachable")
        if isinstance(current, ClientAuthenticationError):  # the managed identity endpoint gave no token
            return GatewayError(status=None, code="token_unavailable")
        if isinstance(current, httpx2.TransportError):  # raised below the SDK
            return GatewayError(status=None, code="gateway_unreachable")
    return GatewayError(status=None, code="gateway_error")


class GatewayKey:
    """The agent's gateway key, read from its Key Vault secret with the agent's identity and kept in memory only.

    The first call reads the secret (the latest version: the onboarding state writes a new one at every rotation);
    `refresh` reads it again after the gateway rejected the key. The value is never in a repr, a log or an exception.
    """

    def __init__(
        self,
        secret_uri: str,
        token_provider: TokenProvider,
        http_client: httpx2.AsyncClient,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._secret_uri = secret_uri
        self._token_provider = token_provider
        self._http = http_client
        self._clock = clock
        self._value: str | None = None
        self._quiet_until = float("-inf")  # after a re-read that found nothing newer
        self._lock = asyncio.Lock()

    def __repr__(self) -> str:
        return f"GatewayKey({self._secret_uri})"

    async def get(self) -> str:
        if self._value is None:
            async with self._lock:
                if self._value is None:
                    self._value = await self._read()
        return self._value

    async def refresh(self, rejected: str) -> str:
        """Read the secret again after the gateway rejected `rejected`, unless another call already has.

        When the vault still holds the rejected key, further re-reads wait KEY_REREAD_MIN_SECONDS.
        """
        async with self._lock:
            if self._value is not None and self._value != rejected:
                return self._value
            if self._clock() < self._quiet_until:
                return rejected
            self._value = await self._read()
            if self._value == rejected:
                self._quiet_until = self._clock() + KEY_REREAD_MIN_SECONDS
            return self._value

    async def _read(self) -> str:
        try:
            token = await self._token_provider()
        except ClientAuthenticationError:
            raise GatewayError(status=None, code="token_unavailable") from None
        try:
            response = await self._http.get(
                self._secret_uri,
                params={"api-version": KEY_VAULT_API_VERSION},
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx2.TransportError:
            raise GatewayError(status=None, code="gateway_key_unreachable") from None
        if response.status_code != 200:  # 403: this identity may not read the secret; 404: not onboarded yet
            raise GatewayError(status=None, code=f"gateway_key_unavailable_{response.status_code}")
        try:
            value = response.json().get("value")
        except (ValueError, AttributeError):
            value = None
        if not isinstance(value, str) or not value:
            raise GatewayError(status=None, code="gateway_key_unavailable")
        return value


class GatewayKeyTransport(httpx2.AsyncBaseTransport):
    """Adds the gateway key to every gateway request; after a 401 subscription_key_invalid, reads it again and retries.

    APIM refuses a rotated key with 401 subscription_key_invalid (aiplz-gateway-config aiplz-errors); the retry sends
    the same request once with the key read again, so a rotation costs one refused call, not an outage.
    """

    def __init__(self, key: GatewayKey, inner: httpx2.AsyncBaseTransport) -> None:
        self._key = key
        self._inner = inner

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        key = await self._key.get()
        request.headers[GATEWAY_KEY_HEADER] = key
        response = await self._inner.handle_async_request(request)
        if response.status_code != 401:
            return response
        body = await response.aread()
        await response.aclose()
        try:
            code = _uniform_code(json.loads(body))
        except ValueError:
            code = None
        if code == "subscription_key_invalid":
            fresh = await self._key.refresh(key)
            if fresh != key:
                request.headers[GATEWAY_KEY_HEADER] = fresh
                return await self._inner.handle_async_request(request)
        # The body was read here: hand it on decoded, without the headers that described the encoded stream.
        headers = [
            (name, value)
            for name, value in response.headers.multi_items()
            if name.lower() not in ("content-encoding", "content-length", "transfer-encoding")
        ]
        return httpx2.Response(response.status_code, headers=headers, content=body, extensions=response.extensions)

    async def aclose(self) -> None:
        await self._inner.aclose()


def build_gateway_client(
    settings: Settings,
    token_provider: TokenProvider,
    gateway_key: GatewayKey,
    *,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> openai.AsyncAzureOpenAI:
    """The classic Azure OpenAI client for both calls: <gateway>/openai/deployments/<deployment>/..., token and key.

    `transport` replaces the network (tests); the key layer is always in front of it.
    """
    http_client = openai.DefaultAsyncHttpxClient(
        transport=GatewayKeyTransport(gateway_key, transport or httpx2.AsyncHTTPTransport())
    )
    return openai.AsyncAzureOpenAI(
        azure_endpoint=settings.azure_endpoint,
        api_version=settings.openai_api_version,
        azure_ad_token_provider=token_provider,
        max_retries=SDK_MAX_RETRIES,
        timeout=REQUEST_TIMEOUT_SECONDS,
        http_client=http_client,
    )


def build_chat_client(settings: Settings, client: openai.AsyncAzureOpenAI) -> OpenAIChatCompletionClient:
    """Agent Framework chat client on the Chat Completions API (the operations the gateway's API exposes).

    `async_client=` is the injection ADR-042 kept in reserve: the client's token provider is our callable for the
    gateway audience, and its HTTP client carries the gateway key.
    """
    return OpenAIChatCompletionClient(model=settings.chat_deployment, async_client=client)


class GatewayEmbedder:
    """Embeds texts through the gateway (port: staff_assistant.service.Embedder)."""

    def __init__(self, client: openai.AsyncAzureOpenAI, deployment: str) -> None:
        self._client = client
        self._deployment = deployment

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        try:
            response = await self._client.embeddings.create(model=self._deployment, input=list(texts))
        except (openai.OpenAIError, ClientAuthenticationError, httpx2.TransportError) as error:
            raise gateway_error_from(error) from error
        ordered = sorted(response.data, key=lambda item: item.index)
        if len(ordered) != len(texts):
            raise GatewayError(status=200, code="embedding_count_mismatch")
        return [list(item.embedding) for item in ordered]

    async def close(self) -> None:
        await self._client.close()
