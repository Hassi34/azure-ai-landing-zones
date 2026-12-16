"""Unit tests of settings, token validation, OBO, the catalogue, the key provider and A2A parsing."""

from __future__ import annotations

import time
from typing import Any

import anyio
import httpx
import jwt
import pytest
from pydantic import ValidationError

from portal_api.a2a import A2AClient, A2AError, CallerCredentials, parse_send_result, parse_task
from portal_api.auth import AuthError, TokenValidator, bearer_token, unverified_roles
from portal_api.catalogue import AgentCatalogue, CatalogueError
from portal_api.credentials import TOKEN_EXCHANGE_SCOPE, ManagedIdentityAssertion
from portal_api.gateway_key import GatewayKeyError, GatewayKeyProvider
from portal_api.obo import GatewayTokenProvider, OboError

from .conftest import (
    APIC_ID,
    GATEWAY,
    PORTAL_CLIENT,
    TENANT,
    FakeApiCenter,
    FakeCredential,
    FakeKeys,
    FakeOboClient,
    apic_api,
    settings,
    user_token,
)

# --- settings -----------------------------------------------------------------------------------------


def test_settings_read_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PORTAL_TENANT_ID", TENANT)
    monkeypatch.setenv("PORTAL_CLIENT_ID", PORTAL_CLIENT)
    monkeypatch.setenv("PORTAL_GATEWAY_BASE_URL", GATEWAY + "/")
    monkeypatch.setenv("PORTAL_GATEWAY_APP_ID_URI", "api://gw")
    monkeypatch.setenv("PORTAL_GATEWAY_KEY_VAULT_URL", "https://kv-aigw-dev-eus2-ab12.vault.azure.net/")
    monkeypatch.setenv("PORTAL_API_CENTER_RESOURCE_ID", APIC_ID)
    monkeypatch.setenv("PORTAL_COSMOS_ENDPOINT", "https://cosmos-portal-dev-eus2-cd34.documents.azure.com:443/")
    monkeypatch.setenv("PORTAL_AGENT_API_KINDS", "a2a, agent")
    monkeypatch.setenv("AZURE_CLIENT_ID", "mi-client")
    monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "InstrumentationKey=x")
    from portal_api.settings import Settings

    s = Settings()  # type: ignore[call-arg]
    assert s.gateway_base_url == GATEWAY
    assert s.agent_api_kinds == ["a2a", "agent"]
    assert s.managed_identity_client_id == "mi-client"
    assert s.applicationinsights_connection_string == "InstrumentationKey=x"
    assert s.conversation_store == "cosmos"
    assert s.gateway_scope == "api://gw/.default"
    assert s.issuer == f"https://login.microsoftonline.com/{TENANT}/v2.0"
    assert s.audiences == [PORTAL_CLIENT, f"api://{PORTAL_CLIENT}"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"gateway_base_url": "http://apim.example.test"},
        {"api_center_resource_id": "/subscriptions/x/resourceGroups/y"},
        {"conversation_store": "cosmos", "cosmos_endpoint": None},
        {"gateway_subscription_key": None, "gateway_key_vault_url": None},
        {"agent_wait_seconds": 50.0},
    ],
)
def test_settings_reject_unsafe_or_incomplete_values(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        settings(**overrides)


# --- user tokens --------------------------------------------------------------------------------------


def validator() -> TokenValidator:
    return TokenValidator(settings(), keys=FakeKeys())


def test_a_valid_token_yields_the_user() -> None:
    user = validator()._validate(user_token("abc"))
    assert (user.object_id, user.tenant_id, user.name) == ("abc", TENANT, "Test User")


def test_the_api_uri_audience_is_accepted() -> None:
    assert validator()._validate(user_token(aud=f"api://{PORTAL_CLIENT}")).object_id == "user-1"


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "api://someone-else"},
        {"iss": "https://login.microsoftonline.com/other/v2.0"},
        {"tid": "99999999-9999-9999-9999-999999999999"},
        {"scp": "User.Read"},
        {"exp": int(time.time()) - 3600},
        {"oid": None},
    ],
)
def test_invalid_tokens_are_rejected(claims: dict[str, Any]) -> None:
    with pytest.raises(AuthError):
        validator()._validate(user_token(**claims))


def test_a_token_signed_by_an_unknown_key_is_rejected() -> None:
    forged = jwt.encode({"oid": "x"}, "secret-secret-secret-secret-1234", algorithm="HS256", headers={"kid": "test-key"})
    with pytest.raises(AuthError):
        validator()._validate(forged)


@pytest.mark.parametrize("header", [None, "", "Basic abc", "Bearer ", "token"])
def test_bearer_header_parsing(header: str | None) -> None:
    with pytest.raises(AuthError):
        bearer_token(header)
    assert bearer_token("Bearer abc") == "abc"


