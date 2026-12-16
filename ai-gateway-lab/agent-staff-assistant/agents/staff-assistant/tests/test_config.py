from __future__ import annotations

import pytest
from pydantic import ValidationError

from staff_assistant.config import ConfigurationError, load_settings, scope_for


def test_valid_environment_loads(app_env: dict[str, str]) -> None:
    settings = load_settings(app_env)
    assert settings.azure_endpoint == "https://apim-aiplz-dev-eus2-abcde.azure-api.net"
    assert settings.token_scope == "api://app-aigw-dev/.default"
    assert settings.top_k == 3
    assert settings.openai_api_version == "2024-10-21"
    assert settings.applicationinsights_connection_string is None
    assert (
        settings.gateway_key_secret_uri
        == "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant"
    )


def test_the_secret_uri_is_normalised(app_env: dict[str, str]) -> None:
    app_env["GATEWAY_KEY_SECRET_URI"] = (
        "https://KVagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant/"
    )
    assert load_settings(app_env).gateway_key_secret_uri.startswith(
        "https://kvagentstadevabcde.vault.azure.net/secrets/"
    )


def test_defaults_follow_the_design(app_env: dict[str, str]) -> None:
    for name in ("CHAT_DEPLOYMENT", "EMBEDDING_DEPLOYMENT", "OPENAI_API_VERSION", "TOP_K"):
        app_env.pop(name)
    settings = load_settings(app_env)
    assert (settings.chat_deployment, settings.embedding_deployment) == ("gpt-5-mini", "text-embedding-3-small")
    assert settings.openai_api_version == "2024-10-21"
    assert settings.top_k == 3
    assert settings.port == 8080


@pytest.mark.parametrize(
    "url",
    [
        "https://apim-aiplz-dev-eus2-abcde.azure-api.net/openai",
        "https://apim-aiplz-dev-eus2-abcde.azure-api.net/openai/",
        "https://apim-aiplz-dev-eus2-abcde.azure-api.net/",
    ],
)
def test_gateway_url_is_normalised_to_the_host(app_env: dict[str, str], url: str) -> None:
    # The SDK appends /openai/deployments/... itself; the guide's value (with /openai) must not double it.
    app_env["GATEWAY_URL"] = url
    assert load_settings(app_env).azure_endpoint == "https://apim-aiplz-dev-eus2-abcde.azure-api.net"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("GATEWAY_URL", "http://apim-aiplz-dev-eus2-abcde.azure-api.net"),
        ("GATEWAY_URL", "https://apim-aiplz-dev-eus2-abcde.azure-api.net/other"),
        ("GATEWAY_URL", "https://apim.azure-api.net/openai?api-key=x"),
        ("GATEWAY_AUDIENCE", "app-aigw-dev"),
        ("GATEWAY_AUDIENCE", "https://cognitiveservices.azure.com"),
        ("AZURE_CLIENT_ID", "id-agent-sta-asst-dev-eus2"),
        ("OPENAI_API_VERSION", "latest"),
        ("TOP_K", "0"),
        ("TOP_K", "13"),
        # The key secret: a Key Vault secret over https, without a version (the latest is read after a rotation).
        (
            "GATEWAY_KEY_SECRET_URI",
            "http://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant",
        ),
        ("GATEWAY_KEY_SECRET_URI", "https://example.com/secrets/aiplz-gateway-key-staff-assistant"),
        ("GATEWAY_KEY_SECRET_URI", "https://kvagentstadevabcde.vault.azure.net/secrets/aiplz-gateway-key-sa/0123abcd"),
        ("GATEWAY_KEY_SECRET_URI", "https://kvagentstadevabcde.vault.azure.net/keys/aiplz-gateway-key-sa"),
        ("GATEWAY_KEY_SECRET_URI", "https://kvagentstadevabcde.vault.azure.net/secrets/x?api-version=7.4"),
        ("GATEWAY_KEY_SECRET_URI", "https://kvagentstadevabcde.vault.azure.net:8443/secrets/x"),
    ],
)
def test_invalid_values_are_rejected(app_env: dict[str, str], name: str, value: str) -> None:
    app_env[name] = value
    with pytest.raises(ValidationError):
        load_settings(app_env)


@pytest.mark.parametrize("name", ["GATEWAY_URL", "GATEWAY_AUDIENCE", "AZURE_CLIENT_ID", "GATEWAY_KEY_SECRET_URI"])
def test_required_values_are_required(app_env: dict[str, str], name: str) -> None:
    app_env.pop(name)
    with pytest.raises(ValidationError):
        load_settings(app_env)


@pytest.mark.parametrize("name", ["OPENAI_API_KEY", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_AD_TOKEN", "GATEWAY_KEY"])
def test_a_key_in_the_environment_stops_the_app(app_env: dict[str, str], name: str) -> None:
    app_env[name] = "not-allowed"
    with pytest.raises(ConfigurationError, match=name):
        load_settings(app_env)


def test_audience_may_be_the_client_id(app_env: dict[str, str]) -> None:
    app_env["GATEWAY_AUDIENCE"] = "33333333-3333-3333-3333-333333333333"
    assert load_settings(app_env).token_scope == "33333333-3333-3333-3333-333333333333/.default"


@pytest.mark.parametrize(
    ("audience", "scope"),
    [
        ("api://app-aigw-dev", "api://app-aigw-dev/.default"),
        ("api://app-aigw-prod/", "api://app-aigw-prod/.default"),
        ("api://app-aigw-dev/.default", "api://app-aigw-dev/.default"),
    ],
)
def test_scope_for(audience: str, scope: str) -> None:
    assert scope_for(audience) == scope


def test_connection_string_is_not_in_the_repr(app_env: dict[str, str]) -> None:
    app_env["APPLICATIONINSIGHTS_CONNECTION_STRING"] = "InstrumentationKey=00000000-0000-0000-0000-000000000000"
    settings = load_settings(app_env)
    assert "InstrumentationKey" not in repr(settings)
