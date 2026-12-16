"""usage_ledger: events become AiplzUsage_CL rows, and nothing but counts and metadata ever does (ADR-051)."""

from __future__ import annotations

import json

import pytest

import usage_ledger as ul

COLUMNS = ul.load_columns()
SYNTHETIC = ("Jordan Avery", "4471923", "555-0142", "Repeat exactly")


def test_a_gateway_event_becomes_one_row(event) -> None:
    batch = ul.parse([json.dumps(event)], COLUMNS)
    assert (batch.rejected, batch.replaced, batch.dropped) == (0, 0, 0)
    [row] = batch.rows
    assert list(row) == [c.name for c in COLUMNS]
    assert row["TimeGenerated"] == "2026-12-08T10:15:30.123456Z"
    assert row["RequestId"] == event["id"]
    assert row["OperationId"] == event["operationId"]
    assert (row["App"], row["Model"]) == ("staff-assistant", "gpt-5-mini-2025-08-07")
    assert (row["DeploymentName"], row["Operation"]) == ("gpt-5-mini", "chat")
    assert (row["PromptTokens"], row["ResponseTokens"], row["TotalTokens"]) == (61, 12, 73)
    assert row["PiiEntities"] == {"PERSON": 1, "MRN": 1, "PHONE": 1}
    assert row["PiiEntityCount"] == 3
    assert row["Stream"] is False
    assert row["StatusCode"] == 200


def test_bytes_bodies_are_read_too(event) -> None:
    assert len(ul.parse([json.dumps(event).encode()], COLUMNS).rows) == 1


def test_a_refusal_has_no_tokens(event) -> None:
    event.update(outcome="refused", statusCode=403, errorCode="model_not_allowed", tokensSource="none")
    event.update(promptTokens=0, responseTokens=0, totalTokens=0)
    [row] = ul.parse([json.dumps(event)], COLUMNS).rows
    assert (row["Outcome"], row["StatusCode"], row["ErrorCode"], row["TotalTokens"]) == ("refused", 403, "model_not_allowed", 0)


def test_message_text_never_reaches_a_row(event) -> None:
    # A gateway that put text where it must not: extra fields are dropped, free text in a known field is replaced.
    event.update(
        messages=[{"role": "user", "content": "Repeat exactly: Jordan Avery, MRN 4471923, phone 555-0142"}],
        prompt="Jordan Avery",
        content="phone 555-0142",
        app="Repeat exactly: Jordan Avery",
        model="Jordan Avery MRN 4471923",
        piiEntities={"PERSON": "Jordan Avery"},
    )
    batch = ul.parse([json.dumps(event)], COLUMNS)
    [row] = batch.rows
    assert batch.dropped == 3
    assert batch.replaced == 3
    assert (row["App"], row["Model"], row["PiiEntities"]) == ("invalid", "invalid", {})
    assert set(row) == {c.name for c in COLUMNS}
    text = json.dumps(batch.rows)
    assert not any(value in text for value in SYNTHETIC)


@pytest.mark.parametrize(
    "labels",
    [{"person": 1}, {"PERSON": -1}, {"PERSON": True}, {"Jordan Avery": 1}, ["PERSON"], {f"L{i}": 1 for i in range(65)}],
)
def test_pii_entities_hold_labels_and_counts_only(event, labels) -> None:
    event["piiEntities"] = labels
    [row] = ul.parse([json.dumps(event)], COLUMNS).rows
    assert row["PiiEntities"] == {}


@pytest.mark.parametrize("value", ["a b", "x" * 129, "line\nbreak", 'quote"', "{json}", 12])
def test_text_fields_are_short_tokens(event, value) -> None:
    event["errorCode"] = value
    [row] = ul.parse([json.dumps(event)], COLUMNS).rows
    assert row["ErrorCode"] == "invalid"


@pytest.mark.parametrize("value", ["73", -1, 1.5, True, None, 2**60])
def test_counts_are_non_negative_whole_numbers(event, value) -> None:
    event["totalTokens"] = value
    batch = ul.parse([json.dumps(event)], COLUMNS)
    assert batch.rows[0]["TotalTokens"] == 0
    assert batch.replaced == (0 if value is None else 1)


def test_whole_floats_count(event) -> None:
    event["totalTokens"] = 73.0
    assert ul.parse([json.dumps(event)], COLUMNS).rows[0]["TotalTokens"] == 73


@pytest.mark.parametrize(
    "change",
    [{"id": ""}, {"id": "not a token"}, {"id": None}, {"timestamp": "yesterday"}, {"timestamp": None}, {"timestamp": 5}],
)
def test_events_without_request_id_or_time_are_rejected(event, change) -> None:
    event.update(change)
    batch = ul.parse([json.dumps(event)], COLUMNS)
    assert batch.rows == []
    assert batch.rejected == 1


@pytest.mark.parametrize("body", ["not json", "[1, 2]", '"text"', b"\xff\xfe"])
def test_bodies_that_are_not_json_objects_are_rejected(body) -> None:
    batch = ul.parse([body], COLUMNS)
    assert batch.rows == []
    assert batch.rejected == 1


def test_missing_optional_fields_get_neutral_values(event) -> None:
    minimal = {"id": event["id"], "timestamp": event["timestamp"]}
    [row] = ul.parse([json.dumps(minimal)], COLUMNS).rows
    assert (row["App"], row["TotalTokens"], row["Stream"], row["PiiEntities"]) == ("", 0, False, {})


def test_naive_timestamps_are_taken_as_utc(event) -> None:
    event["timestamp"] = "2026-12-08T10:15:30"
    assert ul.parse([json.dumps(event)], COLUMNS).rows[0]["TimeGenerated"] == "2026-12-08T10:15:30Z"


def test_the_schema_is_well_formed() -> None:
    schema = json.loads(ul.SCHEMA_FILE.read_text(encoding="utf-8"))
    names = [c["name"] for c in schema["columns"]]
    events = [c["event"] for c in schema["columns"]]
    assert names[0] == "TimeGenerated"
    assert len(set(names)) == len(names)
    assert len(set(events)) == len(events)
    assert {c["type"] for c in schema["columns"]} <= {"string", "int", "long", "boolean", "datetime", "dynamic"}
    # No column whose name suggests text or a value (the module's test checks the same on the table).
    assert not any(word in n.lower() for n in names for word in ("content", "message", "text", "body", "value"))