def test_roles_are_read_from_the_gateway_token() -> None:
    token = jwt.encode({"roles": ["Agent.Invoke"]}, "k" * 32, algorithm="HS256")
    assert unverified_roles(token) == ["Agent.Invoke"]
    assert unverified_roles(jwt.encode({"roles": "x"}, "k" * 32, algorithm="HS256")) == []


# --- on-behalf-of -------------------------------------------------------------------------------------


def test_obo_returns_the_gateway_token_with_roles() -> None:
    client = FakeOboClient(roles=["Agent.Invoke", "MCP.Invoke"])
    provider = GatewayTokenProvider(settings(), client=client)
    user = validator()._validate(user_token())
    token = anyio.run(provider.token_for, user)
    assert token.roles == ("Agent.Invoke", "MCP.Invoke")
    assert client.calls == [{"assertion": user.token, "scopes": ["api://33333333-3333-3333-3333-333333333333/.default"]}]


@pytest.mark.parametrize(("error", "interaction"), [("invalid_grant", True), ("interaction_required", True), ("invalid_client", False)])
def test_obo_errors_say_whether_the_user_must_sign_in_again(error: str, interaction: bool) -> None:
    provider = GatewayTokenProvider(settings(), client=FakeOboClient(error=error))
    with pytest.raises(OboError) as raised:
        anyio.run(provider.token_for, validator()._validate(user_token()))
    assert raised.value.interaction_required is interaction
    assert "AADSTS" not in str(raised.value)


def test_obo_needs_an_assertion_or_a_client() -> None:
    with pytest.raises(ValueError, match="client_assertion"):
        GatewayTokenProvider(settings())


def test_managed_identity_assertion_uses_the_token_exchange_audience() -> None:
    class Credential:
        scopes: list[str] = []

        def get_token(self, *scopes: str, **kwargs: Any) -> Any:
            self.scopes.extend(scopes)
            return type("T", (), {"token": "mi-token"})()

    credential = Credential()
    assert ManagedIdentityAssertion(credential)() == "mi-token"  # type: ignore[arg-type]
    assert credential.scopes == [TOKEN_EXCHANGE_SCOPE] == ["api://AzureADTokenExchange/.default"]


# --- catalogue ----------------------------------------------------------------------------------------


def catalogue(apic: FakeApiCenter, clock: Any = time.monotonic, **overrides: Any) -> AgentCatalogue:
    http = httpx.AsyncClient(transport=httpx.MockTransport(apic.handle))
    return AgentCatalogue(settings(**overrides), http, FakeCredential(), clock=clock)  # type: ignore[arg-type]


def test_catalogue_lists_active_a2a_apis_on_the_gateway() -> None:
    apic = FakeApiCenter()
    agents = anyio.run(catalogue(apic).agents)
    assert [(a.id, a.required_roles) for a in agents] == [
        ("pharmacy-agent", ("Agent.Pharmacy",)),
        ("ska-assistant-agent", ("Agent.Invoke",)),
    ]
    assert agents[1].endpoint == f"{GATEWAY}/agents/ska-assistant-agent"
    assert all("2024-03-01" in url for url in apic.requests)


def test_catalogue_drops_agents_whose_endpoint_is_not_on_the_gateway() -> None:
    apic = FakeApiCenter(
        apis=[apic_api("rogue"), apic_api("ok")],
        runtime_uris={"rogue": ["https://evil.example.test/a2a", "http://apim-aigw-dev-eus2-ab12.azure-api.net/a2a"]},
    )
    assert [a.id for a in anyio.run(catalogue(apic).agents)] == ["ok"]


def test_catalogue_kinds_are_configurable_and_case_insensitive() -> None:
    apic = FakeApiCenter(apis=[apic_api("one", kind="A2A"), apic_api("two", kind="agent"), apic_api("three", kind="rest")])
    assert [a.id for a in anyio.run(catalogue(apic, agent_api_kinds=["a2a", "agent"]).agents)] == ["one", "two"]


def test_catalogue_is_cached_until_the_ttl_passes() -> None:
    apic, now = FakeApiCenter(apis=[apic_api("one")]), [0.0]
    cat = catalogue(apic, clock=lambda: now[0], catalogue_ttl_seconds=60)

    async def twice() -> None:
        await cat.agents()
        await cat.agents()
        now[0] = 61.0
        await cat.agents()

    anyio.run(twice)
    assert len(apic.requests) == 4  # (list + one deployment) x 2 loads


