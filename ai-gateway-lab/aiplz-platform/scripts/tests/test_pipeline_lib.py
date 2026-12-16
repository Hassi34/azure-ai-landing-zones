from __future__ import annotations

import re

import pytest

from pipeline_lib import LOCATION_ABBREVIATIONS, LabNames, az_not_found, set_output, warning


def test_names_follow_the_naming_module() -> None:
    names = LabNames(environment="dev", suffix="ab12c")
    assert names.network_resource_group == "rg-aiplz-net-dev-eus2"
    assert names.gateway_resource_group == "rg-aiplz-gw-dev-eus2"
    assert names.monitoring_resource_group == "rg-aiplz-mon-dev-eus2"
    assert names.application_insights == "appi-aiplz-dev-eus2"
    assert names.apim == "apim-aiplz-dev-eus2-ab12c"
    assert names.apim_host == "apim-aiplz-dev-eus2-ab12c.azure-api.net"
    assert names.landing_zone_resource_group == "rg-agent-sta-dev-eus2"
    assert names.container_registry == "cragentstaab12c"
    assert names.container_app == "ca-agent-sta-asst-dev"
    assert names.test_job == "caj-agent-sta-asst-test-dev"
    assert names.agent_identity == "id-agent-sta-asst-dev-eus2"
    assert names.landing_zone_log_analytics_workspace == "log-agent-sta-dev-eus2"
    assert names.foundry_account == "aif-agent-sta-dev-eus2-ab12c"
    foundry = LabNames(environment="dev", suffix="ab12c", agent_code="fdry")
    assert foundry.foundry_project == "proj-agent-sta-fdry-dev"
    assert (
        foundry.foundry_project_endpoint
        == "https://aif-agent-sta-dev-eus2-ab12c.services.ai.azure.com/api/projects/proj-agent-sta-fdry-dev"
    )
    assert names.foundry_gateway_connection == "aiplz-gateway"
    assert names.log_analytics_workspace == "log-aiplz-dev-eus2"
    assert names.usage_function_app == "func-aiplz-usage-dev-eus2-ab12c"
    assert names.usage_table == "AiplzUsage_CL"


def test_agent_names_match_the_naming_module(lab_root) -> None:
    main_tf = (lab_root / "aiplz-platform" / "modules" / "naming" / "main.tf").read_text(encoding="utf-8")
    for line in (
        'container_app   = "ca-agent-${var.workload_code}-${code}-${local.env}"',
        'test_job        = "caj-agent-${var.workload_code}-${code}-test-${local.env}"',
        'identity        = "id-agent-${var.workload_code}-${code}-${local.env}-${local.region}"',
        'foundry_project = "proj-agent-${var.workload_code}-${code}-${local.env}"',
    ):
        assert line in main_tf


def test_usage_names_match_the_naming_module(lab_root) -> None:
    main_tf = (lab_root / "aiplz-platform" / "modules" / "naming" / "main.tf").read_text(encoding="utf-8")
    assert 'function_app             = "func-aiplz-usage-${local.env}-${local.region}-${local.suffix}"' in main_tf
    assert 'table                    = "AiplzUsage_CL"' in main_tf


def test_names_validate_inputs() -> None:
    with pytest.raises(ValueError, match="environment"):
        LabNames(environment="test")
    with pytest.raises(ValueError, match="suffix"):
        LabNames(environment="dev", suffix="UPPER")
    with pytest.raises(ValueError, match="needs the suffix"):
        _ = LabNames(environment="prod").apim
    with pytest.raises(ValueError, match="agent_code"):
        LabNames(environment="dev", agent_code="probe")
    with pytest.raises(ValueError, match="workload_code"):
        LabNames(environment="dev", workload_code="toolong7")


def test_region_map_matches_the_naming_module(lab_root) -> None:
    main_tf = (lab_root / "aiplz-platform" / "modules" / "naming" / "main.tf").read_text(encoding="utf-8")
    block = re.search(r"location_abbreviations\s*=\s*\{(.*?)\}", main_tf, re.DOTALL)
    assert block, "location_abbreviations not found in modules/naming/main.tf"
    pairs = dict(re.findall(r"(\w+)\s*=\s*\"(\w+)\"", block.group(1)))
    assert pairs == LOCATION_ABBREVIATIONS


def test_lab_state_tag_name_matches_the_naming_module(lab_root) -> None:
    main_tf = (lab_root / "aiplz-platform" / "modules" / "naming" / "main.tf").read_text(encoding="utf-8")
    assert 'lab_state_tag            = "lab-state"' in main_tf or re.search(r'lab_state_tag\s*=\s*"lab-state"', main_tf)


def test_logging_commands_only_in_pipelines(monkeypatch, capsys) -> None:
    set_output("isUp", True)
    warning("careful")
    out = capsys.readouterr()
    assert out.out == "output isUp=true\n"
    assert "WARNING: careful" in out.err
    monkeypatch.setenv("TF_BUILD", "True")
    set_output("isUp", False)
    warning("careful")
    out = capsys.readouterr().out
    assert "##vso[task.setvariable variable=isUp;isOutput=true]false" in out
    assert "##vso[task.logissue type=warning]careful" in out


@pytest.mark.parametrize(
    ("text", "expected"),
    [("(ResourceNotFound) The Resource 'x' was not found", True), ("AuthorizationFailed", False)],
)
def test_az_not_found(text: str, expected: bool) -> None:
    assert az_not_found(text) is expected
