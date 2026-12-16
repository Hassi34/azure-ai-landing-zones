"""FastAPI application: `uvicorn portal_api.main:app` (Dockerfile)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .routes import router
from .services import Services, build_services
from .settings import Settings
from .telemetry import configure_telemetry


def create_app(services_factory: Callable[[], Services] | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if services_factory is None:
            settings = Settings()  # type: ignore[call-arg]  # values come from the environment
            configure_telemetry(settings, app)
            services = build_services(settings)
        else:
            services = services_factory()
        app.state.services = services
        try:
            yield
        finally:
            await services.close()

    # No interactive docs on a public endpoint; the OpenAPI schema stays available to tests.
    app = FastAPI(title="Zava agent portal API", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.include_router(router)

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        # Liveness/readiness for Container Apps probes; checks no dependency, so a gateway outage
        # doesn't restart the backend.
        return {"status": "ok"}

    return app


app = create_app()
