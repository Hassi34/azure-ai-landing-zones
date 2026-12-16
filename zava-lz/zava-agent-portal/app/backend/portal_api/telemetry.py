"""Application Insights through OpenTelemetry with Entra authentication (portal ADR-0110).

The Application Insights resource has local authentication off, so the exporter signs in with the backend's
managed identity (Monitoring Metrics Publisher). Request and dependency spans carry URLs, status codes and
durations; bodies and headers (the user's token, the contract key) are never recorded, and the app logs no
message text.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI

from .credentials import sync_credential
from .settings import Settings

logger = logging.getLogger("portal_api")


def configure_telemetry(settings: Settings, app: FastAPI) -> bool:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if not settings.applicationinsights_connection_string:
        logger.info("Application Insights not configured; telemetry off")
        return False

    from azure.monitor.opentelemetry import configure_azure_monitor
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    configure_azure_monitor(
        connection_string=settings.applicationinsights_connection_string,
        credential=sync_credential(settings),
        logger_name="portal_api",
        enable_live_metrics=False,
        # The app object exists before this runs, so it is instrumented explicitly below.
        instrumentation_options={"fastapi": {"enabled": False}},
    )
    FastAPIInstrumentor.instrument_app(app, excluded_urls="healthz")
    return True
