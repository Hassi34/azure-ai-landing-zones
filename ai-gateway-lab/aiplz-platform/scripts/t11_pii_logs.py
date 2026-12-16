#!/usr/bin/env python3
"""T11, personal data in the logs (guide page 13): the gateway's traces of T11's call hold placeholders, never values.

  t11_pii_logs.py --environment dev --operation-id <T11 evidence operation_id> [--wait-minutes 10]

The smoke job's T11 (agent-staff-assistant agents/staff-assistant/smoke) sends a synthetic prompt with a name, a record number and a
phone number, with a W3C traceparent, and prints that trace ID as its operation_id. The gateway's PII step masks the
values before the model and writes the masked prompt and completion as traces (source aiplz-content, ADR-048). This
script queries appi-aiplz-<env>-eus2 in rg-aiplz-mon-<env>-eus2 (Reader is enough) for that operation's traces and
passes when the prompt and the completion trace exist, the prompt trace holds content with a placeholder for each
value, and no trace of the operation holds an original value. Run it a few minutes after the smoke job: traces are
ingested with a delay. Prints the verdict as JSON; it never prints a trace's text.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable, Sequence

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner
from t7_showback import rows_from_answer

# The synthetic values of T11's prompt (agent-staff-assistant agents/staff-assistant/smoke/checks.py T11_PROMPT) and their placeholders.
ORIGINALS = {"name": "Jordan Avery", "record number": "4471923", "phone": "555-0142"}
PLACEHOLDERS = {"name": "PERSON", "record number": "MRN", "phone": "PHONE"}
OPERATION_ID = re.compile(r"^[0-9a-f]{32}$")

# The trace policy's metadata arrive as customDimensions (direction, app, content, ...).
# verify on the first deployment: the dimension names APIM gives the trace policy's metadata in App Insights.
QUERY = (
    "traces | where operation_Id == '{operation_id}' | where isnotempty(customDimensions.direction) "
    "| project timestamp, direction = tostring(customDimensions.direction), app = tostring(customDimensions.app), "
    "content = tostring(customDimensions.content), message"
)


def placeholder_present(message: str, label: str) -> bool:
    return re.search(rf"\[\[\s*{label}_[0-9]+\s*\]\]", message) is not None


def judge(rows: Sequence[dict[str, object]]) -> dict[str, object]:
    """The verdict and its evidence, without any trace text."""
    traces: list[dict[str, object]] = []
    prompt_contents: list[object] = []
    prompt_placeholders: set[str] = set()
    leaks: set[str] = set()
    for row in rows:
        message = str(row.get("message") or "")
        originals = sorted(name for name, value in ORIGINALS.items() if value in message)
        placeholders = sorted(name for name, label in PLACEHOLDERS.items() if placeholder_present(message, label))
        traces.append(
            {
                "direction": row.get("direction"),
                "app": row.get("app"),
                "content": row.get("content"),
                "originals_found": originals,
                "placeholders_found": placeholders,
            }
        )
        leaks.update(originals)
        if row.get("direction") == "prompt":
            prompt_contents.append(row.get("content"))
            prompt_placeholders.update(placeholders)
    # Missing traces may still be on their way (ingestion delay); the other problems will not fix themselves.
    pending = [f"no {d} trace for this operation yet" for d in ("prompt", "completion") if d not in {t["direction"] for t in traces}]
    problems: list[str] = []
    if prompt_contents and "masked" not in prompt_contents:
        problems.append("the prompt trace holds sizes only: log_content is false or pii_mode is off for this app")
    elif prompt_contents and (missing := sorted(set(PLACEHOLDERS) - prompt_placeholders)):
        problems.append(f"no placeholder for: {', '.join(missing)} (the detector missed it)")
    if leaks:
        problems.append(f"original values in the traces: {', '.join(sorted(leaks))}")
    return {
        "passed": not problems and not pending,
        "waiting": bool(pending) and not problems,
        "problems": problems + pending,
        "traces": traces,
    }


def query(runner: Runner, names: LabNames, operation_id: str, offset: str) -> list[dict[str, object]]:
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
            QUERY.format(operation_id=operation_id),
            "--output",
            "json",
        ]
    )
    return rows_from_answer(answer)


def main(argv: Sequence[str] | None = None, runner: Runner | None = None, sleep: Callable[[float], None] = time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--operation-id", required=True, help="T11's evidence operation_id (the W3C trace ID it sent)")
    parser.add_argument("--offset", default="1d")
    parser.add_argument("--wait-minutes", type=int, default=10)
    parser.add_argument("--poll-seconds", type=int, default=60)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    operation_id = args.operation_id.strip().lower()
    if not OPERATION_ID.match(operation_id):
        print("t11: --operation-id must be the 32 hex characters of T11's operation_id", file=sys.stderr)
        return 1
    runner = runner or Runner()
    names = LabNames(environment=args.environment, location=args.location)
    attempts = max(1, (args.wait_minutes * 60) // max(1, args.poll_seconds) + 1)
    verdict: dict[str, object] = {}
    try:
        for attempt in range(attempts):
            verdict = judge(query(runner, names, operation_id, args.offset))
            if not verdict["waiting"]:
                break
            if attempt < attempts - 1:
                print(f"no complete aiplz-content traces for {operation_id} yet; waiting {args.poll_seconds} s")
                sleep(args.poll_seconds)
    except CommandError as exc:
        print(f"t11: {exc}", file=sys.stderr)
        return 1
    result = "PASS" if verdict["passed"] else "FAIL"
    print(json.dumps({"test": "T11", "environment": args.environment, "operation_id": operation_id, "result": result, **verdict}, indent=2))
    return 0 if verdict["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
