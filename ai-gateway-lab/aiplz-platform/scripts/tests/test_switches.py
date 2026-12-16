"""The optional components' switches agree across the stacks that build them (ADR-048, ADR-051) and, when
aiplz-gateway-config sits next to this repository, with its environments/<env>/{apis,onboarding}.tfvars. A
half-switched environment would fail at apply (a stack looking up what another did not create) or at runtime (a
policy naming a logger that does not exist)."""

from __future__ import annotations

from pathlib import Path

import pytest

from pipeline_lib import ENVIRONMENTS, ENVIRONMENTS_DIR, SWITCHES, switch_problems, tfvars_bool, usage_pipeline_enabled


def test_the_committed_switches_agree() -> None:
    assert switch_problems() == []


def test_both_switches_are_off_in_the_lab() -> None:
    for env in ENVIRONMENTS:
        assert not usage_pipeline_enabled(env)
        for name, stacks in SWITCHES.items():
            assert all(tfvars_bool(ENVIRONMENTS_DIR / env / f"{s}.tfvars", name) is False for s in stacks), (env, name)


def write(root: Path, env: str, stack: str, text: str) -> None:
    (root / env).mkdir(parents=True, exist_ok=True)
    (root / env / f"{stack}.tfvars").write_text(text, encoding="utf-8")


def test_a_half_switched_environment_is_reported(tmp_path: Path) -> None:
    for stack in ("network", "ai-services", "gateway", "monitoring"):
        write(tmp_path, "dev", stack, "deid_enabled = false\nusage_pipeline_enabled = false\n")
    write(tmp_path, "dev", "monitoring", "# usage_pipeline_enabled = false in a comment does not count\nusage_pipeline_enabled = true\n")
    [problem] = switch_problems(tmp_path, ["dev"])
    assert problem.startswith("dev: usage_pipeline_enabled differs (network.tfvars false, monitoring.tfvars true, gateway.tfvars false)")


def test_a_missing_switch_is_reported(tmp_path: Path) -> None:
    for stack in ("network", "ai-services", "gateway", "monitoring"):
        write(tmp_path, "prod", stack, "deid_enabled = false\nusage_pipeline_enabled = false\n")
    write(tmp_path, "prod", "gateway", "deid_enabled = false\n")
    assert switch_problems(tmp_path, ["prod"]) == ["prod: no usage_pipeline_enabled in gateway.tfvars"]


@pytest.mark.parametrize("name", ["deid_enabled", "usage_pipeline_enabled"])
def test_gateway_config_agrees_with_the_platform(lab_root: Path, name: str) -> None:
    gwcfg = lab_root / "aiplz-gateway-config" / "environments"
    if not gwcfg.is_dir():
        pytest.skip("aiplz-gateway-config is not next to this repository")
    stack = SWITCHES[name][-1]
    for env in ENVIRONMENTS:
        platform = tfvars_bool(ENVIRONMENTS_DIR / env / f"{stack}.tfvars", name)
        for tfvars in ("apis", "onboarding"):
            assert tfvars_bool(gwcfg / env / f"{tfvars}.tfvars", name) == platform, (env, tfvars, name)
