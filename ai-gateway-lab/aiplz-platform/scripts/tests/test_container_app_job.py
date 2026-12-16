from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import FakeRunner

import container_app_job as caj


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def statuses(*values: str) -> FakeRunner:
    queue = list(values)

    def handler(args, env):
        if "execution" in args and "show" in args:
            return {"properties": {"status": queue.pop(0) if len(queue) > 1 else queue[0]}}
        return ""

    return FakeRunner(handler)


def test_wait_until_a_terminal_status() -> None:
    clock = Clock()
    final = caj.wait(
        statuses("Running", "Running", "Succeeded"),
        "job",
        "rg",
        "job-1",
        timeout_seconds=600,
        poll_seconds=15,
        sleep=clock.sleep,
        clock=clock,
    )
    assert final == "Succeeded"
    assert clock.now == 30


def test_wait_times_out() -> None:
    clock = Clock()
    final = caj.wait(statuses("Running"), "job", "rg", "job-1", timeout_seconds=60, poll_seconds=15, sleep=clock.sleep, clock=clock)
    assert final == "TimedOut"


def agent(name: str, code: str, *, runtime: bool = True, kind: str = "container") -> dict:
    return {
        "kind": kind,
        "code": code,
        "runtime_active": runtime and kind == "container",
        "test_job_name": f"caj-agent-sta-{code}-test-dev" if runtime and kind == "container" else None,
    }


def test_job_names_come_from_the_infra_outputs_per_agent() -> None:
    outputs = {
        "agents": {"staff-assistant": agent("staff-assistant", "asst"), "leave-planner": agent("leave-planner", "leave")},
        "resource_group_name": "rg-agent-sta-dev-eus2",
    }
    assert caj.job_from_outputs(outputs, "staff-assistant") == ("caj-agent-sta-asst-test-dev", "rg-agent-sta-dev-eus2")
    assert caj.job_from_outputs(outputs, "leave-planner") == ("caj-agent-sta-leave-test-dev", "rg-agent-sta-dev-eus2")
    with pytest.raises(RuntimeError, match="runtime_active"):
        caj.job_from_outputs({**outputs, "agents": {"staff-assistant": agent("staff-assistant", "asst", runtime=False)}}, "staff-assistant")
    with pytest.raises(RuntimeError, match="no agent"):
        caj.job_from_outputs(outputs, "ward-rota")
    with pytest.raises(RuntimeError, match="only container agents"):
        caj.job_from_outputs({**outputs, "agents": {"helper": agent("helper", "help", kind="foundry")}}, "helper")


def state_runner(outputs: dict, final: str) -> FakeRunner:
    def handler(args, env):
        if args[:4] == ["az", "storage", "blob", "download"]:
            state = {"version": 4, "outputs": {k: {"value": v, "type": "string"} for k, v in outputs.items()}}
            Path(args[args.index("--file") + 1]).write_text(json.dumps(state), encoding="utf-8")
            return ""
        if args[:4] == ["az", "containerapp", "job", "start"]:
            return {"name": "caj-agent-sta-asst-test-dev-abc12", "id": "x"}
        if "execution" in args:
            return {"properties": {"status": final}}
        if "workspace" in args and "show" in args:
            return "00000000-0000-0000-0000-000000000000"
        if "query" in args:
            return [{"TimeGenerated": "t", "Log_s": '{"result": "pass"}'}]
        return ""

    return FakeRunner(handler)


OUTPUTS = {
    "runtime_active": True,
    "agents": {"staff-assistant": agent("staff-assistant", "asst"), "leave-planner": agent("leave-planner", "leave")},
    "resource_group_name": "rg-agent-sta-dev-eus2",
    "landing_zone_attachment": {"landing_zone": "sta", "network": {"vnet_id": "/subscriptions/x/vnet-agent-sta-dev-eus2"}},
    "onboarding": {
        "staff-assistant": {"app": "staff-assistant", "callers": [{"object_id": "11111111-1111-1111-1111-111111111111"}]},
        "leave-planner": {"app": "leave-planner", "callers": [{"object_id": "22222222-2222-2222-2222-222222222222"}]},
    },
}


def test_main_runs_the_agents_job_named_by_the_state(capsys) -> None:
    runner = state_runner(OUTPUTS, "Succeeded")
    code = caj.main(
        ["--agent-environment", "dev", "--agent", "staff-assistant", "--state-account", "staiplztfabcde"],
        runner=runner,
        sleep=lambda s: None,
    )
    assert code == 0
    start = next(a for a, _ in runner.calls if a[:4] == ["az", "containerapp", "job", "start"])
    assert start[start.index("--name") + 1] == "caj-agent-sta-asst-test-dev"
    download = next(a for a, _ in runner.calls if a[:4] == ["az", "storage", "blob", "download"])
    assert download[download.index("--name") + 1] == "dev/infra.tfstate"
    assert download[download.index("--container-name") + 1] == "tfstate-agent-sta"
    out = capsys.readouterr().out
    assert "11111111-1111-1111-1111-111111111111" in out  # the agent's onboarding values for the pull request
    assert "22222222-2222-2222-2222-222222222222" not in out  # not another agent's
    assert "vnet-agent-sta-dev-eus2" in out  # the landing zone's attachment values
    assert '{"result": "pass"}' in out


def test_main_runs_the_second_agents_own_job() -> None:
    runner = state_runner(OUTPUTS, "Succeeded")
    code = caj.main(
        ["--agent-environment", "dev", "--agent", "leave-planner:leave", "--state-account", "a"], runner=runner, sleep=lambda s: None
    )
    assert code == 0
    start = next(a for a, _ in runner.calls if a[:4] == ["az", "containerapp", "job", "start"])
    assert start[start.index("--name") + 1] == "caj-agent-sta-leave-test-dev"


def test_main_fails_on_a_failed_execution() -> None:
    assert (
        caj.main(["--agent-environment", "dev", "--state-account", "a"], runner=state_runner(OUTPUTS, "Failed"), sleep=lambda s: None) == 1
    )


def test_main_fails_when_the_runtime_is_off() -> None:
    runner = state_runner(
        {**OUTPUTS, "runtime_active": False, "agents": {"staff-assistant": agent("staff-assistant", "asst", runtime=False)}}, "Succeeded"
    )
    assert caj.main(["--agent-environment", "dev", "--state-account", "a"], runner=runner, sleep=lambda s: None) == 1


def test_log_rows() -> None:
    assert caj.parse_log_rows([{"Log_s": "a"}, {"Log_s": "b"}, "junk"]) == ["a", "b"]
    assert caj.parse_log_rows({"tables": []}) == []


def test_log_query_survives_columns_that_do_not_exist_yet() -> None:
    # A new workspace has no ContainerJobName_s column until the first job log arrives (SEM0100).
    import container_app_job as caj

    query = caj.LOG_QUERY.format(job="caj-agent-sta-asst-test-dev", execution="caj-agent-sta-asst-test-dev-abc12")
    for column in ("ContainerJobName_s", "ContainerGroupName_s", "Log_s"):
        assert f"column_ifexists('{column}', '')" in query
    assert "where ContainerJobName_s" not in query
