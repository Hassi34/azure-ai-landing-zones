"""Shared test data: a usage event exactly as the gateway writes it (aiplz-gateway-config policies/usage-event.xml.tftpl)."""

from __future__ import annotations

import copy

import pytest

EVENT = {
    "id": "0f8fad5b-d9cb-469f-a165-70867728950e",
    "timestamp": "2026-12-08T10:15:30.1234567Z",
    "operationId": "4bf92f3577b34da6a3ce929d0e0e4736",
    "env": "dev",
    "entrance": "private",
    "app": "staff-assistant",
    "callerKind": "app",
    "dataClassification": "confidential",
    "apimSubscriptionId": "aiplz-staff-assistant",
    "apimProduct": "aiplz-staff-assistant",
    "operation": "chat",
    "deploymentName": "gpt-5-mini",
    "model": "gpt-5-mini-2025-08-07",
    "statusCode": 200,
    "outcome": "response",
    "errorCode": "",
    "promptTokens": 61,
    "responseTokens": 12,
    "totalTokens": 73,
    "tokensSource": "response",
    "stream": False,
    "durationMs": 1832,
    "backendLatencyMs": 1544,
    "piiEntityCount": 3,
    "piiEntities": {"PERSON": 1, "MRN": 1, "PHONE": 1},
    "piiMode": "anonymize",
    "piiDetector": "language",
    "schemaVersion": 1,
}


@pytest.fixture
def event() -> dict:
    return copy.deepcopy(EVENT)
