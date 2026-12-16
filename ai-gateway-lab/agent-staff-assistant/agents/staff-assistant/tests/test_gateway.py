"""Gateway adapters, including the verified Agent Framework call pattern (ADR-042), against a mock transport."""

from __future__ import annotations

import json
from typing import Any

import httpx2
import openai
import pytest
from agent_framework.exceptions import ChatClientException
from azure.core.credentials import AccessToken
from azure.identity import CredentialUnavailableError

from fakes import APP_CLIENT_ID, GATEWAY_KEY, KEY_SECRET_URI, KEY_VAULT_HOST, ROTATED_GATEWAY_KEY
from staff_assistant.agent import PolicyAgent
from staff_assistant.config import Settings, load_settings
from staff_assistant.gateway import (
    KEY_REREAD_MIN_SECONDS,
    GatewayEmbedder,
    GatewayError,
    GatewayKey,
    build_chat_client,
    build_gateway_client,
    build_token_provider,
    gateway_error_from,
)
from staff_assistant.knowledge import Snippet
from staff_assistant.retrieval import ScoredSnippet

GATEWAY = "https://apim-aiplz-dev-eus2-abcde.azure-api.net"


class FakeCredential:
    """Records the scopes it is asked for; returns a token that names them (a TokenCredential, like the real one)."""

    def __init__(self) -> None:
        self.scopes: list[tuple[str, ...]] = []

    def get_token(self, *scopes: str, **_: Any) -> AccessToken:
        self.scopes.append(scopes)
        return AccessToken(f"token-for:{' '.join(scopes)}", 4_102_444_800)  # expires in 2100

    def close(self) -> None:
        return None


async def static_token() -> str:
    return "gateway-token"


@pytest.fixture
def settings(app_env: dict[str, str]) -> Settings:
    return load_settings(app_env)


def _json(status: int, body: dict[str, Any], headers: dict[str, str] | None = None) -> httpx2.Response:
    return httpx2.Response(status, json=body, headers=headers)


# ------------------------------------------------------------------------------------------------ token provider
async def test_token_provider_asks_for_the_gateway_audience_not_cognitive_services() -> None:
    credential = FakeCredential()
    provider = build_token_provider(credential, "api://app-aigw-dev")
    token = await provider()
    assert credential.scopes == [("api://app-aigw-dev/.default",)]
    assert token == "token-for:api://app-aigw-dev/.default"
    assert "cognitiveservices" not in token
    await provider()
    assert len(credential.scopes) == 1  # cached until it nears expiry


async def test_token_provider_accepts_a_client_id_audience() -> None:
    credential = FakeCredential()
    await build_token_provider(credential, APP_CLIENT_ID)()
    assert credential.scopes == [(f"{APP_CLIENT_ID}/.default",)]


# ------------------------------------------------------------------------------------------------ error mapping
def _status_error(status: int, body: object, headers: dict[str, str] | None = None) -> openai.APIStatusError:
    request = httpx2.Request("POST", f"{GATEWAY}/openai/deployments/gpt-5-mini/chat/completions")
    response = httpx2.Response(status, headers=headers, request=request)
    error_class = {429: openai.RateLimitError, 403: openai.PermissionDeniedError}.get(status, openai.APIStatusError)
    return error_class("refused", response=response, body=body)


def test_token_limit_maps_to_429_with_retry_after() -> None:
    error = gateway_error_from(_status_error(429, {"error": {"code": "token_limit"}}, {"retry-after": "38"}))
    assert (error.status, error.code, error.retry_after) == (429, "token_limit", "38")


def test_agent_framework_wrapping_is_unwrapped() -> None:
    inner = _status_error(403, {"error": {"code": "caller_not_onboarded", "message": "no"}})
    try:
        raise ChatClientException("service failed", inner_exception=inner, log_level=None) from inner
    except ChatClientException as wrapped:
        error = gateway_error_from(wrapped)
    assert (error.status, error.code) == (403, "caller_not_onboarded")


