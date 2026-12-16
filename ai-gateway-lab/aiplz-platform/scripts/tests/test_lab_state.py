from __future__ import annotations

import pytest
from conftest import FakeRunner

import lab_state
from pipeline_lib import LabNames

RG_ID = "/subscriptions/0000/resourceGroups/rg-aiplz-net-dev-eus2"


def group(state: str | None) -> FakeRunner:
    def handler(args, env):
        if args[:3] == ["az", "group", "show"]:
            tags = {} if state is None else {"lab-state": state}
            return {"id": RG_ID, "tags": tags}
        return ""

    return FakeRunner(handler)


@pytest.mark.parametrize(("state", "expected"), [("up", "up"), ("down", "down"), ("UP", "up"), (None, "down"), ("maybe", "down")])
def test_anything_but_up_is_down(state, expected) -> None:
    assert lab_state.read_state(group(state), LabNames(environment="dev"))[0] == expected


def test_gate_up_sets_is_up(monkeypatch, capsys) -> None:
    monkeypatch.setenv("TF_BUILD", "True")
    assert lab_state.gate(group("up"), LabNames(environment="dev"), force=False) is True
    out = capsys.readouterr().out
    assert "isOutput=true]true" in out
    assert "logissue" not in out


def test_gate_down_warns_and_sets_false(monkeypatch, capsys) -> None:
    monkeypatch.setenv("TF_BUILD", "True")
    assert lab_state.gate(group("down"), LabNames(environment="prod"), force=False) is False
    out = capsys.readouterr().out
    assert "##vso[task.logissue type=warning]prod is down" in out
    assert "Run lab-up with environment prod" in out
    assert "isOutput=true]false" in out


def test_force_treats_down_as_up(monkeypatch, capsys) -> None:
    monkeypatch.setenv("TF_BUILD", "True")
    assert lab_state.gate(group("down"), LabNames(environment="dev"), force=True) is True
    assert "force=true" in capsys.readouterr().out


def test_set_merges_the_tag_on_the_network_group() -> None:
    runner = group("down")
    lab_state.write_state(runner, LabNames(environment="dev"), "up")
    update = runner.commands("az")[-1]
    assert update[:3] == ["az", "tag", "update"]
    assert update[update.index("--resource-id") + 1] == RG_ID
    assert update[update.index("--operation") + 1] == "Merge"
    assert update[update.index("--tags") + 1] == "lab-state=up"


def test_cli_get(capsys) -> None:
    assert lab_state.main(["get", "--environment", "dev"], runner=group("up")) == 0
    assert capsys.readouterr().out.strip() == "up"


def test_cli_reports_az_failures() -> None:
    from pipeline_lib import Result

    runner = FakeRunner(lambda args, env: Result(1, "", "AuthorizationFailed"))
    assert lab_state.main(["gate", "--environment", "dev"], runner=runner) == 1
