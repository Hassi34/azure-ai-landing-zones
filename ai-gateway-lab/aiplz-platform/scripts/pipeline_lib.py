"""Shared helpers of the pipeline scripts: running external commands, Azure DevOps logging commands and lab names.

Python 3 standard library only, so every script runs on a Microsoft-hosted agent without installing anything.
Names repeat the naming module (modules/naming/main.tf, ADR-020); scripts/tests/test_pipeline_lib.py checks that the
two agree.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

ENVIRONMENTS = ("dev", "prod")
LAB_STATE_TAG = "lab-state"
LOCATION_ABBREVIATIONS = {
    "eastus2": "eus2",
    "eastus": "eus",
    "centralus": "cus",
    "westus3": "wus3",
    "swedencentral": "swc",
}
SUFFIX_PATTERN = re.compile(r"^[a-z0-9]{4,6}$")
WORKLOAD_CODE_PATTERN = re.compile(r"^[a-z][a-z0-9]{1,5}$")
AGENT_CODE_PATTERN = re.compile(r"^[a-z][a-z0-9]{1,7}$")
# environments/<env>/*.tfvars of this repository (the values the platform CD applies).
ENVIRONMENTS_DIR = Path(__file__).resolve().parents[1] / "environments"


class CommandError(RuntimeError):
    """An external command failed."""

    def __init__(self, args: Sequence[str], code: int, stderr: str) -> None:
        self.args_list = list(args)
        self.code = code
        self.stderr = stderr
        super().__init__(f"{shlex.join(self.args_list)} exited {code}: {stderr.strip()[-2000:]}")


@dataclass(frozen=True, slots=True)
class Result:
    code: int
    stdout: str
    stderr: str


class Runner:
    """Runs external commands (az, terraform, git, docker). Tests replace it with a fake."""

    def run(
        self,
        args: Sequence[str],
        *,
        env: Mapping[str, str] | None = None,
        cwd: str | None = None,
        check: bool = True,
        stream: bool = False,
    ) -> Result:
        merged = {**os.environ, **(env or {})}
        if stream:
            # Terraform's own output goes straight to the pipeline log.
            proc = subprocess.run(list(args), env=merged, cwd=cwd, text=True, check=False)
            result = Result(proc.returncode, "", "")
        else:
            proc = subprocess.run(list(args), env=merged, cwd=cwd, text=True, capture_output=True, check=False)
            result = Result(proc.returncode, proc.stdout or "", proc.stderr or "")
        if check and result.code != 0:
            raise CommandError(args, result.code, result.stderr)
        return result

    def json(self, args: Sequence[str], **kwargs: object) -> object:
        result = self.run(args, **kwargs)  # type: ignore[arg-type]
        return json.loads(result.stdout) if result.stdout.strip() else None


# ------------------------------------------------------------------------------------------------ Azure DevOps logging
def in_pipeline() -> bool:
    return os.environ.get("TF_BUILD", "").lower() == "true"


def set_output(name: str, value: str | bool) -> None:
    """Expose an output variable of the current step (read as <job>.<step>.<name> or outputs['<step>.<name>'])."""
    text = str(value).lower() if isinstance(value, bool) else value
    if in_pipeline():
        print(f"##vso[task.setvariable variable={name};isOutput=true]{text}")
    else:
        print(f"output {name}={text}")


def warning(message: str) -> None:
    if in_pipeline():
        print(f"##vso[task.logissue type=warning]{message}")
    else:
        print(f"WARNING: {message}", file=sys.stderr)


def error(message: str) -> None:
    if in_pipeline():
        print(f"##vso[task.logissue type=error]{message}")
    else:
        print(f"ERROR: {message}", file=sys.stderr)


def section(message: str) -> None:
    print(f"##[section]{message}" if in_pipeline() else f"== {message}")


def upload_summary(path: str) -> None:
    if in_pipeline():
        print(f"##vso[task.uploadsummary]{path}")


# ------------------------------------------------------------------------------------------------ names (ADR-020)
@dataclass(frozen=True, slots=True)
class LabNames:
    """The names a script needs for one environment, computed exactly as modules/naming does.

    workload_code names the agent workload and its landing zone (one per workload, ADR-052); agent_code names one of
    its agents (asst: the staff assistant; fdry: the Foundry agent of the guide's Foundry steps).
    """

    environment: str
    location: str = "eastus2"
    suffix: str | None = None
    workload_code: str = "sta"
    agent_code: str = "asst"

    def __post_init__(self) -> None:
        if self.environment not in ENVIRONMENTS:
            raise ValueError(f"environment must be one of {', '.join(ENVIRONMENTS)}, not {self.environment!r}")
        if self.location not in LOCATION_ABBREVIATIONS:
            raise ValueError(f"unknown location {self.location!r}")
        if self.suffix is not None and not SUFFIX_PATTERN.match(self.suffix):
            raise ValueError("suffix must be 4-6 lowercase letters or digits (NAME_SUFFIX of vg-aiplz-common)")
        if not WORKLOAD_CODE_PATTERN.match(self.workload_code):
            raise ValueError("workload_code must be 2-6 lowercase letters or digits, starting with a letter")
        if not AGENT_CODE_PATTERN.match(self.agent_code) or self.agent_code == "probe":
            raise ValueError("agent_code must be 2-8 lowercase letters or digits, starting with a letter, and not probe")

    @property
    def region(self) -> str:
        return LOCATION_ABBREVIATIONS[self.location]

    def _need_suffix(self) -> str:
        if not self.suffix:
            raise ValueError("this name needs the suffix (NAME_SUFFIX of vg-aiplz-common)")
        return self.suffix

    # platform
    @property
    def network_resource_group(self) -> str:
        return f"rg-aiplz-net-{self.environment}-{self.region}"

    @property
    def monitoring_resource_group(self) -> str:
        return f"rg-aiplz-mon-{self.environment}-{self.region}"

    @property
    def gateway_resource_group(self) -> str:
        return f"rg-aiplz-gw-{self.environment}-{self.region}"

    @property
    def application_insights(self) -> str:
        return f"appi-aiplz-{self.environment}-{self.region}"

    @property
    def log_analytics_workspace(self) -> str:
        return f"log-aiplz-{self.environment}-{self.region}"

    # the optional usage pipeline (ADR-051)
    @property
    def usage_function_app(self) -> str:
        return f"func-aiplz-usage-{self.environment}-{self.region}-{self._need_suffix()}"

    @property
    def usage_table(self) -> str:
        return "AiplzUsage_CL"

    @property
    def apim(self) -> str:
        return f"apim-aiplz-{self.environment}-{self.region}-{self._need_suffix()}"

    @property
    def apim_host(self) -> str:
        return f"{self.apim}.azure-api.net"

    # agent landing zone: one per workload (modules/naming landing_zone)
    @property
    def landing_zone_resource_group(self) -> str:
        return f"rg-agent-{self.workload_code}-{self.environment}-{self.region}"

    @property
    def container_registry(self) -> str:
        return f"cragent{self.workload_code}{self._need_suffix()}"

    @property
    def landing_zone_log_analytics_workspace(self) -> str:
        return f"log-agent-{self.workload_code}-{self.environment}-{self.region}"

    # the landing zone's optional Foundry resource (modules/agent-landing-zone foundry, ADR-050)
    @property
    def foundry_account(self) -> str:
        return f"aif-agent-{self.workload_code}-{self.environment}-{self.region}-{self._need_suffix()}"

    @property
    def foundry_gateway_connection(self) -> str:
        return "aiplz-gateway"

    # one agent of the workload (modules/naming agents)
    @property
    def container_app(self) -> str:
        return f"ca-agent-{self.workload_code}-{self.agent_code}-{self.environment}"

    @property
    def test_job(self) -> str:
        return f"caj-agent-{self.workload_code}-{self.agent_code}-test-{self.environment}"

    @property
    def agent_identity(self) -> str:
        return f"id-agent-{self.workload_code}-{self.agent_code}-{self.environment}-{self.region}"

    @property
    def foundry_project(self) -> str:
        return f"proj-agent-{self.workload_code}-{self.agent_code}-{self.environment}"

    @property
    def foundry_project_endpoint(self) -> str:
        return f"https://{self.foundry_account}.services.ai.azure.com/api/projects/{self.foundry_project}"


def tfvars_bool(path: Path, name: str) -> bool | None:
    """A true/false setting of a tfvars file (comments ignored), or None when the file or the setting is absent."""
    if not path.is_file():
        return None
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*(true|false)\b", path.read_text(encoding="utf-8"), re.MULTILINE)
    return match[1] == "true" if match else None


def foundry_agents_enabled(environment: str, environments_dir: Path = ENVIRONMENTS_DIR) -> bool:
    """Whether the gateway of the environment has the public Foundry entrance (gateway.tfvars, ADR-050); absent = no."""
    return bool(tfvars_bool(environments_dir / environment / "gateway.tfvars", "foundry_agents_enabled"))


# The optional components' switches and the stacks that must agree on them (each builds a part): the de-identification
# service (ADR-048) and the usage pipeline (ADR-051). scripts/tests/test_switches.py keeps the tfvars in step (CI).
SWITCHES = {
    "deid_enabled": ("network", "ai-services", "gateway"),
    "usage_pipeline_enabled": ("network", "monitoring", "gateway"),
}


def switch_problems(environments_dir: Path = ENVIRONMENTS_DIR, environments: Sequence[str] = ENVIRONMENTS) -> list[str]:
    """Every environment where a switch is missing from one of its stacks' tfvars or differs between them."""
    problems: list[str] = []
    for env in environments:
        for name, stacks in SWITCHES.items():
            values = {stack: tfvars_bool(environments_dir / env / f"{stack}.tfvars", name) for stack in stacks}
            missing = [stack for stack, value in values.items() if value is None]
            if missing:
                problems.append(f"{env}: no {name} in {', '.join(f'{s}.tfvars' for s in missing)}")
            elif len(set(values.values())) > 1:
                shown = ", ".join(f"{s}.tfvars {str(v).lower()}" for s, v in values.items())
                problems.append(f"{env}: {name} differs ({shown}); set it in all of them together")
    return problems


def usage_pipeline_enabled(environment: str, environments_dir: Path = ENVIRONMENTS_DIR) -> bool:
    """Whether the environment runs the per-request usage pipeline (monitoring.tfvars, ADR-051); absent = no."""
    return bool(tfvars_bool(environments_dir / environment / "monitoring.tfvars", "usage_pipeline_enabled"))


def az_not_found(error_text: str) -> bool:
    """True when an az error means the resource does not exist (an environment that is down)."""
    markers = ("ResourceNotFound", "ResourceGroupNotFound", "was not found", "could not be found", "NotFound")
    return any(m in error_text for m in markers)
