"""Ports and their real adapters: managed identity tokens and DNS. HTTP goes through an injected httpx.Client."""

from __future__ import annotations

import socket
from typing import Protocol


class TokenSource(Protocol):
    def token(self, client_id: str, scope: str) -> str: ...


class Resolver(Protocol):
    def resolve(self, host: str) -> list[str]: ...


class ManagedIdentityTokenSource:
    """Tokens from the job's user-assigned identities (the job carries the app identity and the probe identity)."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], str] = {}

    def token(self, client_id: str, scope: str) -> str:
        key = (client_id, scope)
        if key not in self._cache:
            from azure.identity import ManagedIdentityCredential  # imported lazily: unit tests never need it

            with ManagedIdentityCredential(client_id=client_id) as credential:
                self._cache[key] = credential.get_token(scope).token
        return self._cache[key]


class SocketResolver:
    """The VNet's resolver (Azure DNS 168.63.129.16 plus the private DNS zones linked to the app VNet)."""

    def resolve(self, host: str) -> list[str]:
        try:
            answers = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        except socket.gaierror:
            return []
        addresses: list[str] = []
        for *_, sockaddr in answers:
            address = str(sockaddr[0])
            if address not in addresses:
                addresses.append(address)
        return addresses
