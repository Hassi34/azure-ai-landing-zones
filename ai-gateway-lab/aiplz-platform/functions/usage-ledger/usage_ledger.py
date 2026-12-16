"""The usage ledger's logic: usage events from the gateway (ADR-051) become rows of AiplzUsage_CL.

The gateway's log-to-eventhub policy sends one JSON event per request (aiplz-gateway-config policies/usage-event.xml.tftpl).
This module turns a batch of them into rows for the Logs Ingestion API. Standard library only, so it is tested without
Azure. It is the second guard of the ledger's one rule, never message text and never a personal data value (the
first is the gateway, which puts only counts and metadata in an event):
  - only the fields of usage_schema.json are kept, anything else is dropped;
  - a text field must be a short token (letters, digits and . _ : / @ + -, no spaces, at most 128 characters),
    otherwise it becomes "invalid";
  - piiEntities may hold labels (PERSON, MRN, ...) and counts only, otherwise it becomes {}.
An event without a request ID or a valid timestamp is rejected. Counts of rejected events and of replaced or dropped
fields are reported; values never are.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_FILE = Path(__file__).with_name("usage_schema.json")
TOKEN = re.compile(r"^[A-Za-z0-9._:/@+-]{0,128}$")
LABEL = re.compile(r"^[A-Z][A-Z0-9_]{0,31}$")
INVALID = "invalid"
MAX_COUNT = 2**53  # beyond any real token count; keeps long columns exact in JSON
REQUIRED = ("id", "timestamp")


@dataclass(frozen=True, slots=True)
class Column:
    name: str  # AiplzUsage_CL column
    type: str  # string, int, long, boolean, datetime or dynamic
    event: str  # the usage event's field


@dataclass(slots=True)
class Batch:
    rows: list[dict[str, object]] = field(default_factory=list)
    rejected: int = 0  # events that were not JSON objects, or lacked a request ID or a valid timestamp
    replaced: int = 0  # fields that failed their type or token rule and were replaced
    dropped: int = 0  # fields that are not in the schema


def load_columns(path: Path = SCHEMA_FILE) -> tuple[Column, ...]:
    """The schema's columns, in table order."""
    schema = json.loads(path.read_text(encoding="utf-8"))
    return tuple(Column(c["name"], c["type"], c["event"]) for c in schema["columns"])


def _timestamp(value: object) -> str | None:
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _count(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int) and 0 <= value <= MAX_COUNT:
        return value
    return None


def _labels(value: object) -> dict[str, int] | None:
    if not isinstance(value, Mapping) or len(value) > 64:
        return None
    counts: dict[str, int] = {}
    for label, count in value.items():
        number = _count(count)
        if not isinstance(label, str) or not LABEL.match(label) or number is None:
            return None
        counts[label] = number
    return counts


def _convert(column: Column, value: object) -> tuple[object, bool]:
    """(the column's value, whether it had to be replaced)."""
    if column.type == "datetime":
        stamp = _timestamp(value)
        return (stamp, False) if stamp else (None, True)
    if column.type in ("int", "long"):
        number = _count(value)
        return (number, False) if number is not None else (0, value is not None)
    if column.type == "boolean":
        return (value, False) if isinstance(value, bool) else (False, value is not None)
    if column.type == "dynamic":
        labels = _labels(value)
        return (labels, False) if labels is not None else ({}, value is not None)
    if value is None:
        return "", False
    if isinstance(value, str) and TOKEN.match(value):
        return value, False
    return INVALID, True


def to_row(event: Mapping[str, object], columns: Iterable[Column]) -> tuple[dict[str, object] | None, int, int]:
    """(row or None when rejected, fields replaced, fields dropped)."""
    columns = tuple(columns)
    known = {c.event for c in columns}
    dropped = sum(1 for key in event if key not in known)
    row: dict[str, object] = {}
    replaced = 0
    for column in columns:
        value, bad = _convert(column, event.get(column.event))
        row[column.name] = value
        replaced += bad
    request = event.get("id")
    if not isinstance(request, str) or not request or not TOKEN.match(request) or row.get("TimeGenerated") is None:
        return None, replaced, dropped
    return row, replaced, dropped


def parse(bodies: Iterable[str | bytes], columns: Iterable[Column]) -> Batch:
    """Rows for every usage event of an Event Hubs batch."""
    columns = tuple(columns)
    batch = Batch()
    for body in bodies:
        try:
            event = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            batch.rejected += 1
            continue
        if not isinstance(event, dict):
            batch.rejected += 1
            continue
        row, replaced, dropped = to_row(event, columns)
        batch.replaced += replaced
        batch.dropped += dropped
        if row is None:
            batch.rejected += 1
        else:
            batch.rows.append(row)
    return batch
