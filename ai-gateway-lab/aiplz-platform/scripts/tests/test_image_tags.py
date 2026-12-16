from __future__ import annotations

import json

import pytest
from conftest import FakeRunner

import image_tags
from pipeline_lib import LabNames, Result

DIGEST_A = "sha256:" + "a" * 64
DIGEST_B = "sha256:" + "b" * 64
REGISTRY = "cragentstaabcde"
STAFF = image_tags.Agent("staff-assistant", "asst")
LEAVE = image_tags.Agent("leave-planner", "leave")


def registry(tags: dict[str, str]) -> FakeRunner:
    """A registry whose tags are keyed <repository>:<tag>."""

    def handler(args, env):
        if args[:4] == ["docker", "buildx", "imagetools", "inspect"]:
            key = args[4].split("/", 1)[1]
            if key in tags:
                return json.dumps({"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": tags[key]})
            return Result(1, "", f"ERROR: {args[4]}: not found")
        if args[:4] == ["docker", "buildx", "imagetools", "create"]:
            target = args[args.index("--tag") + 1]
            tags[target.split("/", 1)[1]] = args[-1].rsplit("@", 1)[1]
        return ""

    return FakeRunner(handler)


def outputs(out: str) -> dict[str, str]:
    return dict(line.removeprefix("output ").split("=", 1) for line in out.splitlines() if line.startswith("output "))


def test_digests_of_the_build_tag_one_per_agent(capsys) -> None:
    images = image_tags.cmd_digest(
        registry({"staff-assistant:1234": DIGEST_A, "leave-planner:1234": DIGEST_B}), REGISTRY, [STAFF, LEAVE], "1234"
    )
    assert images == {
        "staff-assistant": f"{REGISTRY}.azurecr.io/staff-assistant@{DIGEST_A}",
        "leave-planner": f"{REGISTRY}.azurecr.io/leave-planner@{DIGEST_B}",
    }
    out = outputs(capsys.readouterr().out)
    assert json.loads(out["images"]) == images
    assert out["ref_staff_assistant_asst"] == images["staff-assistant"]
    assert out["ref_leave_planner_leave"] == images["leave-planner"]
    assert out["runtimeEnabled"] == "true"


def test_missing_build_tag_fails() -> None:
    with pytest.raises(image_tags.TagNotFoundError):
        image_tags.cmd_digest(registry({}), REGISTRY, [STAFF], "1234")


def test_prod_falls_back_to_the_digest_dev_tested(capsys) -> None:
    images = image_tags.cmd_resolve(registry({"staff-assistant:env-dev": DIGEST_B}), REGISTRY, [STAFF], "env-prod", "env-dev")
    assert images["staff-assistant"].endswith(DIGEST_B)
    assert "using env-dev" in capsys.readouterr().err


def test_an_agent_without_a_tag_gets_no_image_while_the_others_run(capsys) -> None:
    images = image_tags.cmd_resolve(registry({"staff-assistant:env-dev": DIGEST_A}), REGISTRY, [STAFF, LEAVE], "env-dev", None)
    assert images == {"staff-assistant": f"{REGISTRY}.azurecr.io/staff-assistant@{DIGEST_A}", "leave-planner": ""}
    captured = capsys.readouterr()
    out = outputs(captured.out)
    assert out["ref_leave_planner_leave"] == ""
    assert out["runtimeEnabled"] == "true"
    assert "no image of leave-planner" in captured.err


def test_no_tag_yet_means_runtime_off(capsys) -> None:
    assert image_tags.cmd_resolve(registry({}), REGISTRY, [STAFF], "env-dev", None) == {"staff-assistant": ""}
    captured = capsys.readouterr()
    assert "output runtimeEnabled=false" in captured.out
    assert "runtime off" in captured.err


def test_move_points_the_agents_tag_at_the_exact_digest() -> None:
    tags = {"staff-assistant:env-dev": DIGEST_B}
    runner = registry(tags)
    image_tags.cmd_move(runner, REGISTRY, f"{REGISTRY}.azurecr.io/staff-assistant@{DIGEST_A}", "env-dev")
    create = next(a for a, _ in runner.calls if a[:4] == ["docker", "buildx", "imagetools", "create"])
    assert "--prefer-index=false" in create
    assert tags["staff-assistant:env-dev"] == DIGEST_A


def test_move_refuses_a_tag_reference_or_another_registry() -> None:
    with pytest.raises(ValueError, match="sha256"):
        image_tags.cmd_move(registry({}), REGISTRY, f"{REGISTRY}.azurecr.io/staff-assistant:latest", "env-dev")
    with pytest.raises(ValueError, match="workload's registry"):
        image_tags.cmd_move(registry({}), REGISTRY, f"otherregistry.azurecr.io/staff-assistant@{DIGEST_A}", "env-dev")


def test_move_without_an_image_moves_nothing() -> None:
    runner = registry({})
    assert image_tags.main(["move", "--suffix", "abcde", "--image", "", "--tag", "env-dev"], runner=runner) == 0
    assert runner.calls == []


def test_current_image_per_agent_or_none(capsys) -> None:
    def handler(args, env):
        if args[args.index("--name") + 1] == "ca-agent-sta-asst-dev":
            return f"{REGISTRY}.azurecr.io/staff-assistant@{DIGEST_A}\n"
        return Result(3, "", "(ResourceNotFound) The Resource was not found")

    runner = FakeRunner(handler)
    names = {a.name: LabNames(environment="dev", agent_code=a.code) for a in (STAFF, LEAVE)}
    images = image_tags.cmd_current(runner, names, [STAFF, LEAVE])
    assert images["staff-assistant"].endswith(DIGEST_A)
    assert images["leave-planner"] == ""
    shown = [a[a.index("--name") + 1] for a, _ in runner.calls]
    assert shown == ["ca-agent-sta-asst-dev", "ca-agent-sta-leave-dev"]
    assert "output runtimeEnabled=true" in capsys.readouterr().out


def test_agents_are_name_and_code() -> None:
    assert image_tags.parse_agents(["staff-assistant:asst"]) == [STAFF]
    for bad in (["staff-assistant"], ["staff-assistant:probe1234"]):
        with pytest.raises(ValueError, match="<name>:<code>"):
            image_tags.parse_agents(bad)
    with pytest.raises(ValueError, match="twice"):
        image_tags.parse_agents(["a:asst", "b:asst"])


def test_cli_resolve_uses_the_naming_module_registry() -> None:
    runner = registry({"staff-assistant:env-dev": DIGEST_A})
    assert (
        image_tags.main(["resolve", "--suffix", "abcde", "--environment", "prod", "--agents", "staff-assistant:asst"], runner=runner) == 0
    )
    login = runner.calls[0][0]
    assert login[:3] == ["az", "acr", "login"]
    assert login[login.index("--name") + 1] == REGISTRY
    inspected = [a[4] for a, _ in runner.calls if a[:4] == ["docker", "buildx", "imagetools", "inspect"]]
    assert inspected == [f"{REGISTRY}.azurecr.io/staff-assistant:env-prod", f"{REGISTRY}.azurecr.io/staff-assistant:env-dev"]


def test_cli_login_server(capsys) -> None:
    assert image_tags.main(["login-server", "--suffix", "abcde"]) == 0
    assert capsys.readouterr().out.strip() == f"{REGISTRY}.azurecr.io"
