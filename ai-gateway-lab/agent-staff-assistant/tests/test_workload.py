"""The workload's agents are declared in four places that must agree (aiplz-platform ADR-052):

- infra/agents.tf, the `agents` map's default: every agent, its kind and its code;
- agents/<name>/: one folder per container agent (its Dockerfile, package, smoke package and unit tests);
- pipelines/stages/build.yml and pipelines/stages/deploy.yml, the `agents` parameter: every container agent as
  <name>:<code> (Azure Pipelines expands one image, smoke test and promotion per entry at compile time, so the list
  cannot be read from the infra map).

A container agent missing from one of them would be built but never deployed, or deployed without a smoke test.
Standard library only: `make test` runs it with pytest, CI's agent_build stage with `python3 tests/test_workload.py`.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = re.compile(r"^(?P<name>[a-z][a-z0-9]*(?:-[a-z0-9]+)*):(?P<code>[a-z][a-z0-9]{1,7})$")


def infra_agents() -> dict[str, dict[str, str]]:
    """name -> {kind, code} from the default of variable "agents" in infra/agents.tf (comment lines ignored)."""
    text = (ROOT / "infra" / "agents.tf").read_text(encoding="utf-8")
    block = text[text.index("  default = {") : text.index("\n  }\n", text.index("  default = {"))]
    lines = [line for line in block.splitlines()[1:] if not line.strip().startswith("#")]
    found: dict[str, dict[str, str]] = {}
    current = None
    for line in lines:
        start = re.match(r"^    ([a-z][a-z0-9-]*) = \{$", line)
        if start:
            current = found.setdefault(start[1], {})
            continue
        attribute = re.match(r'^\s+(kind|code)\s*=\s*"([^"]+)"', line)
        if attribute and current is not None:
            current[attribute[1]] = attribute[2]
    return found


def pipeline_agents(template: str) -> list[str]:
    """The default of the template's `agents` parameter: a block list of quoted <name>:<code> strings."""
    text = (ROOT / "pipelines" / "stages" / template).read_text(encoding="utf-8")
    block = re.search(r"^  - name: agents\n    type: object\n    default:\n((?:      - .*\n)+)", text, re.MULTILINE)
    assert block, f"{template}: no agents parameter with a default list"
    return [line.strip()[2:].strip().strip('"') for line in block[1].splitlines()]


def container_folders() -> set[str]:
    return {p.parent.name for p in (ROOT / "agents").glob("*/Dockerfile")}


def test_infra_declares_the_staff_assistant_as_a_container_agent() -> None:
    agents = infra_agents()
    assert agents["staff-assistant"] == {"kind": "container", "code": "asst"}
    codes = [a["code"] for a in agents.values()]
    assert len(set(codes)) == len(codes)
    assert all(re.fullmatch(r"[a-z][a-z0-9]{1,7}", c) and c != "probe" for c in codes)


def test_pipeline_agent_lists_match_the_infra_map() -> None:
    expected = sorted(f"{name}:{a['code']}" for name, a in infra_agents().items() if a["kind"] == "container")
    for template in ("build.yml", "deploy.yml"):
        listed = pipeline_agents(template)
        assert all(AGENT.match(entry) for entry in listed), (template, listed)
        assert sorted(listed) == expected, template


def test_both_pipeline_lists_are_the_same() -> None:
    assert pipeline_agents("build.yml") == pipeline_agents("deploy.yml")


def test_every_container_agent_has_its_folder_and_only_those() -> None:
    expected = {name for name, a in infra_agents().items() if a["kind"] == "container"}
    assert container_folders() == expected


def test_every_container_agent_folder_follows_the_workload_contract() -> None:
    for name in sorted(container_folders()):
        folder = ROOT / "agents" / name
        for required in ("Dockerfile", ".dockerignore", "pyproject.toml", "requirements.txt", "requirements-dev.txt"):
            assert (folder / required).is_file(), (name, required)
        assert (folder / "smoke" / "__main__.py").is_file(), (
            name
        )  # the job runs `python -m smoke` from the agent's image
        assert any((folder / "tests").glob("test_*.py")), name
        project = tomllib.loads((folder / "pyproject.toml").read_text(encoding="utf-8"))
        assert project["project"]["name"] == name  # the folder, the image repository and the onboarding file name
        dockerfile = (folder / "Dockerfile").read_text(encoding="utf-8")
        assert "EXPOSE 8080" in dockerfile, name  # infra/container-agents.tf: ingress and probes on 8080
        assert "COPY smoke /srv/smoke" in dockerfile, name  # one image for the agent and its smoke job (ADR-044)
        assert re.search(r"^USER 10001$", dockerfile, re.MULTILINE), name
        assert "!smoke/" in (folder / ".dockerignore").read_text(encoding="utf-8"), name


def test_no_pipeline_passes_a_boolean_as_a_terraform_variable() -> None:
    # A "false" in a unit's env goes through the platform template's object parameter and reaches Terraform as "False",
    # which Terraform refuses as a bool (agent-staff-assistant-down failed so, 2026-12-15 and -16). Booleans come from
    # a variable's default or a lowercase runtime value ($(...)), never from a literal in the YAML.
    literal = re.compile(r"^\s*TF_VAR_\w+:\s*\W?(true|false)\W?\s*(#.*)?$", re.IGNORECASE | re.MULTILINE)
    for path in sorted((ROOT / "pipelines").rglob("*.yml")):
        found = literal.findall(path.read_text(encoding="utf-8"))
        assert not found, (path.name, found)


def test_down_mode_leaves_runtime_enabled_to_its_default() -> None:
    variables = (ROOT / "infra" / "variables.tf").read_text(encoding="utf-8")
    block = variables[variables.index('variable "runtime_enabled"') :]
    block = block[: block.index("\n}\n")]
    assert re.search(r"^\s*default\s*=\s*false\s*$", block, re.MULTILINE), "runtime_enabled must default to false (off)"
    deploy = (ROOT / "pipelines" / "stages" / "deploy.yml").read_text(encoding="utf-8")
    down = deploy[deploy.index("title: terraform apply infra with runtime_enabled=false") :]
    code = [line for line in down.splitlines() if not line.strip().startswith("#")]
    passed = [line for line in code if "TF_VAR_runtime_enabled" in line]
    assert not passed, "the down unit must leave runtime_enabled to its default"


if __name__ == "__main__":
    checks = [f for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for check in checks:
        check()
    print(f"OK: {len(checks)} workload checks")
    sys.exit(0)
