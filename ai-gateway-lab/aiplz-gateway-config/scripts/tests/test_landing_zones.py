"""Landing zones (aiplz-platform ADR-052): one attachment file per agent workload, several agents per landing zone.

check_onboarding.py's landing-zone rules each have a passing and a failing case, the PHI boundary is tested both ways,
and the pipeline's view is proven: two agents sharing one landing zone give one landing-zone state, the only state that
owns peerings, so one VNet is peered once.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from check_onboarding import main
from conftest import LANDING_ZONE, REPO, VALID, write
from jsonschema import Draft202012Validator

SECOND_AGENT = (
    VALID.replace("app: staff-assistant", "app: leave-helper")
    .replace("id-agent-sta-asst-dev-eus2", "id-agent-sta-leave-dev-eus2")
    .replace("11111111-1111-4111-8111-111111111111", "33333333-3333-4333-8333-333333333333")
)
FOUNDRY = (
    VALID.replace("app: staff-assistant\n", "app: staff-assistant-foundry\nkind: foundry-project\n")
    .replace("id-agent-sta-asst-dev-eus2", "proj-agent-sta-fdry-dev")
    .replace("11111111-1111-4111-8111-111111111111", "55555555-5555-4555-8555-555555555555")
)


def run(repo: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = main([str(repo / "onboarding")])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def zone(boundary: str = "non-phi", owner: str = "grp-agent-sta-devs") -> str:
    return LANDING_ZONE.replace("data_boundary: non-phi", f"data_boundary: {boundary}").replace(
        "owner_group: grp-agent-sta-devs", f"owner_group: {owner}"
    )


def classified(text: str, classification: str) -> str:
    return text.replace("data_classification: confidential", f"data_classification: {classification}")


# --------------------------------------------------------------------------------------------- two agents, one VNet
def test_two_agents_sharing_one_landing_zone_pass(repo, capsys):
    write(repo, "dev/staff-assistant.yaml")
    write(repo, "dev/leave-helper.yaml", SECOND_AGENT)
    code, out = run(repo, capsys)
    assert code == 0, out
    assert "OK: 4 onboarding file(s) and 3 landing-zone file(s) checked." in out


def test_two_agents_sharing_one_landing_zone_get_one_peering(repo, capsys):
    """The pipeline runs stacks/landing-zone once per landing-zone file and stacks/onboarding once per agent file; only
    the landing-zone state holds peerings. Two agents in one landing zone therefore peer its VNet once."""
    write(repo, "dev/staff-assistant.yaml")
    write(repo, "dev/leave-helper.yaml", SECOND_AGENT)
    assert run(repo, capsys)[0] == 0

    deploy = (REPO / "pipelines" / "stages" / "deploy.yml").read_text(encoding="utf-8")
    instances = dict(re.findall(r"root: (stacks/[a-z-]+)\n(?:.*\n){1,8}?\s+instances: files:(.+)", deploy))
    assert instances == {
        "stacks/landing-zone": "onboarding/${{ parameters.environment }}/landing-zones/*.yaml",
        "stacks/onboarding": "onboarding/${{ parameters.environment }}/*.yaml",
    }
    # The same non-recursive glob as aiplz-platform scripts/terraform_stack.py present_files: <dir>/*<extension>.
    folder = repo / "onboarding" / "dev"
    landing_zone_states = sorted(p.stem for p in (folder / "landing-zones").glob("*.yaml") if p.is_file())
    agent_states = sorted(p.stem for p in folder.glob("*.yaml") if p.is_file())
    assert landing_zone_states == ["sta"]
    assert agent_states == ["leave-helper", "staff-assistant"]

    peering_owners = {
        str(tf.relative_to(REPO).parent)
        for tf in REPO.glob("*/*/*.tf")
        if tf.parts[-3] in ("stacks", "modules")
        and re.search(
            r'resource "azurerm_(virtual_network_peering|private_dns_zone_virtual_network_link)"', tf.read_text()
        )
    }
    assert peering_owners == {"modules/landing-zone-attachment"}
    module_callers = {
        str(tf.relative_to(REPO).parent)
        for tf in REPO.glob("stacks/*/*.tf")
        if 'source = "../../modules/landing-zone-attachment"' in tf.read_text()
    }
    assert module_callers == {"stacks/landing-zone"}
    attachment = (REPO / "modules" / "landing-zone-attachment" / "main.tf").read_text(encoding="utf-8")
    assert len(re.findall(r'resource "azurerm_virtual_network_peering"', attachment)) == 2  # one per direction
    assert "for_each" not in attachment and "count" not in attachment  # never per agent


# --------------------------------------------------------------------------------------------- the PHI boundary
@pytest.mark.parametrize(
    ("classification", "boundary", "allowed"),
    [
        ("highly_confidential", "phi", True),
        ("highly_confidential", "non-phi", False),
        ("confidential", "phi", False),
        ("confidential", "non-phi", True),
        ("general", "phi", False),
        ("public", "non-phi", True),
    ],
)
def test_the_phi_boundary_holds_both_ways(repo, capsys, classification, boundary, allowed):
    write(repo, "dev/landing-zones/sta.yaml", zone(boundary))
    write(repo, "dev/staff-assistant.yaml", classified(VALID, classification))
    code, out = run(repo, capsys)
    assert (code == 0) == allowed, out
    if not allowed:
        assert (
            f"data_protection/data_classification: {classification} data may not run in landing zone sta, whose "
            f"data_boundary is {boundary}" in out
        )
        assert "PHI and non-PHI agents never share a landing zone (ADR-052)" in out
        assert "FAILED: 1 problem(s)" in out


def test_phi_and_non_phi_agents_never_share_a_landing_zone(repo, capsys):
    write(repo, "dev/landing-zones/sta.yaml", zone("phi"))
    write(
        repo,
        "dev/clinical-notes.yaml",
        classified(SECOND_AGENT, "highly_confidential").replace("leave-helper", "clinical-notes"),
    )
    write(repo, "dev/staff-assistant.yaml")  # confidential: the non-PHI side
    code, out = run(repo, capsys)
    assert code == 1
    assert "onboarding/dev/staff-assistant.yaml" in out and "confidential data may not run in landing zone sta" in out
    assert "clinical-notes.yaml: data_protection" not in out


def test_a_foundry_project_meets_its_landing_zones_boundary(repo, capsys):
    text = classified(FOUNDRY, "highly_confidential")
    write(repo, "dev/staff-assistant-foundry.yaml", text)
    code, out = run(repo, capsys)
    assert code == 1
    assert "highly_confidential data may not run in landing zone sta, whose data_boundary is non-phi" in out


# --------------------------------------------------------------------------------------------- the agent's reference
def test_two_foundry_projects_share_their_landing_zone(repo, capsys):
    # ADR-053: a Foundry project names its landing zone (its Foundry account holds the project); its caller is the project.
    write(repo, "dev/staff-assistant-foundry.yaml", FOUNDRY)
    write(
        repo,
        "dev/other-foundry.yaml",
        FOUNDRY.replace("staff-assistant-foundry", "other-foundry")
        .replace("proj-agent-sta-fdry-dev", "proj-agent-sta-othr-dev")
        .replace("55555555-5555-4555-8555-555555555555", "66666666-6666-4666-8666-666666666666"),
    )
    code, out = run(repo, capsys)
    assert code == 0, out


def test_an_agent_needs_its_landing_zone_file(repo, capsys):
    write(repo, "dev/staff-assistant.yaml")
    (repo / "onboarding" / "dev" / "landing-zones" / "sta.yaml").unlink()
    code, out = run(repo, capsys)
    assert code == 1
    assert "landing_zone: sta has no file onboarding/dev/landing-zones/sta.yaml" in out
    assert "keep that file while any agent names it (ADR-052)" in out


def test_removing_a_landing_zone_nobody_names_is_fine(repo, capsys):
    (repo / "onboarding" / "dev" / "landing-zones" / "sta.yaml").unlink()
    code, out = run(repo, capsys)
    assert code == 0, out


def test_an_agent_has_its_landing_zones_owner(repo, capsys):
    write(repo, "dev/landing-zones/sta.yaml", zone(owner="grp-agent-hr-devs"))
    write(repo, "dev/staff-assistant.yaml")
    code, out = run(repo, capsys)
    assert code == 1
    assert (
        "owner_group: grp-agent-sta-devs differs from landing zone sta's grp-agent-hr-devs: one workload, one owner"
        in out
    )


def test_a_landing_zone_name_that_is_not_a_workload_code_is_refused(repo, capsys):
    write(repo, "dev/staff-assistant.yaml", VALID.replace("landing_zone: sta", "landing_zone: staff-assistant"))
    code, out = run(repo, capsys)
    assert code == 1
    assert "landing_zone: 'staff-assistant' does not match" in out


# --------------------------------------------------------------------------------------------- the landing-zone file
@pytest.mark.parametrize(
    ("relative", "text", "expected"),
    [
        ("dev/landing-zones/sta.yaml", LANDING_ZONE.replace("env: dev", "env: prod"), "env must equal the folder"),
        ("dev/landing-zones/hr.yaml", LANDING_ZONE, "landing_zone must equal the file name"),
        (
            "dev/landing-zones/sta.yaml",
            zone("confidential"),
            "data_boundary: 'confidential' is not one of ['phi', 'non-phi']",
        ),
        (
            "dev/landing-zones/sta.yaml",
            LANDING_ZONE + "agents: [staff-assistant]\n",
            "Additional properties are not allowed",
        ),
        ("dev/landing-zones/sta.yaml", zone(owner="Staff Team"), "owner_group: 'Staff Team' does not match"),
        (
            "dev/landing-zones/sta.yaml",
            LANDING_ZONE.split("network:")[0],
            "(file): 'network' is a required property",
        ),
        (
            "dev/landing-zones/sta.yaml",
            LANDING_ZONE.replace("22222222-2222-4222-8222-000000000001", "00000000-0000-0000-0000-000000000000"),
            "placeholder subscription",
        ),
        ("dev/landing-zones/sta.yml", LANDING_ZONE, "only <landing_zone>.yaml files belong in landing-zones/"),
        ("dev/landing-zones/sta.yaml", "landing_zone: [unclosed\n", "not valid YAML"),
    ],
)
def test_each_landing_zone_rule_rejects_a_bad_file(repo, capsys, relative, text, expected):
    write(repo, relative, text)
    code, out = run(repo, capsys)
    assert code == 1
    assert expected in out


def test_one_vnet_is_named_by_one_landing_zone_file(repo, capsys):
    write(
        repo,
        "dev/landing-zones/hr.yaml",
        zone(owner="grp-agent-hr-devs").replace("landing_zone: sta", "landing_zone: hr"),
    )
    code, out = run(repo, capsys)
    assert code == 1
    assert "is named by more than one landing-zone file: hr, sta" in out


def test_another_landing_zone_with_its_own_vnet_passes(repo, capsys):
    write(
        repo,
        "dev/landing-zones/hr.yaml",
        zone(owner="grp-agent-hr-devs")
        .replace("landing_zone: sta", "landing_zone: hr")
        .replace("agent-sta", "agent-hr"),
    )
    code, out = run(repo, capsys)
    assert code == 0, out


def test_the_landing_zone_schema_and_its_example():
    schema = json.loads((REPO / "onboarding" / "landing-zone.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert schema["required"] == ["landing_zone", "env", "owner_group", "data_boundary", "network"]
    assert schema["properties"]["data_boundary"]["enum"] == ["phi", "non-phi"]
    example = REPO / "onboarding" / "examples" / "landing-zones" / "sta.yaml"
    assert example.is_file()
    agent_schema = json.loads((REPO / "onboarding" / "schema.json").read_text(encoding="utf-8"))
    # The workload code has one pattern in both schemas (and in aiplz-platform's bootstrap agent_workloads keys).
    assert agent_schema["properties"]["landing_zone"]["pattern"] == schema["properties"]["landing_zone"]["pattern"]
