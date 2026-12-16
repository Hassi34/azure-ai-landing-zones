"""Logging and OpenTelemetry (azure-monitor-opentelemetry) to the platform's App Insights (ADR-031).

The landing zone template sets the telemetry contract on every container (aiplz-platform ADR-049):
APPLICATIONINSIGHTS_CONNECTION_STRING, ENABLE_INSTRUMENTATION=true, ENABLE_SENSITIVE_DATA=false and
OTEL_RESOURCE_ATTRIBUTES; infra/container-agents.tf adds OTEL_SERVICE_NAME (the agent name).

What is recorded: request spans (route, status, duration), Agent Framework spans (agent run, chat call), dependency
spans for the gateway calls (host, status), and the app's own log records (outcome, refusal reason, citation count,
gateway error code). What is never recorded here: questions, answers, prompts, completions or tokens. Inside the app
the text is the unmasked original, so HTTP instrumentations capture no bodies and Agent Framework's sensitive telemetry
(message content on spans) is forced off, whatever the environment says. The masked prompt and completion are logged
by the gateway instead (aiplz-gateway-config ADR-048): the httpx2 instrumentation sends W3C trace context with every
gateway call, so App Insights shows the app's spans and the gateway's masked traces as one transaction.
"""

from __future__ import annotations

import logging
import os

from staff_assistant.config import Settings

LOGGER = logging.getLogger(__name__)
APP_LOGGER_NAME = "staff_assistant"


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # The Azure SDK logs request URLs and headers at INFO; WARNING keeps container logs to what matters.
    logging.getLogger("azure").setLevel(logging.WARNING)


def disable_sensitive_agent_telemetry() -> None:
    """Agent Framework spans may carry message content when ENABLE_SENSITIVE_DATA is true: make sure it is not."""
    if os.environ.get("ENABLE_SENSITIVE_DATA", "false").strip().lower() not in ("", "false", "0"):
        LOGGER.warning("ENABLE_SENSITIVE_DATA is set: ignored, message content stays out of the app's spans")
    os.environ["ENABLE_SENSITIVE_DATA"] = "false"
    from agent_framework.observability import enable_instrumentation  # imported after the variable is set

    enable_instrumentation(enable_sensitive_data=False)


def configure_telemetry(settings: Settings) -> bool:
    """Export to App Insights when a connection string is set. Must run before the FastAPI app is created."""
    disable_sensitive_agent_telemetry()
    if not settings.applicationinsights_connection_string:
        LOGGER.info("APPLICATIONINSIGHTS_CONNECTION_STRING not set: telemetry export is off")
        return False

    # Probes would otherwise produce a request span every few seconds per replica.
    os.environ.setdefault("OTEL_PYTHON_FASTAPI_EXCLUDED_URLS", "healthz,readyz")
    os.environ.setdefault("OTEL_SERVICE_NAME", "staff-assistant")

    from azure.identity import ManagedIdentityCredential
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(
        connection_string=settings.applicationinsights_connection_string,
        # App Insights keeps local (key) auth off, so ingestion is authenticated with the app's managed identity.
        # The identity holds Monitoring Metrics Publisher on appi-aiplz-<env>-eus2 (the landing zone template).
        # verify on the first deployment: the telemetry arrives.
        credential=ManagedIdentityCredential(client_id=settings.azure_client_id),
        logger_name=APP_LOGGER_NAME,
        enable_live_metrics=False,
        disable_offline_storage=True,
        instrumentation_options={
            "django": {"enabled": False},
            "flask": {"enabled": False},
            "psycopg2": {"enabled": False},
        },
    )
    LOGGER.info("telemetry export to App Insights is on")
    return True