def test_body_without_a_code_falls_back_to_the_status() -> None:
    assert gateway_error_from(_status_error(500, "upstream exploded")).code == "http_500"


def test_connection_failures_and_unknown_errors() -> None:
    request = httpx2.Request("POST", GATEWAY)
    assert gateway_error_from(openai.APIConnectionError(request=request)).code == "gateway_unreachable"
    assert gateway_error_from(openai.APITimeoutError(request=request)).status is None
    assert gateway_error_from(RuntimeError("boom")).code == "gateway_error"
    assert gateway_error_from(CredentialUnavailableError("no IMDS")).code == "token_unavailable"


# ------------------------------------------------------------------------------------------------ the gateway key
class FakeVault:
    """The landing zone's Key Vault: serves the secret's latest value (the next one after each rotation)."""

    def __init__(self, *values: str, status: int = 200) -> None:
        self.values = list(values) or [GATEWAY_KEY]
        self.status = status
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.status != 200:
            return _json(self.status, {"error": {"code": "Forbidden", "message": "no access"}})
        value = self.values[min(len(self.requests), len(self.values)) - 1]
        return _json(200, {"value": value, "id": f"{KEY_SECRET_URI}/0123456789abcdef", "attributes": {}})


async def vault_token() -> str:
    return "vault-token"


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def gateway_key(vault: FakeVault, clock: Clock | None = None) -> GatewayKey:
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(vault))
    return GatewayKey(KEY_SECRET_URI, vault_token, http, clock=clock or Clock())


def gateway(handler: Any, settings: Settings, key: GatewayKey, token: Any = static_token) -> Any:
    return build_gateway_client(settings, token, key, transport=httpx2.MockTransport(handler))


def embedding_answer(request: httpx2.Request) -> httpx2.Response:
    inputs = json.loads(request.content)["input"]
    data = [{"object": "embedding", "index": i, "embedding": [float(i), 1.0]} for i in reversed(range(len(inputs)))]
    return _json(200, {"object": "list", "data": data, "model": "x", "usage": {"prompt_tokens": 4, "total_tokens": 4}})


async def test_the_key_is_read_from_key_vault_with_the_agents_identity_once() -> None:
    vault = FakeVault()
    key = gateway_key(vault)
    assert await key.get() == GATEWAY_KEY
    assert await key.get() == GATEWAY_KEY
    [request] = vault.requests  # cached: one read
    assert request.method == "GET"
    assert request.url.host == KEY_VAULT_HOST
    assert request.url.path == "/secrets/aiplz-gateway-key-staff-assistant"  # no version: the latest
    assert request.url.params["api-version"] == "7.4"
    assert request.headers["authorization"] == "Bearer vault-token"
    assert "api-key" not in request.headers
    assert GATEWAY_KEY not in repr(key)


@pytest.mark.parametrize(
    ("status", "code"), [(403, "gateway_key_unavailable_403"), (404, "gateway_key_unavailable_404")]
)
async def test_a_key_vault_refusal_is_a_gateway_error_without_the_value(status: int, code: str) -> None:
    with pytest.raises(GatewayError) as caught:
        await gateway_key(FakeVault(status=status)).get()
    assert (caught.value.status, caught.value.code) == (None, code)


async def test_an_unreachable_key_vault_is_a_gateway_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no route", request=request)

    key = GatewayKey(KEY_SECRET_URI, vault_token, httpx2.AsyncClient(transport=httpx2.MockTransport(handler)))
    with pytest.raises(GatewayError) as caught:
        await key.get()
    assert caught.value.code == "gateway_key_unreachable"


async def test_a_secret_without_a_value_is_refused() -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return _json(200, {"id": KEY_SECRET_URI})

    key = GatewayKey(KEY_SECRET_URI, vault_token, httpx2.AsyncClient(transport=httpx2.MockTransport(handler)))
    with pytest.raises(GatewayError) as caught:
        await key.get()
    assert caught.value.code == "gateway_key_unavailable"


