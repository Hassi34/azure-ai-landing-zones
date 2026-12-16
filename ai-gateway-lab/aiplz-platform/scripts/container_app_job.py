#!/usr/bin/env python3
"""Start a Container Apps job, wait for its execution to finish, print its logs, fail unless it succeeded.

  container_app_job.py --agent-environment dev --agent staff-assistant --state-account staiplztf<sfx> \
      [--workload-code sta] [--state-container tfstate-agent-sta] [--state-key dev/infra.tfstate] [--timeout-minutes 15]
      one container agent's smoke-test job (ADR-052: a workload runs one job per container agent), named by the
      workload infra root's outputs agents[<agent>] (test_job_name, runtime_active) and resource_group_name, read
      from its state blob (no terraform init); logs from the landing zone's log-agent-<workload>-<env>-<region>;
      prints the onboarding values the guide asks for: landing_zone_attachment and onboarding[<agent>]
  container_app_job.py --name <job> --resource-group <rg> [--workspace <workspace>]
      any other Container Apps job

This is how the pipeline proves privacy from the inside (ADR-023): the Microsoft-hosted agent cannot reach the
private gateway, so it starts the in-VNet smoke-test job through Azure Resource Manager (brief §5.11) and reads the
result. Logs come from the landing zone's Log Analytics workspace (ADR-031); ingestion lags a few minutes, so they
are best effort: the execution status alone decides the result.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner, error, section, warning

TERMINAL = {"Succeeded", "Failed", "Stopped", "Degraded"}
# Container Apps console logs with logs_destination = log-analytics. The table is a custom log table: a column exists
# only after the first record that carries it arrives, so a plain `where ContainerJobName_s == ...` fails with SEM0100
# on a new workspace. column_ifexists keeps the query valid either way.
LOG_QUERY = (
    "ContainerAppConsoleLogs_CL "
    "| extend job_ = tostring(column_ifexists('ContainerJobName_s', '')), "
    "group_ = tostring(column_ifexists('ContainerGroupName_s', '')), line_ = tostring(column_ifexists('Log_s', '')) "
    "| where job_ == '{job}' or group_ startswith '{execution}' "
    "| project TimeGenerated, Log_s = line_ | order by TimeGenerated asc"
)


def state_outputs(runner: Runner, account: str, container: str, key: str) -> dict[str, object]:
    """Root outputs of a Terraform state blob (state format 4: {"outputs": {name: {"value": ...}}})."""
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "state.json"
        runner.run(
            [
                "az",
                "storage",
                "blob",
                "download",
                "--auth-mode",
                "login",
                "--account-name",
                account,
                "--container-name",
                container,
                "--name",
                key,
                "--file",
                str(target),
                "--output",
                "none",
            ]
        )
        state = json.loads(target.read_text(encoding="utf-8"))
    return {name: out.get("value") for name, out in (state.get("outputs") or {}).items()}


def job_from_outputs(outputs: dict[str, object], agent: str) -> tuple[str, str]:
    agents = outputs.get("agents")
    if not isinstance(agents, dict) or not isinstance(agents.get(agent), dict):
        raise RuntimeError(f"the infra state's agents output has no agent {agent!r} (the workload's agents map)")
    entry = agents[agent]
    if entry.get("kind") != "container":
        raise RuntimeError(f"{agent} is a {entry.get('kind')} agent: only container agents have a smoke-test job")
    if entry.get("runtime_active") is not True:
        raise RuntimeError(
            f"runtime_active of {agent} is not true in the infra state: no app and no smoke job (runtime off or no image digest)"
        )
    job, group = entry.get("test_job_name"), outputs.get("resource_group_name")
    if not job or not group:
        raise RuntimeError(f"the infra state has no test_job_name for {agent} or no resource_group_name")
    return str(job), str(group)


def onboarding_values(outputs: dict[str, object], agent: str) -> dict[str, object] | None:
    """The landing zone's attachment and the agent's onboarding values (guide steps 2.7/2.8), when the state has them."""
    found: dict[str, object] = {}
    if outputs.get("landing_zone_attachment") is not None:
        found["landing_zone_attachment (onboarding/<env>/landing-zones/<workload>.yaml)"] = outputs["landing_zone_attachment"]
    onboarding = outputs.get("onboarding")
    if isinstance(onboarding, dict) and onboarding.get(agent) is not None:
        found[f"onboarding/<env>/{agent}.yaml"] = onboarding[agent]
    return found or None


def start(runner: Runner, job: str, resource_group: str) -> str:
    started = runner.json(["az", "containerapp", "job", "start", "--name", job, "--resource-group", resource_group, "--output", "json"])
    if not isinstance(started, dict) or not started.get("name"):
        raise RuntimeError(f"az containerapp job start returned no execution name: {started!r}")
    return str(started["name"])


def status(runner: Runner, job: str, resource_group: str, execution: str) -> str:
    result = runner.json(
        [
            "az",
            "containerapp",
            "job",
            "execution",
            "show",
            "--name",
            job,
            "--resource-group",
            resource_group,
            "--job-execution-name",
            execution,
            "--output",
            "json",
        ]
    )
    props = (result or {}).get("properties", {}) if isinstance(result, dict) else {}
    return str(props.get("status", "Unknown"))


def wait(
    runner: Runner,
    job: str,
    resource_group: str,
    execution: str,
    *,
    timeout_seconds: int,
    poll_seconds: int,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> str:
    deadline = clock() + timeout_seconds
    last = ""
    while True:
        current = status(runner, job, resource_group, execution)
        if current != last:
            print(f"{execution}: {current}")
            last = current
        if current in TERMINAL:
            return current
        if clock() >= deadline:
            return "TimedOut"
        sleep(poll_seconds)


def parse_log_rows(answer: object) -> list[str]:
    """`az monitor log-analytics query` returns a list of row objects."""
    if not isinstance(answer, list):
        return []
    return [str(row.get("Log_s", "")) for row in answer if isinstance(row, dict)]


def print_logs(
    runner: Runner,
    job: str,
    resource_group: str,
    workspace: str,
    execution: str,
    *,
    wait_seconds: int,
    poll_seconds: int,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> bool:
    try:
        customer_id = runner.run(
            [
                "az",
                "monitor",
                "log-analytics",
                "workspace",
                "show",
                "--resource-group",
                resource_group,
                "--workspace-name",
                workspace,
                "--query",
                "customerId",
                "--output",
                "tsv",
            ]
        ).stdout.strip()
    except CommandError as exc:
        warning(f"could not read workspace {workspace}: {exc}")
        return False
    query = LOG_QUERY.format(job=job, execution=execution)
    deadline = clock() + wait_seconds
    while True:
        try:
            rows = parse_log_rows(
                runner.json(
                    ["az", "monitor", "log-analytics", "query", "--workspace", customer_id, "--analytics-query", query, "--output", "json"]
                )
            )
        except CommandError as exc:
            warning(f"log query failed: {exc}")
            return False
        if rows:
            section(f"logs of {execution}")
            for line in rows:
                print(line)
            return True
        if clock() >= deadline:
            warning(f"no logs for {execution} in {workspace} yet (ingestion lags); portal: the job, Execution history, Logs.")
            return False
        sleep(poll_seconds)


def main(argv: Sequence[str] | None = None, runner: Runner | None = None, sleep: Callable[[float], None] = time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--agent-environment", choices=list(ENVIRONMENTS), help="run that environment's smoke-test job")
    parser.add_argument("--agent", default="staff-assistant", help="the container agent whose smoke-test job runs: <name> or <name>:<code>")
    parser.add_argument("--workload-code", default="sta")
    parser.add_argument("--agent-code", default="asst", help="without --state-account: the agent's code, for its job name")
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--state-account", help="read the job's name from the infra state in this account")
    parser.add_argument("--state-container", default="tfstate-agent-sta")
    parser.add_argument("--state-key", help="default: <agent-environment>/infra.tfstate")
    parser.add_argument("--name", help="the Container Apps job")
    parser.add_argument("--resource-group")
    parser.add_argument("--workspace", help="Log Analytics workspace of the landing zone (same resource group)")
    parser.add_argument("--timeout-minutes", type=int, default=15)
    parser.add_argument("--poll-seconds", type=int, default=15)
    parser.add_argument("--log-wait-minutes", type=int, default=5)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    runner = runner or Runner()
    # The pipelines name an agent <name>:<code> (the workload's agent list); the state knows it by name.
    args.agent, _, code = args.agent.partition(":")
    args.agent_code = code or args.agent_code
    if args.agent_environment:
        try:
            names = LabNames(
                environment=args.agent_environment, location=args.location, workload_code=args.workload_code, agent_code=args.agent_code
            )
        except ValueError as exc:
            parser.error(str(exc))
        args.workspace = args.workspace or names.landing_zone_log_analytics_workspace
        if args.state_account:
            key = args.state_key or f"{args.agent_environment}/infra.tfstate"
            try:
                outputs = state_outputs(runner, args.state_account, args.state_container, key)
                values = onboarding_values(outputs, args.agent)
                if values is not None:
                    section(f"onboarding values of the landing zone and of {args.agent}")
                    print(json.dumps(values, indent=2))
                args.name, args.resource_group = job_from_outputs(outputs, args.agent)
            except (CommandError, RuntimeError, ValueError) as exc:
                error(f"container_app_job: {exc}")
                return 1
        else:
            args.name = args.name or names.test_job
            args.resource_group = args.resource_group or names.landing_zone_resource_group
    if not args.name or not args.resource_group:
        parser.error("give --agent-environment, or --name and --resource-group")
    try:
        section(f"start {args.name}")
        execution = start(runner, args.name, args.resource_group)
        final = wait(
            runner,
            args.name,
            args.resource_group,
            execution,
            timeout_seconds=args.timeout_minutes * 60,
            poll_seconds=args.poll_seconds,
            sleep=sleep,
        )
        if args.workspace:
            print_logs(
                runner,
                args.name,
                args.resource_group,
                args.workspace,
                execution,
                wait_seconds=args.log_wait_minutes * 60,
                poll_seconds=30,
                sleep=sleep,
            )
    except (CommandError, RuntimeError) as exc:
        error(f"container_app_job: {exc}")
        return 1
    if final != "Succeeded":
        error(f"{args.name} execution {execution} ended {final}")
        return 1
    print(f"{args.name} execution {execution} succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
