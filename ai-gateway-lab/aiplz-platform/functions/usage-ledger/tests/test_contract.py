"""The usage event's contract across the repositories (ADR-051): the gateway's fragment writes exactly the fields of
usage_schema.json, and the platform's module builds the table from that file. Skipped when aiplz-gateway-config is
not checked out next to this repository."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import usage_ledger as ul

FUNCTION_DIR = Path(__file__).resolve().parents[1]
LAB = FUNCTION_DIR.parents[2]
FIXTURE = LAB / "aiplz-gateway-config" / "stacks" / "apis" / "tests" / "fixtures" / "aiplz-usage-event.xml"


def test_the_module_reads_this_schema() -> None:
    main_tf = (FUNCTION_DIR.parents[1] / "modules" / "usage-pipeline" / "main.tf").read_text(encoding="utf-8")
    assert 'file("${path.module}/../../functions/usage-ledger/usage_schema.json")' in main_tf


def test_the_gateway_writes_exactly_the_schema_fields() -> None:
    if not FIXTURE.is_file():
        pytest.skip("aiplz-gateway-config is not next to this repository")
    xml = FIXTURE.read_text(encoding="utf-8")
    written = set(re.findall(r'new JProperty\("([A-Za-z]+)"', xml))
    schema = {c.event for c in ul.load_columns()}
    assert written == schema
    version = json.loads(ul.SCHEMA_FILE.read_text(encoding="utf-8"))["schemaVersion"]
    assert f'new JProperty("schemaVersion", {version})' in xml
