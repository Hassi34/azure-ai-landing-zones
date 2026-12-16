"""Validation of the signed-in user's Entra access token (portal ADR-0101, ADR-0005).

The SPA requests a v2 access token for app-portal-<env>'s `access_as_user` scope. Only users assigned to the
portal's enterprise application (Agent-Portal-Users members, platform ADR-0107) can get one, because the
service principal requires assignment. The backend checks signature, issuer, audience, tenant, expiry and
scope itself, so it never relies on the ingress alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import jwt
from starlette.concurrency import run_in_threadpool

from .settings import Settings


class AuthError(Exception):
    """The request carries no usable user token (HTTP 401)."""


@dataclass(frozen=True)
class User:
    object_id: str
    tenant_id: str
    name: str
    username: str
    token: str  # the user's access token: the on-behalf-of assertion (never logged)


class SigningKeySource(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK: ...


class TokenValidator:
    def __init__(self, settings: Settings, keys: SigningKeySource | None = None) -> None:
        self._settings = settings
        # PyJWKClient caches the key set and refetches it when a token names an unknown key.
        self._keys = keys or jwt.PyJWKClient(settings.jwks_uri, cache_keys=True, lifespan=3600, timeout=10)

    def _validate(self, token: str) -> User:
        try:
            signing_key = self._keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                key=signing_key.key,
                algorithms=["RS256"],
                audience=self._settings.audiences,
                issuer=self._settings.issuer,
                leeway=self._settings.clock_skew_seconds,
                options={"require": ["exp", "iat", "iss", "aud", "oid", "tid"]},
            )
        except jwt.PyJWTError as error:
            raise AuthError(f"invalid token: {type(error).__name__}") from error

        if claims.get("tid") != self._settings.tenant_id:
            raise AuthError("token from another tenant")
        scopes = str(claims.get("scp", "")).split()
        if self._settings.api_scope not in scopes:
            raise AuthError("token lacks the portal scope")

        return User(
            object_id=str(claims["oid"]),
            tenant_id=str(claims["tid"]),
            name=str(claims.get("name", "")),
            username=str(claims.get("preferred_username", "")),
            token=token,
        )

    async def validate(self, token: str) -> User:
        # Fetching the key set is blocking I/O; keep it off the event loop.
        return await run_in_threadpool(self._validate, token)


def bearer_token(header_value: str | None) -> str:
    if not header_value:
        raise AuthError("missing token")
    scheme, _, token = header_value.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthError("expected a bearer token")
    return token.strip()


def unverified_roles(access_token: str) -> list[str]:
    """App roles in a token Entra just issued to this backend (the on-behalf-of token for the gateway).

    The token is for the gateway's audience, so the backend can't and doesn't verify it; it reads the roles
    claim only to decide which agents to show (portal ADR-0103). The gateway enforces the roles itself.
    """
    claims = jwt.decode(access_token, options={"verify_signature": False})
    roles = claims.get("roles", [])
    return [str(role) for role in roles] if isinstance(roles, list) else []
