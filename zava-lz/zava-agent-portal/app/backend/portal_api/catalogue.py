"""Agent catalogue from API Center (portal ADR-0011, ADR-0103).

Agents are the APIs of kind `a2a` in the environment's API Center (`apic-aigw-<env>-eus2-<sfx>`), read
through Azure Resource Manager with the backend's managed identity (Reader on the API Center). For each
agent the portal uses:

- `title`, `summary`/`description` — shown in the agent list;
- the deployment's `server.runtimeUri` — the agent's A2A endpoint on the AI gateway. It must be on the
  gateway host, so a catalogue entry can never send the user's token or the contract key elsewhere;
- custom property `requiredRoles` (array of gateway app roles) — who sees the agent; default Agent.Invoke;
- custom property `Visibility` (the gateway's metadata schema) — `false` hides the agent.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx
from azure.core.credentials_async import AsyncTokenCredential

from .settings import Settings

API_VERSION = "2024-03-01"


class CatalogueError(Exception):
    """API Center could not be read."""


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    description: str
    endpoint: str
    required_roles: tuple[str, ...]

    def visible_to(self, roles: Iterable[str]) -> bool:
        return bool(set(self.required_roles) & set(roles))


class AgentCatalogue:
    def __init__(
        self,
        settings: Settings,
        http: httpx.AsyncClient,
        credential: AsyncTokenCredential,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._http = http
        self._credential = credential
        self._clock = clock
        self._lock = asyncio.Lock()
        self._agents: dict[str, Agent] = {}
        self._loaded_at: float | None = None
        gateway = urlsplit(settings.gateway_base_url)
        self._gateway_origin = (gateway.scheme, (gateway.hostname or "").lower(), gateway.port)
        self._kinds = {kind.lower() for kind in settings.agent_api_kinds}
        self._base = f"{settings.arm_endpoint.rstrip('/')}{settings.api_center_resource_id}/workspaces/{settings.api_center_workspace}"

    async def agents(self) -> list[Agent]:
        async with self._lock:
            fresh = self._loaded_at is not None and self._clock() - self._loaded_at < self._settings.catalogue_ttl_seconds
            if not fresh:
                self._agents = await self._load()
                self._loaded_at = self._clock()
            return sorted(self._agents.values(), key=lambda agent: agent.name.lower())

    async def visible_to(self, roles: Iterable[str]) -> list[Agent]:
        roles = set(roles)
        return [agent for agent in await self.agents() if agent.visible_to(roles)]

    async def get(self, agent_id: str) -> Agent | None:
        await self.agents()
        return self._agents.get(agent_id)

    async def _get(self, url: str) -> list[dict[str, Any]]:
        token = await self._credential.get_token(f"{self._settings.arm_endpoint.rstrip('/')}/.default")
        items: list[dict[str, Any]] = []
        next_url: str | None = url
        while next_url:
            try:
                response = await self._http.get(next_url, headers={"Authorization": f"Bearer {token.token}"})
            except httpx.HTTPError as error:
                raise CatalogueError(f"API Center request failed: {type(error).__name__}") from error
            if response.status_code != 200:
                raise CatalogueError(f"API Center returned HTTP {response.status_code}")
            body = response.json()
            items.extend(body.get("value", []))
            next_url = body.get("nextLink")
        return items

    async def _load(self) -> dict[str, Agent]:
        apis = await self._get(f"{self._base}/apis?api-version={API_VERSION}")
        agents: dict[str, Agent] = {}
        for api in apis:
            props = api.get("properties", {})
            if str(props.get("kind", "")).lower() not in self._kinds:
                continue
            custom = props.get("customProperties") or {}
            if custom.get("Visibility") is False:
                continue
            name = str(api.get("name", ""))
            endpoint = await self._endpoint(name)
            if endpoint is None:
                continue
            roles = custom.get("requiredRoles")
            if not isinstance(roles, list) or not roles:
                roles = self._settings.default_required_roles
            agents[name] = Agent(
                id=name,
                name=str(props.get("title") or name),
                description=str(props.get("summary") or props.get("description") or ""),
                endpoint=endpoint,
                required_roles=tuple(str(role) for role in roles),
            )
        return agents

    async def _endpoint(self, api_name: str) -> str | None:
        deployments = await self._get(f"{self._base}/apis/{api_name}/deployments?api-version={API_VERSION}")
        for deployment in deployments:
            props = deployment.get("properties", {})
            if str(props.get("state", "active")).lower() != "active":
                continue
            for uri in (props.get("server") or {}).get("runtimeUri") or []:
                if self.on_gateway(uri):
                    return str(uri).rstrip("/")
        return None

    def on_gateway(self, uri: str) -> bool:
        parts = urlsplit(str(uri))
        return (parts.scheme, (parts.hostname or "").lower(), parts.port) == self._gateway_origin
