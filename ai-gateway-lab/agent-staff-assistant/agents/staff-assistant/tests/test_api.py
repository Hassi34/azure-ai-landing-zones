from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient

from staff_assistant.api import AssistantService, create_app
from staff_assistant.gateway import GatewayError
from staff_assistant.service import Answer, NotReadyError


class FakeService:
    def __init__(self) -> None:
        self.ready = False
        self.snippet_count = 12
        self.questions: list[str] = []
        self.error: Exception | None = None
        self.closed = False

    async def ensure_ready(self) -> bool:
        return self.ready

    async def ask(self, question: str) -> Answer:
        self.questions.append(question)
        if self.error:
            raise self.error
        if "patient" in question:
            return Answer("refused", (), refused=True, refusal_reason="patient_information")
        return Answer("Use the portal [LEAVE-01].", ("LEAVE-01",), refused=False)


@pytest.fixture
def service() -> FakeService:
    return FakeService()


@pytest.fixture
def client(service: FakeService) -> Iterator[TestClient]:
    @asynccontextmanager
    async def factory() -> AsyncIterator[AssistantService]:
        try:
            yield service
        finally:
            service.closed = True

    with TestClient(create_app(factory)) as test_client:
        yield test_client
    assert service.closed  # the factory's clean-up ran on shutdown


def test_healthz_is_up_even_when_not_ready(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_reflects_the_embeddings(client: TestClient, service: FakeService) -> None:
    not_ready = client.get("/readyz")
    assert not_ready.status_code == 503
    assert not_ready.headers["retry-after"] == "10"
    service.ready = True
    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "snippets": 12}


def test_ask_returns_answer_citations_and_refused_flag(client: TestClient, service: FakeService) -> None:
    response = client.post("/v1/ask", json={"question": "  How do I book leave?  "})
    assert response.status_code == 200
    assert response.json() == {
        "answer": "Use the portal [LEAVE-01].",
        "citations": ["LEAVE-01"],
        "refused": False,
        "refusal_reason": None,
    }
    assert service.questions == ["How do I book leave?"]  # whitespace stripped


def test_ask_refusal(client: TestClient) -> None:
    body = client.post("/v1/ask", json={"question": "Tell me about the patient"}).json()
    assert body["refused"] is True
    assert body["citations"] == []
    assert body["refusal_reason"] == "patient_information"


@pytest.mark.parametrize(
    "payload",
    [{}, {"question": ""}, {"question": "x" * 2001}, {"question": "ok", "extra": 1}, {"question": 42}],
)
def test_invalid_requests_get_a_uniform_error_without_echoing_input(client: TestClient, payload: dict) -> None:
    response = client.post("/v1/ask", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert "x" * 50 not in response.text


def test_not_ready_is_503_with_retry_after(client: TestClient, service: FakeService) -> None:
    service.error = NotReadyError("not yet")
    response = client.post("/v1/ask", json={"question": "leave?"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "not_ready"
    assert response.headers["retry-after"] == "10"


def test_gateway_token_limit_is_passed_on_as_429(client: TestClient, service: FakeService) -> None:
    service.error = GatewayError(status=429, code="token_limit", retry_after="38")
    response = client.post("/v1/ask", json={"question": "leave?"})
    assert response.status_code == 429
    assert response.headers["retry-after"] == "38"
    assert response.json()["error"]["code"] == "token_limit"


def test_other_gateway_failures_are_502_with_the_gateway_code(client: TestClient, service: FakeService) -> None:
    service.error = GatewayError(status=403, code="caller_not_onboarded")
    response = client.post("/v1/ask", json={"question": "leave?"})
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "gateway_error"
    assert "caller_not_onboarded" in response.json()["error"]["message"]


def test_no_interactive_docs_are_exposed(client: TestClient) -> None:
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
