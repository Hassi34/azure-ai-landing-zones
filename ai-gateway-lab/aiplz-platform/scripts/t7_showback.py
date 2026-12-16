#!/usr/bin/env python3
"""T7, showback (guide page 13): token totals per app, model and env appear in App Insights customMetrics.

  t7_showback.py --environment dev [--app staff-assistant] [--wait-minutes 10]

Run about five minutes after T1: llm-emit-token-metric samples are aggregated before they appear. Queries
appi-aiplz-<env>-eus2 in rg-aiplz-mon-<env>-eus2 (Reader is enough) and passes when the app has a positive total for
that environment. Prints the rows as JSON.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable, Sequence

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner

QUERY = (
    "customMetrics | where name == '{metric}' "
    "| summarize tokens = sum(valueSum) by app = tostring(customDimensions.app), "
    "model = tostring(customDimensions.model), env = tostring(customDimensions.env)"
)


def rows_from_answer(answer: object) -> list[dict[str, object]]:
    """`az monitor app-insights query` returns {"tables": [{"columns": [{"name": ...}], "rows": [[...]]}]}."""
    if not isinstance(answer, dict):
        return []
    rows: list[dict[str, object]] = []
    for table in answer.get("tables", []) or []:
        columns = [c.get("name") for c in table.get("columns", [])]
        rows.extend(dict(zip(columns, row, strict=False)) for row in table.get("rows", []))
    return rows


def passing(rows: Sequence[dict[str, object]], app: str, environment: str) -> bool:
    for row in rows:
        tokens = row.get("tokens")
        if row.get("app") == app and row.get("env") == environment and isinstance(tokens, int | float) and tokens > 0:
            return True
    return False


def query(runner: Runner, names: LabNames, metric: str, offset: str) -> list[dict[str, object]]:
    answer = runner.json(
        [
            "az",
            "monitor",
            "app-insights",
            "query",
            "--app",
            names.application_insights,
            "--resource-group",
            names.monitoring_resource_group,
            "--offset",
            offset,
            "--analytics-query",
            QUERY.format(metric=metric),
            "--output",
            "json",
        ]
    )
    return rows_from_answer(answer)


def main(argv: Sequence[str] | None = None, runner: Runner | None = None, sleep: Callable[[float], None] = time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--app", default="staff-assistant", help="the onboarding file name (the metric's app dimension)")
    parser.add_argument("--metric", default="Total Tokens")
    parser.add_argument("--offset", default="1h")
    parser.add_argument("--wait-minutes", type=int, default=10)
    parser.add_argument("--poll-seconds", type=int, default=60)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    runner = runner or Runner()
    names = LabNames(environment=args.environment, location=args.location)
    attempts = max(1, (args.wait_minutes * 60) // max(1, args.poll_seconds) + 1)
    rows: list[dict[str, object]] = []
    try:
        for attempt in range(attempts):
            rows = query(runner, names, args.metric, args.offset)
            if passing(rows, args.app, args.environment):
                break
            if attempt < attempts - 1:
                print(f"no '{args.metric}' for {args.app} in {args.environment} yet; waiting {args.poll_seconds} s")
                sleep(args.poll_seconds)
    except CommandError as exc:
        print(f"t7: {exc}", file=sys.stderr)
        return 1
    ok = passing(rows, args.app, args.environment)
    print(json.dumps({"test": "T7", "environment": args.environment, "result": "PASS" if ok else "FAIL", "rows": rows}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