def test_catalogue_follows_next_links() -> None:
    class Paged(FakeApiCenter):
        def handle(self, request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/apis") and "page=2" not in str(request.url):
                self.requests.append(str(request.url))
                return httpx.Response(200, json={"value": [apic_api("one")], "nextLink": str(request.url) + "&page=2"})
            if "page=2" in str(request.url):
                self.requests.append(str(request.url))
                return httpx.Response(200, json={"value": [apic_api("two")]})
            return super().handle(request)

    assert [a.id for a in anyio.run(catalogue(Paged()).agents)] == ["one", "two"]


def test_catalogue_errors_are_reported() -> None:
    with pytest.raises(CatalogueError):
        anyio.run(catalogue(FakeApiCenter(status=403)).agents)


# --- gateway key --------------------------------------------------------------------------------------


class Secrets:
    def __init__(self, values: list[str | Exception]) -> None:
        self.values, self.reads = values, 0

    async def get_secret(self, name: str) -> Any:
        assert name == "PORTAL-AGENT-KEY"
        value = self.values[min(self.reads, len(self.values) - 1)]
        self.reads += 1
        if isinstance(value, Exception):
            raise value
        return type("Secret", (), {"value": value})()


def test_the_key_is_read_from_key_vault_and_cached() -> None:
    now, secrets = [0.0], Secrets(["key-1", "key-2"])
    cfg = settings(gateway_subscription_key=None, gateway_key_vault_url="https://kv.vault.azure.net/", gateway_key_ttl_seconds=600)
    provider = GatewayKeyProvider(cfg, secrets, clock=lambda: now[0])

    async def run() -> list[str]:
        values = [await provider.key(), await provider.key()]
        provider.invalidate()
        values.append(await provider.key())
        return values

    assert anyio.run(run) == ["key-1", "key-1", "key-2"]
    assert secrets.reads == 2


def test_key_vault_errors_hide_details() -> None:
    cfg = settings(gateway_subscription_key=None, gateway_key_vault_url="https://kv.vault.azure.net/")
    provider = GatewayKeyProvider(cfg, Secrets([RuntimeError("secret value leaked?")]))
    with pytest.raises(GatewayKeyError) as raised:
        anyio.run(provider.key)
    assert "leaked" not in str(raised.value)


# --- A2A ----------------------------------------------------------------------------------------------


def test_task_parsing_collects_status_message_and_artifacts() -> None:
    turn = parse_task(
        {
            "id": "t1",
            "contextId": "c1",
            "status": {"state": "TASK_STATE_COMPLETED", "message": {"messageId": "m1", "role": "ROLE_AGENT", "parts": [{"text": "Done."}]}},
            "artifacts": [{"artifactId": "a1", "parts": [{"text": "Line 1"}, {"data": {"x": 1}}, {"text": "Line 2"}]}],
        }
    )
    assert (turn.task_id, turn.context_id, turn.done, turn.pending) == ("t1", "c1", True, False)
    assert [(m.role, m.text) for m in turn.messages] == [("agent", "Done."), ("agent", "Line 1\nLine 2")]


def test_send_result_must_be_a_task_or_a_message() -> None:
    assert parse_send_result({"message": {"role": "ROLE_AGENT", "parts": [{"text": "hi"}]}}).messages[0].text == "hi"
    with pytest.raises(A2AError):
        parse_send_result({"something": {}})


def test_a2a_transport_errors_carry_a_status() -> None:
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    client = A2AClient(httpx.AsyncClient(transport=httpx.MockTransport(timeout)))
    caller = CallerCredentials(gateway_token="t", subscription_key="k")
    with pytest.raises(A2AError) as raised:
        anyio.run(lambda: client.send_message(f"{GATEWAY}/a", caller, "hi"))
    assert raised.value.status == 504

    client = A2AClient(httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, text="not json"))))
    with pytest.raises(A2AError) as raised:
        anyio.run(lambda: client.send_message(f"{GATEWAY}/a", caller, "hi"))
    assert raised.value.status == 502


# --- wiring -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("store", ["memory", "cosmos"])
def test_the_real_services_can_be_built_and_closed(store: str) -> None:
    """build_services wires the Azure SDK clients without calling Azure (catches a missing async transport)."""
    from portal_api.services import build_services

    cfg = settings(
        conversation_store=store,
        cosmos_endpoint="https://cosmos-portal-dev-eus2-cd34.documents.azure.com:443/",
        gateway_subscription_key=None,
        gateway_key_vault_url="https://kv-aigw-dev-eus2-ab12.vault.azure.net/",
        managed_identity_client_id="00000000-0000-0000-0000-0000000000bf",
    )

    async def build_and_close() -> None:
        services = build_services(cfg)
        assert services.conversations is not None
        await services.close()

    anyio.run(build_and_close)
