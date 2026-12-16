"""Shared fakes: a signing key for user tokens, an OBO client, API Center and an A2A agent behind
httpx.MockTransport. No test touches Azure or Entra."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import jwt
import pytest
from azure.core.credentials import AccessToken
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from portal_api.a2a import A2AClient
from portal_api.auth import TokenValidator
from portal_api.catalogue import AgentCatalogue
from portal_api.conversations import InMemoryConversationStore
from portal_api.gateway_key import GatewayKeyProvider
from portal_api.main import create_app
from portal_api.obo import GatewayTokenProvider
from portal_api.services import Services
from portal_api.settings import Settings

TENANT = "11111111-1111-1111-1111-111111111111"
PORTAL_CLIENT = "22222222-2222-2222-2222-222222222222"
GATEWAY_APP_ID_URI = "api://33333333-3333-3333-3333-333333333333"
GATEWAY = "https://apim-aigw-dev-eus2-ab12.azure-api.net"
APIC_ID = (
    "/subscriptions/44444444-4444-4444-4444-444444444444/resourceGroups/rg-aigw-dev-eus2-001"
    "/providers/Microsoft.ApiCenter/services/apic-aigw-dev-eus2-ab12"
)
ARM = "https://management.azure.com"
KEY = "contract-key-for-tests"

PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
KID = "test-key"


def settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "tenant_id": TENANT,
        "client_id": PORTAL_CLIENT,
        "gateway_base_url": GATEWAY,
        "gateway_app_id_uri": GATEWAY_APP_ID_URI,
        "gateway_subscription_key": KEY,
        "api_center_resource_id": APIC_ID,
        "conversation_store": "memory",
        "agent_poll_interval_seconds": 0.0,
        "agent_wait_seconds": 0.5,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


class FakeKeys:
    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK:
        header = jwt.get_unverified_header(token)
        if header.get("kid") != KID:
            raise jwt.PyJWKClientError("unknown key")
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(PRIVATE_KEY.public_key()))
        jwk.update({"kid": KID, "alg": "RS256"})
        return jwt.PyJWK(jwk)


def user_token(oid: str = "user-1", **overrides: Any) -> str:
    now = int(time.time())
    claims: dict[str, Any] = {
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "aud": PORTAL_CLIENT,
        "tid": TENANT,
        "oid": oid,
        "scp": "access_as_user",
        "name": "Test User",
        "preferred_username": "user@example.test",
        "iat": now,
        "nbf": now,
        "exp": now + 3600,
    }
    claims.update(overrides)
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, PRIVATE_KEY, algorithm="RS256", headers={"kid": KID})


def gateway_token(roles: list[str]) -> str:
    # Shaped like an Entra access token for the gateway; signed with an unrelated secret because the
    # portal never verifies it (it can't: the token is for the gateway's audience).
    return jwt.encode({"aud": GATEWAY_APP_ID_URI, "roles": roles}, "x" * 32, algorithm="HS256")


@dataclass
class FakeOboClient:
    roles: list[str] = field(default_factory=lambda: ["Agent.Invoke"])
    error: str | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)

    def acquire_token_on_behalf_of(self, user_assertion: str, scopes: list[str], **kwargs: Any) -> dict[str, Any]:
        self.calls.append({"assertion": user_assertion, "scopes": scopes})
        if self.error:
            return {"error": self.error, "error_description": "AADSTS: details", "correlation_id": "corr-1"}
        return {"access_token": gateway_token(self.roles), "token_type": "Bearer"}


class FakeCredential:
    def __init__(self) -> None:
        self.scopes: list[str] = []

    async def get_token(self, *scopes: str, **kwargs: Any) -> AccessToken:
        self.scopes.extend(scopes)
        return AccessToken("arm-token", int(time.time()) + 3600)

    async def close(self) -> None:
        return None


def apic_api(name: str, *, kind: str = "a2a", title: str | None = None, **custom: Any) -> dict[str, Any]:
    return {
        "name": name,
        "properties": {"title": title or name.title(), "kind": kind, "summary": f"{name} summary", "customProperties": custom},
    }


@dataclass
class FakeApiCenter:
    apis: list[dict[str, Any]] = field(
        default_factory=lambda: [
            apic_api("ska-assistant-agent", title="Staff knowledge assistant"),
            apic_api("pharmacy-agent", title="Pharmacy agent", requiredRoles=["Agent.Pharmacy"]),
            apic_api("hidden-agent", Visibility=False),
            apic_api("universal-llm-api", kind="rest"),
        ]
    )
    runtime_uris: dict[str, list[str]] = field(default_factory=dict)
    status: int = 200
    requests: list[str] = field(default_factory=list)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(str(request.url))
        assert request.headers["Authorization"] == "Bearer arm-token"
        if self.status != 200:
            return httpx.Response(self.status, json={"error": {"code": "AuthorizationFailed"}})
        path = request.url.path
        base = f"{APIC_ID}/workspaces/default/apis"
        if path == base:
            return httpx.Response(200, json={"value": self.apis})
        name = path.removeprefix(base + "/").removesuffix("/deployments")
        uris = self.runtime_uris.get(name, [f"{GATEWAY}/agents/{name}"])
        return httpx.Response(
            200, json={"value": [{"name": f"{name}-deployment", "properties": {"state": "active", "server": {"runtimeUri": uris}}}]}
        )


@dataclass
class FakeAgent:
    """A2A v1.0 agent: answers SendMessage with a completed task unless told otherwise."""

    reply: str = "Here is the answer."
    state_after_send: str = "TASK_STATE_COMPLETED"
    polls_until_done: int = 0
    http_status: int = 200
    rpc_error: dict[str, Any] | None = None
    list_tasks_error: dict[str, Any] | None = None
    as_message: bool = False
    requests: list[dict[str, Any]] = field(default_factory=list)
    headers: list[httpx.Headers] = field(default_factory=list)
    tasks: dict[str, dict[str, Any]] = field(default_factory=dict)
    polls: int = 0

    def _task(self, task_id: str, context_id: str, state: str, text: str | None) -> dict[str, Any]:
        task: dict[str, Any] = {"id": task_id, "contextId": context_id, "status": {"state": state, "timestamp": "2026-11-16T10:00:00Z"}}
        if text:
            task["artifacts"] = [{"artifactId": f"a-{task_id}", "parts": [{"text": text}]}]
        return task

    def handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        self.headers.append(request.headers)
        if self.http_status != 200:
            return httpx.Response(self.http_status, json={"statusCode": self.http_status})
        method, params = body["method"], body["params"]
        if self.rpc_error:
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "error": self.rpc_error})
        if method == "SendMessage":
            message = params["message"]
            context_id = message.get("contextId") or "ctx-1"
            if self.as_message:
                reply = {"messageId": "m-agent", "role": "ROLE_AGENT", "contextId": context_id, "parts": [{"text": self.reply}]}
                return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": {"message": reply}})
            task_id = message.get("taskId") or f"task-{uuid.uuid4().hex[:6]}"
            done = self.state_after_send != "TASK_STATE_WORKING"
            task = self._task(task_id, context_id, self.state_after_send, self.reply if done else None)
            if self.state_after_send == "TASK_STATE_INPUT_REQUIRED":
                task["status"]["message"] = {"messageId": "m-q", "role": "ROLE_AGENT", "parts": [{"text": "Which ward?"}]}
                task.pop("artifacts", None)
            task["history"] = [message]
            self.tasks[task_id] = task
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": {"task": task}})
        if method == "GetTask":
            self.polls += 1
            task = self.tasks[params["id"]]
            if self.polls >= self.polls_until_done:
                task = self._task(task["id"], task["contextId"], "TASK_STATE_COMPLETED", self.reply) | {"history": task.get("history", [])}
                self.tasks[task["id"]] = task
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": task})
        if method == "ListTasks":
            if self.list_tasks_error:
                return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "error": self.list_tasks_error})
            tasks = [t for t in self.tasks.values() if t["contextId"] == params["contextId"]]
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": {"tasks": tasks, "nextPageToken": ""}})
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32601, "message": "Method not found"}})


@dataclass
class World:
    settings: Settings
    obo: FakeOboClient
    apic: FakeApiCenter
    agent: FakeAgent
    store: InMemoryConversationStore
    keys: GatewayKeyProvider
    client: TestClient

    def auth(self, oid: str = "user-1") -> dict[str, str]:
        return {"X-Portal-Authorization": f"Bearer {user_token(oid)}"}


def build_world(**setting_overrides: Any) -> tuple[Callable[[], Services], World]:
    cfg = settings(**setting_overrides)
    obo, apic, agent, store = FakeOboClient(), FakeApiCenter(), FakeAgent(), InMemoryConversationStore()

    def route(request: httpx.Request) -> httpx.Response:
        if request.url.host == "management.azure.com":
            return apic.handle(request)
        if request.url.host == httpx.URL(GATEWAY).host:
            return agent.handle(request)
        return httpx.Response(599)

    http = httpx.AsyncClient(transport=httpx.MockTransport(route))
    keys = GatewayKeyProvider(cfg)

    def factory() -> Services:
        return Services(
            settings=cfg,
            tokens=TokenValidator(cfg, keys=FakeKeys()),
            gateway_tokens=GatewayTokenProvider(cfg, client=obo),
            gateway_keys=keys,
            catalogue=AgentCatalogue(cfg, http, FakeCredential()),  # type: ignore[arg-type]
            a2a=A2AClient(http, version=cfg.a2a_version, timeout=cfg.agent_request_timeout_seconds),
            conversations=store,
            closers=[http.aclose],
        )

    world = World(cfg, obo, apic, agent, store, keys, client=None)  # type: ignore[arg-type]
    return factory, world


@pytest.fixture
def world() -> Iterator[World]:
    factory, w = build_world()
    with TestClient(create_app(factory)) as client:
        w.client = client
        yield w
