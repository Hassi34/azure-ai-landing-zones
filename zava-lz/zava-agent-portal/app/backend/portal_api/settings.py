"""Backend settings, read from environment variables (portal ADR-0118).

Every value is set by Terraform on the container app (infra/main.app.tf); nothing is secret. Names use the
`PORTAL_` prefix, except the two names Azure SDKs already define (`AZURE_CLIENT_ID`,
`APPLICATIONINSIGHTS_CONNECTION_STRING`).
"""

from __future__ import annotations

from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_csv(value: object) -> object:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PORTAL_", extra="ignore", frozen=True)

    # Entra: the portal app registration app-portal-<env> (platform ADR-0109).
    tenant_id: str
    client_id: str = Field(description="Client ID of app-portal-<env>; the audience of user tokens.")
    api_scope: str = "access_as_user"
    authority_host: str = "https://login.microsoftonline.com"
    # Static Web Apps proxies /api to the linked backend and uses the Authorization header for its own
    # token, so the SPA sends the user's token in this header (portal ADR-0101).
    user_token_header: str = "X-Portal-Authorization"  # noqa: S105 (a header name)
    clock_skew_seconds: int = 60

    # AI gateway of the same environment (portal ADR-0006, ADR-0102).
    gateway_base_url: str = Field(description="https://apim-aigw-<env>-eus2-<sfx>.azure-api.net")
    gateway_app_id_uri: str = Field(description="api://<client ID of app-aigw-<env>>")
    gateway_key_vault_url: str | None = None
    gateway_key_secret_name: str = "PORTAL-AGENT-KEY"  # noqa: S105 (a secret name)
    gateway_subscription_key: SecretStr | None = None  # tests and local runs only; Azure uses the vault
    gateway_key_ttl_seconds: int = 600

    # Agent catalogue in API Center (portal ADR-0011, ADR-0103).
    api_center_resource_id: str
    api_center_workspace: str = "default"
    arm_endpoint: str = "https://management.azure.com"
    agent_api_kinds: Annotated[list[str], NoDecode] = ["a2a"]
    default_required_roles: Annotated[list[str], NoDecode] = ["Agent.Invoke"]
    catalogue_ttl_seconds: int = 300

    # A2A calls (portal ADR-0102). Static Web Apps ends proxied requests after 45 seconds.
    a2a_version: str = "1.0"
    a2a_return_immediately: bool = True
    agent_wait_seconds: float = 25.0
    agent_request_timeout_seconds: float = 40.0
    agent_poll_interval_seconds: float = 1.5
    max_message_chars: int = 4000

    # Conversation index (portal ADR-0009, ADR-0106).
    conversation_store: Literal["cosmos", "memory"] = "cosmos"
    cosmos_endpoint: str | None = None
    cosmos_database: str = "portal"
    cosmos_container: str = "conversations"

    # Managed identity (user-assigned) and telemetry.
    managed_identity_client_id: str | None = Field(
        default=None, validation_alias=AliasChoices("AZURE_CLIENT_ID", "PORTAL_MANAGED_IDENTITY_CLIENT_ID")
    )
    applicationinsights_connection_string: str | None = Field(
        default=None, validation_alias=AliasChoices("APPLICATIONINSIGHTS_CONNECTION_STRING")
    )

    @field_validator("agent_api_kinds", "default_required_roles", mode="before")
    @classmethod
    def _csv(cls, value: object) -> object:
        return _split_csv(value)

    @field_validator("gateway_base_url")
    @classmethod
    def _https_gateway(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("gateway_base_url must be an https URL")
        return value.rstrip("/")

    @field_validator("api_center_resource_id")
    @classmethod
    def _apic_id(cls, value: str) -> str:
        if "/providers/Microsoft.ApiCenter/services/" not in value:
            raise ValueError("api_center_resource_id must be a Microsoft.ApiCenter/services resource ID")
        return value.rstrip("/")

    @model_validator(mode="after")
    def _stores(self) -> Settings:
        if self.conversation_store == "cosmos" and not self.cosmos_endpoint:
            raise ValueError("cosmos_endpoint is required when conversation_store is cosmos")
        if not self.gateway_key_vault_url and self.gateway_subscription_key is None:
            raise ValueError("set gateway_key_vault_url (Azure) or gateway_subscription_key (local runs)")
        if self.agent_wait_seconds >= self.agent_request_timeout_seconds:
            raise ValueError("agent_wait_seconds must be shorter than agent_request_timeout_seconds")
        return self

    @property
    def issuer(self) -> str:
        return f"{self.authority_host.rstrip('/')}/{self.tenant_id}/v2.0"

    @property
    def authority(self) -> str:
        return f"{self.authority_host.rstrip('/')}/{self.tenant_id}"

    @property
    def jwks_uri(self) -> str:
        return f"{self.authority}/discovery/v2.0/keys"

    @property
    def audiences(self) -> list[str]:
        return [self.client_id, f"api://{self.client_id}"]

    @property
    def gateway_scope(self) -> str:
        return f"{self.gateway_app_id_uri.rstrip('/')}/.default"
