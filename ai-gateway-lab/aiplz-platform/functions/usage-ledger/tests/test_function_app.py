"""function_app with stand-ins for the Azure packages (none is installed offline): a batch reaches the DCR stream."""

from __future__ import annotations

import importlib
import json
import sys
import types
from typing import ClassVar

import pytest


class FakeEvent:
    def __init__(self, body: str) -> None:
        self.body = body

    def get_body(self) -> bytes:
        return self.body.encode()


class FakeIngestionClient:
    uploads: ClassVar[list[dict]] = []

    def __init__(self, endpoint: str, credential: object) -> None:
        self.endpoint = endpoint
        self.credential = credential

    def upload(self, **kwargs) -> None:
        FakeIngestionClient.uploads.append(kwargs)


@pytest.fixture
def function_app(monkeypatch):
    functions = types.ModuleType("azure.functions")
    functions.Cardinality = types.SimpleNamespace(MANY="many")
    functions.EventHubEvent = FakeEvent

    class FunctionApp:
        triggers: ClassVar[list[dict]] = []

        def event_hub_message_trigger(self, **kwargs):
            FunctionApp.triggers.append(kwargs)
            return lambda handler: handler

    functions.FunctionApp = FunctionApp
    identity = types.ModuleType("azure.identity")
    identity.ManagedIdentityCredential = lambda client_id: ("managed identity", client_id)
    ingestion = types.ModuleType("azure.monitor.ingestion")
    ingestion.LogsIngestionClient = FakeIngestionClient
    azure = types.ModuleType("azure")
    monitor = types.ModuleType("azure.monitor")
    for name, module in {
        "azure": azure,
        "azure.functions": functions,
        "azure.identity": identity,
        "azure.monitor": monitor,
        "azure.monitor.ingestion": ingestion,
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setenv("AZURE_CLIENT_ID", "00000000-0000-0000-0000-0000000000a2")
    monkeypatch.setenv("USAGE_LOGS_INGESTION_ENDPOINT", "https://dce.eastus2-1.ingest.monitor.azure.com")
    monkeypatch.setenv("USAGE_DCR_IMMUTABLE_ID", "dcr-00000000000000000000000000000000")
    monkeypatch.setenv("USAGE_STREAM", "Custom-AiplzUsage")
    FakeIngestionClient.uploads = []
    FunctionApp.triggers = []
    monkeypatch.delitem(sys.modules, "function_app", raising=False)
    module = importlib.import_module("function_app")
    yield module, FunctionApp.triggers
    sys.modules.pop("function_app", None)


def test_the_trigger_reads_its_own_consumer_group_with_identity(function_app) -> None:
    _, triggers = function_app
    assert triggers == [
        {
            "arg_name": "events",
            "event_hub_name": "%USAGE_EVENT_HUB%",
            "connection": "UsageEventHub",
            "consumer_group": "%USAGE_CONSUMER_GROUP%",
            "cardinality": "many",
        }
    ]


def test_a_batch_goes_to_the_dcr_stream(function_app, event, caplog) -> None:
    module, _ = function_app
    caplog.set_level("INFO")
    module.usage_ledger_ingest([FakeEvent(json.dumps(event)), FakeEvent("not json")])
    [upload] = FakeIngestionClient.uploads
    assert upload["rule_id"] == "dcr-00000000000000000000000000000000"
    assert upload["stream_name"] == "Custom-AiplzUsage"
    assert [row["RequestId"] for row in upload["logs"]] == [event["id"]]
    assert "2 events, 1 rows written, 1 rejected" in caplog.text
    assert event["app"] not in caplog.text  # counts only in the logs


def test_nothing_is_uploaded_for_an_empty_batch(function_app) -> None:
    module, _ = function_app
    module.usage_ledger_ingest([FakeEvent("[]")])
    assert FakeIngestionClient.uploads == []


def test_the_client_signs_in_as_the_functions_identity(function_app) -> None:
    module, _ = function_app
    client = module.ingestion_client()
    assert client.credential == ("managed identity", "00000000-0000-0000-0000-0000000000a2")
    assert client.endpoint == "https://dce.eastus2-1.ingest.monitor.azure.com"
    assert module.ingestion_client() is client
