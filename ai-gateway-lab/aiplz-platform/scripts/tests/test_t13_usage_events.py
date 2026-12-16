"""T13, usage event recorded (guide page 13, ADR-051): the pure parts, with fake az."""

from __future__ import annotations

import json

from conftest import FakeRunner

import t13_usage_events as t13

OPERATION = "4bf92f3577b34da6a3ce929d0e0e4736"
WORKSPACE = "11111111-2222-3333-4444-555555555555"


def row(**changes: object) -> dict[str, object]:
    """A row as `az monitor log-analytics query` prints it: every value a string, plus TableName."""
    base = {
        "TenantId": WORKSPACE,
        "TimeGenerated": "2026-12-08T10:15:30.123456Z",
        "RequestId": "0f8fad5b-d9cb-469f-a165-70867728950e",
        "OperationId": OPERATION,
        "Environment": "dev",
        "Entrance": "private",
        "App": "staff-assistant",
        "CallerKind": "app",
        "DataClassification": "confidential",
        "ApimSubscriptionId": "aiplz-staff-assistant",
        "ApimProduct": "aiplz-staff-assistant",
        "Operation": "chat",
        "DeploymentName": "gpt-5-mini",
        "Model": "gpt-5-mini-2025-08-07",
        "StatusCode": "200",
        "Outcome": "response",
        "ErrorCode": "",
        "PromptTokens": "61",
        "ResponseTokens": "12",
        "TotalTokens": "73",
        "TokensSource": "response",
        "Stream": "False",
        "DurationMs": "1832",
        "BackendLatencyMs": "1544",
        "PiiEntityCount": "0",
        "PiiEntities": "{}",
        "PiiMode": "anonymize",
        "PiiDetector": "language",
        "SchemaVersion": "1",
        "Type": "AiplzUsage_CL",
        "_ResourceId": "/subscriptions/x/resourcegroups/rg-aiplz-mon-dev-eus2/providers/microsoft.insights/datacollectionrules/dcr",
        "TableName": "PrimaryResult",
    }
    base.update(changes)
    return base


def judge(rows, **kwargs):
    return t13.judge(rows, app="staff-assistant", deployment="gpt-5-mini", total_tokens=kwargs.get("total"), marker=kwargs.get("marker"))


def test_t13_the_chat_row_passes() -> None:
    verdict = judge([row()], total=73, marker="smoke-3f2a")
    assert verdict["passed"] is True
    assert verdict["rows"][0]["total_tokens"] == 73
    assert verdict["problems"] == []


def test_t13_waits_for_the_row() -> None:
    verdict = judge([])
    assert verdict["waiting"] is True
    assert verdict["problems"] == ["no chat row for this operation yet"]


def test_t13_a_text_column_fails() -> None:
    verdict = judge([row(Prompt_s="Repeat exactly: Jordan Avery")])
    assert verdict["passed"] is False
    assert "unexpected column Prompt_s (not in usage_schema.json)" in verdict["problems"]
    assert "Jordan Avery" not in json.dumps(verdict)  # evidence never carries values


def test_t13_a_text_value_or_the_marker_fails() -> None:
    verdict = judge([row(ErrorCode="this is a sentence", Model="smoke-3f2a")], marker="smoke-3f2a")
    assert verdict["passed"] is False
    assert "ErrorCode holds a text-like value" in verdict["problems"]
    assert "Model holds the T1 marker: message text reached the ledger" in verdict["problems"]


def test_t13_pii_entities_must_be_labels() -> None:
    assert judge([row(PiiEntities='{"PERSON": 1}')])["passed"] is True
    assert "PiiEntities holds more than labels and counts" in judge([row(PiiEntities='{"Jordan Avery": 1}')])["problems"]


def test_t13_wrong_app_tokens_or_outcome_fail() -> None:
    problems = judge([row(App="ward-rota", TotalTokens="0", Outcome="error", StatusCode="503")])["problems"]
    assert "app is 'ward-rota', expected 'staff-assistant'" in problems
    assert "no tokens recorded (TotalTokens is 0)" in problems
    assert "outcome 'error' with status 503, expected response 200" in problems
    assert "TotalTokens 73 differs from T1's usage.total_tokens 80" in judge([row()], total=80)["problems"]


def test_t13_main_polls_the_workspace(capsys) -> None:
    answers = [WORKSPACE + "\n", [], [row()]]
    runner = FakeRunner(lambda args, env: answers.pop(0))
    code = t13.main(
        ["--environment", "dev", "--operation-id", OPERATION.upper(), "--poll-seconds", "1", "--wait-minutes", "1", "--total-tokens", "73"],
        runner=runner,
        sleep=lambda s: None,
    )
    assert code == 0
    show, query, _ = (args for args, _ in runner.calls)
    assert show[show.index("--workspace-name") + 1] == "log-aiplz-dev-eus2"
    assert show[show.index("--resource-group") + 1] == "rg-aiplz-mon-dev-eus2"
    assert query[query.index("--workspace") + 1] == WORKSPACE
    assert f"AiplzUsage_CL | where OperationId == '{OPERATION}'" in query[query.index("--analytics-query") + 1]
    assert json.loads(capsys.readouterr().out.split("waiting 1 s\n")[-1])["result"] == "PASS"


def test_t13_rejects_bad_arguments(capsys) -> None:
    runner = FakeRunner()
    assert t13.main(["--environment", "dev", "--operation-id", "' or 1==1 //"], runner=runner) == 1
    assert t13.main(["--environment", "dev", "--operation-id", OPERATION, "--marker", "a' or '1"], runner=runner) == 1
    assert runner.calls == []


def test_t13_reads_the_schema_the_table_was_built_from() -> None:
    columns = t13.schema_columns()
    assert next(iter(columns)) == "TimeGenerated"
    assert columns["PiiEntities"] == "dynamic"
    assert set(row()) - set(columns) == {"TenantId", "Type", "_ResourceId", "TableName"}
