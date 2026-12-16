"""Smoke test configuration from the job's environment variables (set by infra/container-agents.tf)."""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit

GUID_PATTERN = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
HOST_PATTERN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
# The app's gateway key (ADR-053), the same versionless Key Vault secret as staff_assistant.config reads.
KEY_VAULT_HOST_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,22}[a-z0-9]\.vault\.azure\.net$")
SECRET_PATH_PATTERN = re.compile(r"^/secrets/[A-Za-z0-9-]{1,127}$")

REQUIRED = (
    "GATEWAY_URL",
    "GATEWAY_AUDIENCE",
    "AZURE_CLIENT_ID",
    "PROBE_CLIENT_ID",
    "FOUNDRY_HOST",
    "GATEWAY_SUBNET_CIDR",
    "GATEWAY_KEY_SECRET_URI",
)


class ConfigError(ValueError):
    """The job's environment is incomplete or invalid."""


@dataclass(frozen=True, slots=True)
class SmokeConfig:
    gateway_url: str
    gateway_audience: str
    app_client_id: str
    probe_client_id: str
    foundry_host: str
    gateway_subnet: ipaddress.IPv4Network
    gateway_key_secret_uri: str
    chat_deployment: str = "gpt-5-mini"
    embedding_deployment: str = "text-embedding-3-small"
    api_version: str = "2024-10-21"
    app_url: str | None = None
    environment: str | None = None
    t5_max_requests: int = 30
    timeout_seconds: float = 60.0
    selected: frozenset[str] | None = None

    @property
    def gateway_host(self) -> str:
        return urlsplit(self.gateway_url).hostname or ""

    @property
    def token_scope(self) -> str:
        return f"{self.gateway_audience.removesuffix('/.default')}/.default"

    def deployment_url(self, deployment: str, operation: str) -> str:
        return f"{self.gateway_url}/openai/deployments/{deployment}/{operation}?api-version={self.api_version}"

    @property
    def chat_url(self) -> str:
        return self.deployment_url(self.chat_deployment, "chat/completions")

    @property
    def embeddings_url(self) -> str:
        return self.deployment_url(self.embedding_deployment, "embeddings")


def _https_base(name: str, value: str) -> str:
    parts = urlsplit(value.strip())
    if parts.scheme != "https" or not parts.hostname or parts.query or parts.fragment:
        raise ConfigError(f"{name} must be an https URL with a host name")
    if parts.path.rstrip("/") not in ("", "/openai"):
        raise ConfigError(f"{name} must be the host, optionally followed by /openai")
    return f"https://{parts.netloc}"


def _secret_uri(value: str) -> str:
    parts = urlsplit(value.strip())
    host, path = (parts.hostname or "").lower(), parts.path.rstrip("/")
    if parts.scheme != "https" or not KEY_VAULT_HOST_PATTERN.match(host) or parts.port is not None:
        raise ConfigError("GATEWAY_KEY_SECRET_URI must be https://<vault>.vault.azure.net/secrets/<name>")
    if not SECRET_PATH_PATTERN.match(path) or parts.query or parts.fragment:
        raise ConfigError("GATEWAY_KEY_SECRET_URI must name a secret without a version: /secrets/<name>")
    return f"https://{host}{path}"


def load_config(env: Mapping[str, str]) -> SmokeConfig:
    missing = [name for name in REQUIRED if not env.get(name, "").strip()]
    if missing:
        raise ConfigError(f"missing environment variables: {', '.join(missing)}")

    for name in ("AZURE_CLIENT_ID", "PROBE_CLIENT_ID"):
        if not GUID_PATTERN.match(env[name].strip()):
            raise ConfigError(f"{name} must be a client ID (GUID)")
    if env["AZURE_CLIENT_ID"].strip().lower() == env["PROBE_CLIENT_ID"].strip().lower():
        raise ConfigError("PROBE_CLIENT_ID must be a different identity from AZURE_CLIENT_ID (T4 would prove nothing)")

    foundry_host = env["FOUNDRY_HOST"].strip().lower()
    if not HOST_PATTERN.match(foundry_host):
        raise ConfigError(
            "FOUNDRY_HOST must be a host name such as aif-aiplz-dev-eus2-xxxxx.cognitiveservices.azure.com"
        )

    try:
        subnet = ipaddress.IPv4Network(env["GATEWAY_SUBNET_CIDR"].strip(), strict=True)
    except ValueError as error:
        raise ConfigError(f"GATEWAY_SUBNET_CIDR is not an IPv4 network: {error}") from error

    try:
        t5_max_requests = int(env.get("T5_MAX_REQUESTS", "30"))
    except ValueError as error:
        raise ConfigError("T5_MAX_REQUESTS must be an integer") from error
    if not 1 <= t5_max_requests <= 200:
        raise ConfigError("T5_MAX_REQUESTS must be between 1 and 200")

    selected_raw = env.get("SMOKE_TESTS", "").strip()
    selected = frozenset(item.strip().upper() for item in selected_raw.split(",") if item.strip()) or None

    app_url_raw = env.get("APP_URL", "").strip()
    if app_url_raw and urlsplit(app_url_raw).scheme not in ("https", "http"):
        raise ConfigError("APP_URL must be an http(s) URL")
    return SmokeConfig(
        gateway_url=_https_base("GATEWAY_URL", env["GATEWAY_URL"]),
        gateway_audience=env["GATEWAY_AUDIENCE"].strip(),
        app_client_id=env["AZURE_CLIENT_ID"].strip().lower(),
        probe_client_id=env["PROBE_CLIENT_ID"].strip().lower(),
        foundry_host=foundry_host,
        gateway_subnet=subnet,
        gateway_key_secret_uri=_secret_uri(env["GATEWAY_KEY_SECRET_URI"]),
        chat_deployment=env.get("CHAT_DEPLOYMENT", "gpt-5-mini").strip() or "gpt-5-mini",
        embedding_deployment=env.get("EMBEDDING_DEPLOYMENT", "text-embedding-3-small").strip()
        or "text-embedding-3-small",
        api_version=env.get("OPENAI_API_VERSION", "2024-10-21").strip() or "2024-10-21",
        app_url=app_url_raw.rstrip("/") if app_url_raw else None,
        environment=env.get("SMOKE_ENVIRONMENT", "").strip() or None,
        t5_max_requests=t5_max_requests,
        selected=selected,
    )
