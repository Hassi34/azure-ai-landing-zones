#!/usr/bin/env python3
"""T9, the gateways' public access matches the switch (guide page 13): Disabled after pass 2, or Enabled where the
environment has the Foundry entrance (foundry_agents_enabled in environments/<env>/gateway.tfvars, ADR-050).

  t9_gateway_public_access.py --suffix <sfx> [--environment dev --environment prod] [--require-up]

Asks Azure Resource Manager (`az apim show`); needs Reader on rg-aiplz-gw-<env>-eus2. A gateway that does not
exist means the environment is down (skipped, or failed with --require-up). The switch is read from this repository's
environments/<env>/gateway.tfvars, the value the platform CD applies (--environments-dir to read another copy).
With the Foundry entrance on, T2 proves the private API still refuses the internet. Prints a JSON report.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from pipeline_lib import ENVIRONMENTS, ENVIRONMENTS_DIR, CommandError, LabNames, Runner, az_not_found, foundry_agents_enabled


@dataclass(frozen=True, slots=True)
class Verdict:
    environment: str
    apim: str
    result: str
    detail: str


def check(runner: Runner, names: LabNames, *, require_up: bool, foundry: bool = False) -> Verdict:
    result = runner.run(
        [
            "az",
            "apim",
            "show",
            "--name",
            names.apim,
            "--resource-group",
            names.gateway_resource_group,
            "--query",
            "{publicNetworkAccess: publicNetworkAccess, sku: sku.name, state: provisioningState}",
            "--output",
            "json",
        ],
        check=False,
    )
    if result.code != 0:
        if az_not_found(result.stderr):
            return Verdict(names.environment, names.apim, "FAIL" if require_up else "SKIP", "no gateway: the environment is down")
        raise CommandError(["az", "apim", "show"], result.code, result.stderr)
    info = json.loads(result.stdout or "{}")
    access = str(info.get("publicNetworkAccess"))
    shown = f"({info.get('sku')}, {info.get('state')})"
    if foundry:
        if access == "Enabled":
            return Verdict(
                names.environment,
                names.apim,
                "PASS",
                f"publicNetworkAccess=Enabled for the Foundry entrance (foundry_agents_enabled) {shown}",
            )
        return Verdict(
            names.environment,
            names.apim,
            "FAIL",
            f"publicNetworkAccess={access} although foundry_agents_enabled is true: Foundry prompt agents cannot reach the gateway",
        )
    if access == "Disabled":
        return Verdict(names.environment, names.apim, "PASS", f"publicNetworkAccess=Disabled {shown}")
    return Verdict(names.environment, names.apim, "FAIL", f"publicNetworkAccess={access}: pass 2 did not run; rerun the gateway stage")


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--suffix", required=True)
    parser.add_argument("--environment", action="append", choices=list(ENVIRONMENTS))
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--require-up", action="store_true")
    parser.add_argument("--environments-dir", type=Path, default=ENVIRONMENTS_DIR, help="where <env>/gateway.tfvars is")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    runner = runner or Runner()
    try:
        verdicts = [
            check(
                runner,
                LabNames(environment=e, location=args.location, suffix=args.suffix),
                require_up=args.require_up,
                foundry=foundry_agents_enabled(e, args.environments_dir),
            )
            for e in (args.environment or list(ENVIRONMENTS))
        ]
    except CommandError as exc:
        print(f"t9: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"test": "T9", "results": [asdict(v) for v in verdicts]}, indent=2))
    return 1 if any(v.result == "FAIL" for v in verdicts) else 0


if __name__ == "__main__":
    sys.exit(main())
