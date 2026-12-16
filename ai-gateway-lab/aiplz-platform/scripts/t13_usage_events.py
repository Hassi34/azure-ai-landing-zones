#!/usr/bin/env python3
"""T13, usage event recorded (guide page 13): the smoke job's T1 chat call has its row in the ledger, without text.

  t13_usage_events.py --environment dev --operation-id <T1 evidence operation_id> [--total-tokens <T1 chat total>]
                      [--marker <the smoke report's marker>] [--wait-minutes 15]

Only where the environment runs the usage pipeline (usage_pipeline_enabled, ADR-051). The smoke job's T1
(agent-staff-assistant agents/staff-assistant/smoke) sends its chat call with a W3C traceparent and prints that trace ID as its
operation_id. The gateway writes one usage event per request to Event Hubs and the usage ledger function writes it to
AiplzUsage_CL in log-aiplz-<env>-eus2. This script reads that table (Log Analytics Reader on rg-aiplz-mon-<env>-eus2)
and passes when the operation's chat row exists for staff-assistant and gpt-5-mini with outcome response, status 200
and tokens (equal to T1's when --total-tokens is given), and when no column outside usage_schema.json exists and no
value looks like text (a space or more than 128 characters, or the T1 marker). Ingestion takes a few minutes after the
smoke job. Prints the verdict as JSON: counts and metadata only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "functions" / "usage-ledger" / "usage_schema.json"
OPERATION_ID = re.compile(r"^[0-9a-f]{32}$")
MARKER = re.compile(r"^[A-Za-z0-9-]{1,64}$")
LABEL = re.compile(r"^[A-Z][A-Z0-9_]{0,31}$")
# Columns Log Analytics adds to every table (and az adds TableName); everything else must come from the schema.
SYSTEM_COLUMNS = frozenset({"TenantId", "Type", "SourceSystem", "TableName", "MG", "ManagementGroupName", "Computer"})
QUERY = "{table} | where OperationId == '{operation_id}' | order by TimeGenerated asc"


def schema_columns(path: Path = SCHEMA_FILE) -> dict[str, str]:
    """Column name => type, from the same file the table was built from."""
    return {c["name"]: c["type"] for c in json.loads(path.read_text(encoding="utf-8"))["columns"]}


def number(value: object) -> int:
    try:
        return int(str(value))
    except ValueError:
        return 0


def text_problems(row: dict[str, object], columns: dict[str, str], marker: str | None) -> list[str]:
    """Columns that could hold text and values that look like text, named without their values."""
    problems = [
        f"unexpected column {name} (not in usage_schema.json)"
        for name in sorted(row)
        if name not in columns and name not in SYSTEM_COLUMNS and not name.startswith("_")
    ]
    for name, kind in columns.items():
        value = row.get(name)
        if value is None:
            continue
        if kind == "dynamic":
            try:
                labels = json.loads(value) if isinstance(value, str) else value
            except ValueError:
                labels = None
            if not isinstance(labels, dict) or not all(isinstance(k, str) and LABEL.match(k) for k in labels):
                problems.append(f"{name} holds more than labels and counts")
        elif kind == "string" and (len(str(value)) > 128 or re.search(r"\s", str(value))):
            problems.append(f"{name} holds a text-like value")
        if marker and marker in str(value):
            problems.append(f"{name} holds the T1 marker: message text reached the ledger")
    return problems


def judge(
    rows: Sequence[dict[str, object]],
    *,
    app: str,
    deployment: str,
    total_tokens: int | None,
    marker: str | None,
    columns: dict[str, str] | None = None,
) -> dict[str, object]:
    """The verdict and its evidence: metadata and counts only."""
    columns = columns or schema_columns()
    chat = [row for row in rows if row.get("Operation") == "chat"]
    evidence = [
        {
            "app": row.get("App"),
            "operation": row.get("Operation"),
            "deployment": row.get("DeploymentName"),
            "model": row.get("Model"),
            "outcome": row.get("Outcome"),
            "status": number(row.get("StatusCode")),
            "total_tokens": number(row.get("TotalTokens")),
            "columns": len(row),
        }
        for row in rows
    ]
    problems: list[str] = []
    for row in rows:
        problems.extend(text_problems(row, columns, marker))
    if chat:
        row = chat[-1]
        if row.get("App") != app:
            problems.append(f"app is {row.get('App')!r}, expected {app!r}")
        if row.get("DeploymentName") != deployment:
            problems.append(f"deployment is {row.get('DeploymentName')!r}, expected {deployment!r}")
        if row.get("Outcome") != "response" or number(row.get("StatusCode")) != 200:
            problems.append(f"outcome {row.get('Outcome')!r} with status {row.get('StatusCode')}, expected response 200")
        tokens = number(row.get("TotalTokens"))
        if tokens <= 0:
            problems.append("no tokens recorded (TotalTokens is 0)")
        elif total_tokens is not None and tokens != total_tokens:
            problems.append(f"TotalTokens {tokens} differs from T1's usage.total_tokens {total_tokens}")
    pending = [] if chat else ["no chat row for this operation yet"]
    return {
        "passed": not problems and not pending,
        "waiting": bool(pending) and not problems,
        "problems": problems + pending,
        "rows": evidence,
    }


def workspace_id(runner: Runner, names: LabNames) -> str:
    result = runner.run(
        [
            "az",
            "monitor",
            "log-analytics",
            "workspace",
            "show",
            "--resource-group",
            names.monitoring_resource_group,
            "--workspace-name",
            names.log_analytics_workspace,
            "--query",
            "customerId",
            "--output",
            "tsv",
        ]
    )
    return result.stdout.strip()


def query(runner: Runner, workspace: str, table: str, operation_id: str, timespan: str) -> list[dict[str, object]]:
    answer = runner.json(
        [
            "az",
            "monitor",
            "log-analytics",
            "query",
            "--workspace",
            workspace,
            "--analytics-query",
            QUERY.format(table=table, operation_id=operation_id),
            "--timespan",
            timespan,
            "--output",
            "json",
        ]
    )
    return [row for row in answer if isinstance(row, dict)] if isinstance(answer, list) else []


def main(argv: Sequence[str] | None = None, runner: Runner | None = None, sleep: Callable[[float], None] = time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--operation-id", required=True, help="T1's evidence operation_id (the W3C trace ID of its chat call)")
    parser.add_argument("--total-tokens", type=int, help="T1's evidence chat.total_tokens: the row must record the same count")
    parser.add_argument("--marker", help="the smoke report's marker: it was in T1's prompt and must not be in the ledger")
    parser.add_argument("--app", default="staff-assistant")
    parser.add_argument("--deployment", default="gpt-5-mini")
    parser.add_argument("--timespan", default="P1D")
    parser.add_argument("--wait-minutes", type=int, default=15)
    parser.add_argument("--poll-seconds", type=int, default=60)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    operation_id = args.operation_id.strip().lower()
    if not OPERATION_ID.match(operation_id):
        print("t13: --operation-id must be the 32 hex characters of T1's operation_id", file=sys.stderr)
        return 1
    if args.marker is not None and not MARKER.match(args.marker):
        print("t13: --marker must be the smoke report's marker (letters, digits, hyphens)", file=sys.stderr)
        return 1
    runner = runner or Runner()
    names = LabNames(environment=args.environment, location=args.location)
    attempts = max(1, (args.wait_minutes * 60) // max(1, args.poll_seconds) + 1)
    verdict: dict[str, object] = {}
    try:
        workspace = workspace_id(runner, names)
        for attempt in range(attempts):
            rows = query(runner, workspace, names.usage_table, operation_id, args.timespan)
            verdict = judge(rows, app=args.app, deployment=args.deployment, total_tokens=args.total_tokens, marker=args.marker)
            if not verdict["waiting"]:
                break
            if attempt < attempts - 1:
                print(
                    f"no usage row for {operation_id} yet (events reach {names.usage_table} within minutes); waiting {args.poll_seconds} s"
                )
                sleep(args.poll_seconds)
    except CommandError as exc:
        print(f"t13: {exc}", file=sys.stderr)
        return 1
    result = "PASS" if verdict["passed"] else "FAIL"
    print(json.dumps({"test": "T13", "environment": args.environment, "operation_id": operation_id, "result": result, **verdict}, indent=2))
    return 0 if verdict["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
