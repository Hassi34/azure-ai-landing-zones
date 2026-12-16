#!/usr/bin/env python3
"""T10, guardrails (guide page 13): Azure Policy must refuse what would bypass the gateway or expose Foundry.

  t10_policy_denies.py --environment dev --suffix <sfx>

Two attempts, as an identity that may create both (you, or the platform apply identity), so only Azure Policy can stop
them (ADR-036); each expects RequestDisallowedByPolicy:
  1. an AI Services account aif-policy-test-<sfx> in rg-aiplz-gw-<env>-eus2 with publicNetworkAccess Enabled (policy
     037eea7a...). If it is created anyway the test fails and the account is deleted and purged at once, so it neither
     costs money nor holds the name.
  2. a model deployment t10-policy-test in the agent landing zone's resource group rg-agent-<code>-<env>-eus2, under its
     Foundry resource (Not allowed resource types, notScopes = the platform's AI services resource groups; ADR-050):
     models live in the platform only. If it is created anyway the test fails and the deployment is deleted at once.
     verify on the first deployment: Azure Policy refuses the deployment before the parent account is looked up, so the
     check is conclusive also while the landing zone has no Foundry resource.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner

RESOURCE_TYPE = "Microsoft.CognitiveServices/accounts"


def probe_account_name(suffix: str) -> str:
    return f"aif-policy-test-{suffix}"


def classify(code: int, stderr: str) -> str:
    if code == 0:
        return "CREATED"
    if "RequestDisallowedByPolicy" in stderr:
        return "DENIED"
    return "ERROR"


def clean_up(runner: Runner, names: LabNames, account: str, resource_id: str) -> None:
    runner.run(["az", "resource", "delete", "--ids", resource_id, "--output", "none"], check=False)
    # A deleted Cognitive Services account stays soft-deleted and holds its name until purged.
    runner.run(
        [
            "az",
            "cognitiveservices",
            "account",
            "purge",
            "--location",
            names.location,
            "--resource-group",
            names.gateway_resource_group,
            "--name",
            account,
            "--output",
            "none",
        ],
        check=False,
    )


def run(runner: Runner, names: LabNames, suffix: str) -> dict[str, str]:
    account = probe_account_name(suffix)
    body = {
        "location": names.location,
        "kind": "AIServices",
        "sku": {"name": "S0"},
        "properties": {"publicNetworkAccess": "Enabled"},
    }
    result = runner.run(
        [
            "az",
            "resource",
            "create",
            "--resource-group",
            names.gateway_resource_group,
            "--name",
            account,
            "--resource-type",
            RESOURCE_TYPE,
            "--is-full-object",
            "--properties",
            json.dumps(body),
            "--output",
            "json",
        ],
        check=False,
    )
    outcome = classify(result.code, result.stderr)
    if outcome == "DENIED":
        return {"result": "PASS", "detail": "RequestDisallowedByPolicy", "evidence": result.stderr.strip()[-1500:]}
    if outcome == "CREATED":
        resource_id = str(json.loads(result.stdout or "{}").get("id", ""))
        clean_up(runner, names, account, resource_id)
        return {
            "result": "FAIL",
            "detail": f"{account} was created: the Deny assignment is missing or set to Audit; it was deleted and purged",
        }
    return {"result": "FAIL", "detail": "inconclusive: the request failed for another reason", "evidence": result.stderr.strip()[-1500:]}


DEPLOYMENT_TYPE = "Microsoft.CognitiveServices/accounts/deployments"
PROBE_DEPLOYMENT = "t10-policy-test"


def run_deployment(runner: Runner, names: LabNames) -> dict[str, str]:
    """A model deployment outside the platform's AI services resource groups must be refused (models only via the gateway)."""
    name = f"{names.foundry_account}/{PROBE_DEPLOYMENT}"
    body = {
        "sku": {"name": "GlobalStandard", "capacity": 1},
        "properties": {"model": {"format": "OpenAI", "name": "gpt-5-mini", "version": "2025-08-07"}},
    }
    result = runner.run(
        [
            "az",
            "resource",
            "create",
            "--resource-group",
            names.landing_zone_resource_group,
            "--name",
            name,
            "--resource-type",
            DEPLOYMENT_TYPE,
            "--is-full-object",
            "--properties",
            json.dumps(body),
            "--output",
            "json",
        ],
        check=False,
    )
    outcome = classify(result.code, result.stderr)
    if outcome == "DENIED":
        return {"result": "PASS", "detail": "RequestDisallowedByPolicy", "evidence": result.stderr.strip()[-1500:]}
    if outcome == "CREATED":
        resource_id = str(json.loads(result.stdout or "{}").get("id", ""))
        runner.run(["az", "resource", "delete", "--ids", resource_id, "--output", "none"], check=False)
        return {
            "result": "FAIL",
            "detail": (
                f"{name} was created in {names.landing_zone_resource_group}: the model deployment guardrail is missing; it was deleted"
            ),
        }
    return {"result": "FAIL", "detail": "inconclusive: the request failed for another reason", "evidence": result.stderr.strip()[-1500:]}


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
    parser.add_argument("--suffix", required=True)
    parser.add_argument("--location", default="eastus2")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    names = LabNames(environment=args.environment, location=args.location, suffix=args.suffix)
    runner = runner or Runner()
    try:
        checks = {"public_ai_account": run(runner, names, args.suffix), "model_deployment_outside_platform": run_deployment(runner, names)}
    except CommandError as exc:
        print(f"t10: {exc}", file=sys.stderr)
        return 1
    result = "PASS" if all(c["result"] == "PASS" for c in checks.values()) else "FAIL"
    print(json.dumps({"test": "T10", "environment": args.environment, "result": result, "checks": checks}, indent=2))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
