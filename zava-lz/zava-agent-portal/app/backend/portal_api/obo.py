"""On-behalf-of tokens for the AI gateway (portal ADR-0006, ADR-0104).

The user's portal token is exchanged for a token with the gateway's audience (api://<app-aigw-<env> client
ID>). The user's gateway app roles (Agent.Invoke, assigned by identity/assignments) are in its roles claim.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import msal
from starlette.concurrency import run_in_threadpool

from .auth import User, unverified_roles
from .settings import Settings

# Entra answers that mean the user must sign in again or consent; anything else is a server-side problem.
_INTERACTION_ERRORS = {"invalid_grant", "interaction_required", "consent_required", "login_required"}


class OboError(Exception):
    def __init__(self, message: str, *, interaction_required: bool) -> None:
        super().__init__(message)
        self.interaction_required = interaction_required


@dataclass(frozen=True)
class GatewayToken:
    access_token: str
    roles: tuple[str, ...]


class OboClient(Protocol):
    def acquire_token_on_behalf_of(self, user_assertion: str, scopes: list[str], **kwargs: Any) -> dict[str, Any]: ...


class GatewayTokenProvider:
    def __init__(
        self,
        settings: Settings,
        client_assertion: Callable[[], str] | None = None,
        client: OboClient | None = None,
    ) -> None:
        self._scopes = [settings.gateway_scope]
        if client is None and client_assertion is None:
            raise ValueError("client_assertion is required without a client")
        self._settings = settings
        self._client_assertion = client_assertion
        self._client = client
        self._lock = threading.Lock()

    def _app(self) -> OboClient:
        # Created on first use: MSAL reads Entra's OpenID configuration when the object is built, so the
        # backend starts (and its tests run) without calling Entra. One object for the process: its
        # in-memory cache keeps on-behalf-of tokens per user.
        with self._lock:
            if self._client is None:
                self._client = msal.ConfidentialClientApplication(
                    self._settings.client_id,
                    authority=self._settings.authority,
                    client_credential={"client_assertion": self._client_assertion},
                )
            return self._client

    def _acquire(self, user: User) -> GatewayToken:
        result = self._app().acquire_token_on_behalf_of(user_assertion=user.token, scopes=self._scopes)
        token = result.get("access_token")
        if token:
            return GatewayToken(access_token=token, roles=tuple(unverified_roles(token)))
        error = str(result.get("error", "unknown_error"))
        # Error descriptions can quote the request; return only the code and Entra's correlation ID.
        message = f"on-behalf-of token request failed: {error} (correlation {result.get('correlation_id', '-')})"
        raise OboError(message, interaction_required=error in _INTERACTION_ERRORS)

    async def token_for(self, user: User) -> GatewayToken:
        return await run_in_threadpool(self._acquire, user)
