"""The usage event (aiplz-platform ADR-051) as the gateway sends it, read from its golden fixture (byte-identical to
what stacks/apis renders): counts and metadata only, never a message field or a personal data value."""

from __future__ import annotations

import re
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[2] / "stacks" / "apis" / "tests" / "fixtures"
EVENT = (FIXTURES / "aiplz-usage-event.xml").read_text(encoding="utf-8")
FIELDS = [
    "id", "timestamp", "operationId", "env", "entrance", "app", "callerKind", "dataClassification",
    "apimSubscriptionId", "apimProduct", "operation", "deploymentName", "model", "statusCode", "outcome", "errorCode", "promptTokens", "responseTokens", "totalTokens",
    "tokensSource", "stream", "durationMs", "backendLatencyMs", "piiEntityCount", "piiEntities", "piiMode",
    "piiDetector", "schemaVersion",
]  # fmt: skip


def expression() -> str:
    """The C# body of log-to-eventhub (comments are not code)."""
    return EVENT.split('<log-to-eventhub logger-id="usage-eventhub-logger">@{', 1)[1].split("}</log-to-eventhub>", 1)[0]


def test_exactly_the_schema_fields_in_order() -> None:
    assert re.findall(r'new JProperty\("([A-Za-z]+)"', EVENT) == FIELDS


def test_no_message_field_is_ever_read() -> None:
    code = expression()
    for forbidden in (
        "Request.Body",
        '"messages"',
        '"choices"',
        '"content"',
        '"input"',
        '"data"',
        "tool_calls",
        "IpAddress",
        "Subscription.Key",
        "PrimaryKey",
        "SecondaryKey",
        "api-key",
    ):
        assert forbidden not in code, forbidden
    # The PII step's variables that hold text or values; only pii-counts (labels and counts) is read.
    assert set(re.findall(r'"(pii-[a-z-]+)"', code)) == {"pii-stream", "pii-counts", "pii-mode", "pii-detector"}


def test_of_the_answer_only_usage_and_model_are_read() -> None:
    code = expression()
    assert code.count("context.Response.Body.As<JObject>(preserveContent: true)") == 1
    assert set(re.findall(r'body\["([a-z_]+)"\]', code)) == {"model", "usage"}
    assert set(re.findall(r'usage\["([a-z_]+)"\]', code)) == {"prompt_tokens", "completion_tokens", "total_tokens"}


def test_labels_are_filtered_and_calls_without_a_token_leave_no_event() -> None:
    assert 'Regex.IsMatch(label.Name, "^[A-Z][A-Z0-9_]{0,31}$")' in EVENT
    assert 'context.Variables.ContainsKey("caller-oid")' in EVENT
