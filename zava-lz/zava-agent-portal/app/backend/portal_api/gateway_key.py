"""The portal's access-contract subscription key (portal ADR-0105).

The gateway's access-contracts stack writes the key of the `portal-backend` contract into the gateway Key
Vault (`kv-aigw-<env>-eus2-<sfx>`, secret PORTAL-AGENT-KEY). The backend reads it with its managed identity
(Key Vault Secrets User, granted by the gateway) and keeps it in memory for a few minutes, so a rotated key
is picked up without a restart. No copy of the key exists in Terraform state or in the pipelines.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from typing import Protocol

from .settings import Settings


class SecretReader(Protocol):
    async def get_secret(self, name: str) -> object: ...


class GatewayKeyError(Exception):
    """The subscription key could not be read."""


class GatewayKeyProvider:
    def __init__(
        self,
        settings: Settings,
        secrets: SecretReader | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._secrets = secrets
        self._clock = clock
        self._lock = asyncio.Lock()
        self._value: str | None = None
        self._read_at = 0.0

    async def key(self) -> str:
        if self._settings.gateway_subscription_key is not None:
            return self._settings.gateway_subscription_key.get_secret_value()
        async with self._lock:
            if self._value is None or self._clock() - self._read_at >= self._settings.gateway_key_ttl_seconds:
                if self._secrets is None:
                    raise GatewayKeyError("no Key Vault client configured")
                try:
                    secret = await self._secrets.get_secret(self._settings.gateway_key_secret_name)
                except Exception as error:  # azure-core raises several types; none may leak the value
                    raise GatewayKeyError(f"Key Vault read failed: {type(error).__name__}") from error
                value = getattr(secret, "value", None)
                if not value:
                    raise GatewayKeyError("the subscription key secret is empty")
                self._value = str(value)
                self._read_at = self._clock()
            return self._value

    def invalidate(self) -> None:
        """Forget the cached key, e.g. after the gateway answered 401 (key rotated)."""
        self._value = None
