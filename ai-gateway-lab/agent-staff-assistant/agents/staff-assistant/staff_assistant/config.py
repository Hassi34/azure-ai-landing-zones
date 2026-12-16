"""Configuration from environment variables (lab guide page 07, brief §5.12).

Everything the app needs arrives as an environment variable set by `infra/container-agents.tf`. Nothing here is a
secret: the app authenticates with its managed identity (a token for the gateway audience), reads its gateway key at
run time from the Key Vault secret GATEWAY_KEY_SECRET_URI names (aiplz-platform ADR-053), and the App Insights
connection string is an identifier.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

GUID_PATTERN = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
API_VERSION_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}(-preview)?$")
# A Key Vault secret without a version: the app always reads the latest one (the onboarding state writes a new
# version at every rotation). Vault names: 3-24 letters, digits, hyphens; secret names: 1-127 letters, digits, hyphens.
KEY_VAULT_HOST_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,22}[a-z0-9]\.vault\.azure\.net$")
SECRET_PATH_PATTERN = re.compile(r"^/secrets/[A-Za-z0-9-]{1,127}$")
DEFAULT_POLICIES_PATH = Path(__file__).resolve().parent.parent / "data" / "policies.yaml"

# A key or token in the environment would mean someone bypassed the design: the gateway key lives in Key Vault only
# (ADR-053), and the Agent Framework and openai clients would also pick some of these up on their own. Refuse to start.
FORBIDDEN_ENVIRONMENT_VARIABLES = ("OPENAI_API_KEY", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_AD_TOKEN", "GATEWAY_KEY")


class ConfigurationError(RuntimeError):
    """The environment does not describe a valid configuration (no key or token in it)."""


class Settings(BaseSettings):
    """Validated runtime settings. Field names map to upper-case environment variables (GATEWAY_URL, ...)."""

    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore", frozen=True)

    gateway_url: str = Field(description="https://<apim host> of the env's gateway (a trailing /openai is accepted).")
    gateway_audience: str = Field(description="App ID URI (api://app-aigw-<env>) or client ID of the gateway app.")
    azure_client_id: str = Field(description="Client ID of the app's user-assigned managed identity.")
    gateway_key_secret_uri: str = Field(
        description="https://<vault>.vault.azure.net/secrets/aiplz-gateway-key-<app>, the gateway key (ADR-053)."
    )
    chat_deployment: str = Field(default="gpt-5-mini", min_length=1, max_length=64)
    embedding_deployment: str = Field(default="text-embedding-3-small", min_length=1, max_length=64)
    openai_api_version: str = Field(default="2024-10-21")
    top_k: Annotated[int, Field(ge=1, le=12)] = 3
    max_completion_tokens: Annotated[int, Field(ge=64, le=4000)] = 800
    applicationinsights_connection_string: str | None = Field(default=None, repr=False)
    policies_path: Path = DEFAULT_POLICIES_PATH
    host: str = "0.0.0.0"  # noqa: S104 - the container listens on its own interface; ingress is environment-internal
    port: Annotated[int, Field(ge=1024, le=65535)] = 8080

    @field_validator("gateway_url")
    @classmethod
    def _gateway_url_is_https_host(cls, value: str) -> str:
        parts = urlsplit(value.strip())
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("GATEWAY_URL must be an https URL with a host name (TLS checks the APIM name)")
        if parts.query or parts.fragment:
            raise ValueError("GATEWAY_URL must not carry a query string or fragment")
        path = parts.path.rstrip("/")
        if path not in ("", "/openai"):
            raise ValueError("GATEWAY_URL must be the gateway host, optionally followed by /openai")
        return f"https://{parts.netloc}"

    @field_validator("gateway_audience")
    @classmethod
    def _audience_is_app_id_uri_or_guid(cls, value: str) -> str:
        value = value.strip().removesuffix("/.default")
        if not (value.startswith("api://") and len(value) > len("api://")) and not GUID_PATTERN.match(value):
            raise ValueError("GATEWAY_AUDIENCE must be an App ID URI (api://...) or a client ID (GUID)")
        return value

    @field_validator("gateway_key_secret_uri")
    @classmethod
    def _secret_uri_is_a_versionless_key_vault_secret(cls, value: str) -> str:
        parts = urlsplit(value.strip())
        host = (parts.hostname or "").lower()
        path = parts.path.rstrip("/")
        if parts.scheme != "https" or not KEY_VAULT_HOST_PATTERN.match(host) or parts.port is not None:
            raise ValueError("GATEWAY_KEY_SECRET_URI must be https://<vault>.vault.azure.net/secrets/<name>")
        if not SECRET_PATH_PATTERN.match(path) or parts.query or parts.fragment:
            raise ValueError("GATEWAY_KEY_SECRET_URI must name a secret without a version: /secrets/<name>")
        return f"https://{host}{path}"

    @field_validator("azure_client_id")
    @classmethod
    def _client_id_is_guid(cls, value: str) -> str:
        if not GUID_PATTERN.match(value.strip()):
            raise ValueError("AZURE_CLIENT_ID must be the GUID client ID of the user-assigned identity")
        return value.strip().lower()

    @field_validator("openai_api_version")
    @classmethod
    def _api_version_is_dated(cls, value: str) -> str:
        if not API_VERSION_PATTERN.match(value):
            raise ValueError("OPENAI_API_VERSION must be a dated Azure OpenAI API version such as 2024-10-21")
        return value

    @property
    def azure_endpoint(self) -> str:
        """Base URL for the classic Azure OpenAI clients: they append /openai/deployments/<name>/... themselves."""
        return self.gateway_url

    @property
    def token_scope(self) -> str:
        """Scope of the managed identity token: the gateway's Entra app, never the Cognitive Services default."""
        return scope_for(self.gateway_audience)


def scope_for(audience: str) -> str:
    """Return the `.default` scope for an audience (api://app-aigw-dev -> api://app-aigw-dev/.default)."""
    return f"{audience.rstrip('/').removesuffix('/.default')}/.default"


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Load settings from the process environment (or a mapping, for tests) and enforce the keyless rule."""
    env = os.environ if environ is None else environ
    present = [name for name in FORBIDDEN_ENVIRONMENT_VARIABLES if env.get(name)]
    if present:
        names = ", ".join(present)
        raise ConfigurationError(f"no keys or tokens in the environment (the key comes from Key Vault): remove {names}")
    if environ is None:
        return Settings()  # type: ignore[call-arg]  # values come from the environment
    lowered = {key.lower(): value for key, value in environ.items()}
    return Settings.model_validate({name: lowered[name] for name in Settings.model_fields if name in lowered})
