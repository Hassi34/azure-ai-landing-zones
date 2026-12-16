"""HTTP API (brief §5.12): POST /v1/ask, GET /healthz, GET /readyz. Internal ingress only, port 8080.

Errors use the same uniform shape as the gateway ({"error": {"code", "message"}}) and never echo the question back.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Annotated, Protocol

from fastapi import Body, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from staff_assistant.gateway import GatewayError
from staff_assistant.service import Answer, NotReadyError

LOGGER = logging.getLogger(__name__)

MAX_QUESTION_LENGTH = 2000
READY_TIMEOUT_SECONDS = 20.0
NOT_READY_RETRY_AFTER_SECONDS = "10"


class AssistantService(Protocol):
    @property
    def ready(self) -> bool: ...

    @property
    def snippet_count(self) -> int: ...

    async def ensure_ready(self) -> bool: ...

    async def ask(self, question: str) -> Answer: ...


ServiceFactory = Callable[[], AbstractAsyncContextManager[AssistantService]]


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)


class AskResponse(BaseModel):
    answer: str
    citations: list[str] = Field(description="Ids of the policy snippets the answer cites, for example LEAVE-01.")
    refused: bool = Field(description="True when the question was refused (clinical or patient) without a model call.")
    refusal_reason: str | None = None


def _error(status: int, code: str, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}}, headers=headers)


def create_app(service_factory: ServiceFactory) -> FastAPI:
    """Build the FastAPI app. The factory creates (and later closes) the service inside the running event loop."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with service_factory() as service:
            app.state.service = service
            # Start loading the snippet embeddings without blocking start-up: the process must come up (and pass its
            # liveness probe) even while the gateway is not reachable yet.
            warm_up = asyncio.create_task(service.ensure_ready(), name="warm-up")
            try:
                yield
            finally:
                warm_up.cancel()

    app = FastAPI(
        title="Staff assistant",
        version="1.0.0",
        lifespan=lifespan,
        # Internal service with one client (the smoke job and, later, a front end): no interactive docs to expose.
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    def service_of(request: Request) -> AssistantService:
        return request.app.state.service  # type: ignore[no-any-return]

    @app.exception_handler(RequestValidationError)
    async def _invalid_request(_: Request, __: RequestValidationError) -> JSONResponse:
        return _error(422, "invalid_request", f'Send {{"question": "..."}} with 1 to {MAX_QUESTION_LENGTH} characters.')

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        """Liveness: the process is up. Deliberately independent of the gateway (ADR-045)."""
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz(request: Request) -> JSONResponse:
        """Readiness: the snippet embeddings are loaded (tries to load them if not)."""
        service = service_of(request)
        try:
            ready = await asyncio.wait_for(service.ensure_ready(), timeout=READY_TIMEOUT_SECONDS)
        except TimeoutError:
            ready = False
        if ready:
            return JSONResponse({"status": "ready", "snippets": service.snippet_count})
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready"},
            headers={"Retry-After": NOT_READY_RETRY_AFTER_SECONDS},
        )

    @app.post("/v1/ask", response_model=AskResponse)
    async def ask(request: Request, body: Annotated[AskRequest, Body()]) -> AskResponse | JSONResponse:
        service = service_of(request)
        started = time.perf_counter()
        try:
            result = await service.ask(body.question)
        except NotReadyError:
            return _error(
                503,
                "not_ready",
                "The assistant is starting up or cannot reach the AI gateway yet. Try again shortly.",
                {"Retry-After": NOT_READY_RETRY_AFTER_SECONDS},
            )
        except GatewayError as error:
            LOGGER.warning("gateway call failed", extra={"status": error.status, "error_code": error.code})
            if error.status == 429:
                headers = {"Retry-After": error.retry_after} if error.retry_after else None
                return _error(429, "token_limit", "The assistant's token limit is reached. Try again later.", headers)
            return _error(502, "gateway_error", f"The AI gateway did not answer ({error.code}).")
        # Log the outcome, never the question or the answer (synthetic here, PHI in a real hospital).
        LOGGER.info(
            "question answered",
            extra={
                "refused": result.refused,
                "refusal_reason": result.refusal_reason,
                "citations": len(result.citations),
                "duration_ms": round((time.perf_counter() - started) * 1000),
            },
        )
        return AskResponse(
            answer=result.answer,
            citations=list(result.citations),
            refused=result.refused,
            refusal_reason=result.refusal_reason,
        )

    return app
