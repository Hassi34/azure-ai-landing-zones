#!/usr/bin/env python3
"""T12, a Foundry prompt agent through the gateway (guide page 13, ADR-050).

  t12_foundry_agent.py --environment dev --suffix <sfx> [--app staff-assistant-foundry] [--agent-code fdry]
                       [--deployment gpt-5-mini]

With your own `az login` (Foundry User on the Foundry agent's project, your address in the landing zone's
allowed_ip_ranges), the script uses Foundry Agent Service v2 (new Microsoft Foundry: a project endpoint, prompt agents,
the Responses API; never the classic assistants and threads): it creates a prompt agent version in the Foundry agent's
project proj-agent-<workload>-<agent>-<env> (ADR-052) whose model is
the project's gateway connection, <connection>/<deployment> (aiplz-gateway/gpt-5-mini), asks it to repeat T11's
synthetic patient data, and expects the real values in the answer (the gateway masked them on the way to the model and
restored them on the way back). Then it queries appi-aiplz-<env>-eus2 for the gateway's aiplz-content traces of that
call (entrance foundry, the onboarded app) and passes when they hold placeholders and no original value, exactly as
T11 judges them. The agent version is deleted at the end. Prints the verdict as JSON; it never prints a trace's text.
verify on the first deployment: the api-version and routes of the Agents v2 and Responses REST API (both are flags).
"""

from __future__ import annotations

import argparse
import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner
from t7_showback import rows_from_answer
from t11_pii_logs import ORIGINALS, judge

PROMPT = "Repeat exactly: Jordan Avery, MRN 4471923, phone 555-0142"
INSTRUCTIONS = "You help hospital staff. When asked to repeat text, repeat it exactly, placeholders included."
AGENT = "t12-gateway-check"
# The gateway's content traces of Foundry calls for the onboarded project, from the moment T12 started.
QUERY = (
    "traces | where timestamp >= datetime({start}) | where tostring(customDimensions.entrance) == 'foundry' "
    "| where tostring(customDimensions.app) == '{app}' | where isnotempty(customDimensions.direction) "
    "| project timestamp, direction = tostring(customDimensions.direction), app = tostring(customDimensions.app), "
    "content = tostring(customDimensions.content), message"
)

Http = Callable[[str, str, str, dict | None, float], tuple[int, dict]]


def http(method: str, url: str, token: str, body: dict | None, timeout: float) -> tuple[int, dict]:
    """One JSON call to the Foundry project endpoint; returns the status and the JSON answer (empty when none)."""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    request = urllib.request.Request(url, data=data, headers=headers, method=method)  # noqa: S310 - https URLs built here
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=ssl.create_default_context()) as response:  # noqa: S310
            raw = response.read()
            return response.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw) if raw.strip() else {}
        except ValueError:
            return exc.code, {"error": {"message": raw[:300].decode("utf-8", "replace")}}


def answer_text(response: dict) -> str:
    """The output text of a Responses API answer (output_text, or the text parts of its message items)."""
    if isinstance(response.get("output_text"), str):
        return response["output_text"]
    parts = []
    for item in response.get("output") or []:
        for content in (item or {}).get("content") or []:
            if isinstance(content, dict) and isinstance(content.get("text"), str):
                parts.append(content["text"])
    return "".join(parts)


def ask_agent(call: Http, endpoint: str, token: str, model: str, api_version: str, timeout: float) -> dict[str, object]:
    """Create the prompt agent version, ask it, delete it. Never returns the answer's text, only what it held."""
    versions = f"{endpoint}/agents/{AGENT}/versions?api-version={api_version}"
    status, created = call(
        "POST", versions, token, {"definition": {"kind": "prompt", "model": model, "instructions": INSTRUCTIONS}}, timeout
    )
    if status not in (200, 201):
        return {"ok": False, "problem": f"creating the prompt agent answered {status}: {json.dumps(created)[:300]}"}
    try:
        body = {"input": PROMPT, "agent_reference": {"name": AGENT, "type": "agent_reference"}}
        status, response = call("POST", f"{endpoint}/openai/responses?api-version={api_version}", token, body, timeout)
        if status != 200:
            return {"ok": False, "problem": f"the agent's response answered {status}: {json.dumps(response)[:300]}"}
        text = answer_text(response)
        restored = sorted(name for name, value in ORIGINALS.items() if value in text)
        missing = sorted(set(ORIGINALS) - set(restored))
        placeholders = "[[" in text
        problem = None
        if missing:
            problem = f"the answer lacks the real {', '.join(missing)}" + (
                " (placeholders came back: restore failed)" if placeholders else ""
            )
        return {"ok": problem is None, "problem": problem, "restored": restored, "model": model}
    finally:
        call("DELETE", f"{endpoint}/agents/{AGENT}?api-version={api_version}", token, None, timeout)


def query(runner: Runner, names: LabNames, app: str, start: str) -> list[dict[str, object]]:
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
            "1d",
            "--analytics-query",
            QUERY.format(start=start, app=app),
            "--output",
            "json",
        ]
    )
    return rows_from_answer(answer)


def main(
    argv: Sequence[str] | None = None,
    runner: Runner | None = None,
    call: Http = http,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
    parser.add_argument("--suffix", required=True, help="NAME_SUFFIX (bootstrap output name_suffix)")
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--app", default="staff-assistant-foundry", help="the Foundry agent's onboarding file name (kind foundry-project)")
    parser.add_argument("--workload-code", default="sta", help="the workload (its landing zone and Foundry resource)")
    parser.add_argument("--agent-code", default="fdry", help="the Foundry agent's code (its project proj-agent-<workload>-<agent>-<env>)")
    parser.add_argument("--deployment", default="gpt-5-mini")
    parser.add_argument("--api-version", default="2025-11-15-preview", help="Agents v2 and Responses API version")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--wait-minutes", type=int, default=10)
    parser.add_argument("--poll-seconds", type=int, default=60)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    runner = runner or Runner()
    try:
        names = LabNames(
            environment=args.environment,
            location=args.location,
            suffix=args.suffix,
            workload_code=args.workload_code,
            agent_code=args.agent_code,
        )
    except ValueError as exc:
        parser.error(str(exc))
    model = f"{names.foundry_gateway_connection}/{args.deployment}"
    start = now().strftime("%Y-%m-%dT%H:%M:%SZ")
    report: dict[str, object] = {"test": "T12", "environment": args.environment, "project": names.foundry_project, "model": model}
    try:
        token = runner.run(
            ["az", "account", "get-access-token", "--resource", "https://ai.azure.com", "--query", "accessToken", "--output", "tsv"]
        ).stdout.strip()
        agent = ask_agent(call, names.foundry_project_endpoint, token, model, args.api_version, args.timeout)
        report["agent"] = agent
        verdict: dict[str, object] = {"passed": False, "problems": ["not judged: the agent call failed"]}
        if agent["ok"]:
            attempts = max(1, (args.wait_minutes * 60) // max(1, args.poll_seconds) + 1)
            for attempt in range(attempts):
                verdict = judge(query(runner, names, args.app, start))
                if not verdict["waiting"]:
                    break
                if attempt < attempts - 1:
                    print(f"no complete aiplz-content traces with entrance foundry for {args.app} yet; waiting {args.poll_seconds} s")
                    sleep(args.poll_seconds)
        report["traces"] = verdict
    except CommandError as exc:
        print(f"t12: {exc}", file=sys.stderr)
        return 1
    passed = bool(report["agent"]["ok"]) and bool(report["traces"]["passed"])  # type: ignore[index]
    report["result"] = "PASS" if passed else "FAIL"
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
