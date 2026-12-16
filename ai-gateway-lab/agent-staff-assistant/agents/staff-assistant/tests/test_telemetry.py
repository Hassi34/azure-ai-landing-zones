"""Telemetry settings: message content never reaches the app's own spans (aiplz-platform ADR-049)."""

from __future__ import annotations

import logging
import os

import pytest
from agent_framework import observability

from staff_assistant.config import load_settings
from staff_assistant.telemetry import configure_telemetry, disable_sensitive_agent_telemetry


@pytest.fixture
def instrumentation(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    calls: list[dict[str, object]] = []
    monkeypatch.setattr(observability, "enable_instrumentation", lambda **kwargs: calls.append(kwargs))
    return calls


@pytest.mark.parametrize("value", ["true", "True", "1"])
def test_sensitive_data_is_forced_off_even_if_the_environment_asks(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    instrumentation: list[dict[str, object]],
    value: str,
) -> None:
    monkeypatch.setenv("ENABLE_SENSITIVE_DATA", value)
    with caplog.at_level(logging.WARNING, logger="staff_assistant.telemetry"):
        disable_sensitive_agent_telemetry()
    assert instrumentation == [{"enable_sensitive_data": False}]
    assert os.environ["ENABLE_SENSITIVE_DATA"] == "false"
    assert "ENABLE_SENSITIVE_DATA is set: ignored" in caplog.text


def test_the_contract_value_passes_without_a_warning(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, instrumentation: list[dict[str, object]]
) -> None:
    monkeypatch.setenv("ENABLE_SENSITIVE_DATA", "false")
    with caplog.at_level(logging.WARNING, logger="staff_assistant.telemetry"):
        disable_sensitive_agent_telemetry()
    assert instrumentation == [{"enable_sensitive_data": False}]
    assert caplog.text == ""


def test_no_connection_string_no_export_but_content_still_off(
    monkeypatch: pytest.MonkeyPatch, app_env: dict[str, str], instrumentation: list[dict[str, object]]
) -> None:
    monkeypatch.setenv("ENABLE_SENSITIVE_DATA", "true")
    assert configure_telemetry(load_settings(app_env)) is False
    assert instrumentation == [{"enable_sensitive_data": False}]
    assert os.environ["ENABLE_SENSITIVE_DATA"] == "false"