# ------------------------------------------------------------------------------------------------ embeddings
async def test_embedder_calls_the_classic_deployment_path_with_the_token_and_the_key(settings: Settings) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return embedding_answer(request)

    embedder = GatewayEmbedder(gateway(handler, settings, gateway_key(FakeVault())), settings.embedding_deployment)
    vectors = await embedder.embed(["a", "b", "c"])
    await embedder.close()

    assert vectors == [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]]  # re-ordered by index
    [request] = seen
    assert request.url.path == "/openai/deployments/text-embedding-3-small/embeddings"
    assert request.url.params["api-version"] == "2024-10-21"
    assert request.headers["authorization"] == "Bearer gateway-token"  # never the Key Vault token
    assert request.headers["api-key"] == GATEWAY_KEY
    assert "api-key" not in request.url.params  # a header, never the query string (which may be logged)


async def test_embedder_maps_a_gateway_refusal(settings: Settings) -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return _json(403, {"error": {"code": "caller_not_onboarded", "message": "not allowed"}})

    with pytest.raises(GatewayError) as caught:
        await GatewayEmbedder(gateway(handler, settings, gateway_key(FakeVault())), "e").embed(["a"])
    assert (caught.value.status, caught.value.code) == (403, "caller_not_onboarded")


# ------------------------------------------------------------------------------------------------ rotation
def rotating_gateway(seen: list[str]) -> Any:
    """The gateway after a rotation: only the new key opens it; the old one gets 401 subscription_key_invalid."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("api-key", ""))
        if request.headers.get("api-key") != ROTATED_GATEWAY_KEY:
            return _json(401, {"error": {"code": "subscription_key_invalid", "message": "read it again"}})
        return embedding_answer(request)

    return handler


async def test_a_rotated_key_is_read_again_and_the_call_retried_once(settings: Settings) -> None:
    vault, sent = FakeVault(GATEWAY_KEY, ROTATED_GATEWAY_KEY), []
    embedder = GatewayEmbedder(gateway(rotating_gateway(sent), settings, gateway_key(vault)), "e")
    assert await embedder.embed(["a"]) == [[0.0, 1.0]]
    assert sent == [GATEWAY_KEY, ROTATED_GATEWAY_KEY]
    assert len(vault.requests) == 2
    assert await embedder.embed(["b"]) == [[0.0, 1.0]]  # the new key is kept
    assert sent[-1] == ROTATED_GATEWAY_KEY
    assert len(vault.requests) == 2


async def test_a_key_the_vault_still_holds_is_refused_with_its_code_and_read_again_only_later(
    settings: Settings,
) -> None:
    clock, vault, sent = Clock(), FakeVault(GATEWAY_KEY), []
    embedder = GatewayEmbedder(gateway(rotating_gateway(sent), settings, gateway_key(vault, clock)), "e")
    with pytest.raises(GatewayError) as caught:
        await embedder.embed(["a"])
    assert (caught.value.status, caught.value.code) == (401, "subscription_key_invalid")  # the decoded body
    assert len(vault.requests) == 2  # read once more: the vault had nothing newer
    with pytest.raises(GatewayError):
        await embedder.embed(["a"])
    assert len(vault.requests) == 2  # not again within KEY_REREAD_MIN_SECONDS
    clock.now += KEY_REREAD_MIN_SECONDS
    with pytest.raises(GatewayError):
        await embedder.embed(["a"])
    assert len(vault.requests) == 3
    assert GATEWAY_KEY not in str(caught.value)
    assert GATEWAY_KEY not in repr(caught.value)


@pytest.mark.parametrize("code", ["unauthorized", "subscription_key_missing", "subscription_mismatch"])
async def test_other_refusals_do_not_read_the_key_again(settings: Settings, code: str) -> None:
    vault = FakeVault()
    status = 403 if code == "subscription_mismatch" else 401

    def handler(_: httpx2.Request) -> httpx2.Response:
        return _json(status, {"error": {"code": code, "message": code}})

    with pytest.raises(GatewayError) as caught:
        await GatewayEmbedder(gateway(handler, settings, gateway_key(vault)), "e").embed(["a"])
    assert (caught.value.status, caught.value.code) == (status, code)
    assert len(vault.requests) == 1


async def test_a_key_vault_failure_surfaces_through_the_sdk_as_its_own_code(settings: Settings) -> None:
    calls: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return embedding_answer(request)

    with pytest.raises(GatewayError) as caught:
        await GatewayEmbedder(gateway(handler, settings, gateway_key(FakeVault(status=403))), "e").embed(["a"])
    assert caught.value.code == "gateway_key_unavailable_403"
    assert calls == []  # nothing reached the gateway without a key


# ------------------------------------------------------------------------------------------------ Agent Framework
CHAT_COMPLETION = {
    "id": "chatcmpl-1",
    "object": "chat.completion",
    "created": 1_764_000_000,
    "model": "gpt-5-mini",
    "choices": [
        {
            "index": 0,
            "finish_reason": "stop",
            "message": {"role": "assistant", "content": "Book it in the self-service portal [LEAVE-01]."},
        }
    ],
    "usage": {"prompt_tokens": 120, "completion_tokens": 12, "total_tokens": 132},
}


async def test_agent_framework_call_pattern(settings: Settings) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return _json(200, CHAT_COMPLETION)

    credential = FakeCredential()
    client = gateway(
        handler, settings, gateway_key(FakeVault()), build_token_provider(credential, "api://app-aigw-dev")
    )
    agent = PolicyAgent(build_chat_client(settings, client), max_completion_tokens=800)
    snippet = Snippet(id="LEAVE-01", category="leave", title="Requesting annual leave", text="Use the portal.")

    text = await agent.answer("How do I book leave?", [ScoredSnippet(snippet, 0.9)])

    assert text == "Book it in the self-service portal [LEAVE-01]."
    [request] = seen
    assert request.method == "POST"
    assert str(request.url).startswith(f"{GATEWAY}/openai/deployments/gpt-5-mini/chat/completions")
    assert request.url.params["api-version"] == "2024-10-21"
    # Our client's token provider: the token is for the gateway audience, never Cognitive Services.
    assert request.headers["authorization"] == "Bearer token-for:api://app-aigw-dev/.default"
    assert credential.scopes == [("api://app-aigw-dev/.default",)]
    assert request.headers["api-key"] == GATEWAY_KEY
    body = json.loads(request.content)
    assert body["max_completion_tokens"] == 800
    assert "max_tokens" not in body
    assert "tools" not in body
    contents = " ".join(str(message.get("content")) for message in body["messages"])
    assert "Answer only from the policy snippets" in contents  # the instructions
    assert "[LEAVE-01] Requesting annual leave: Use the portal." in contents
    assert "<question>How do I book leave?</question>" in contents
    await client.close()


async def test_agent_maps_gateway_refusals(settings: Settings) -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return _json(403, {"error": {"code": "content_blocked", "message": "blocked"}})

    client = gateway(handler, settings, gateway_key(FakeVault()))
    agent = PolicyAgent(build_chat_client(settings, client), max_completion_tokens=800)
    with pytest.raises(GatewayError) as caught:
        await agent.answer("question", [])
    assert (caught.value.status, caught.value.code) == (403, "content_blocked")


async def test_agent_gets_the_rotated_key_too(settings: Settings) -> None:
    sent: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.headers.get("api-key", ""))
        if request.headers.get("api-key") != ROTATED_GATEWAY_KEY:
            return _json(401, {"error": {"code": "subscription_key_invalid", "message": "read it again"}})
        return _json(200, CHAT_COMPLETION)

    client = gateway(handler, settings, gateway_key(FakeVault(GATEWAY_KEY, ROTATED_GATEWAY_KEY)))
    text = await PolicyAgent(build_chat_client(settings, client), max_completion_tokens=800).answer("q", [])
    assert text.startswith("Book it")
    assert sent == [GATEWAY_KEY, ROTATED_GATEWAY_KEY]
