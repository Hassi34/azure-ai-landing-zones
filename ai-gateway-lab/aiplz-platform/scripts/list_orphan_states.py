#!/usr/bin/env python3
"""List the gateway-config states whose file is gone (brief §5.8): what the CD pipeline will destroy.

  list_orphan_states.py --environment dev --state-account staiplztf<sfx> [--repository-root .]

Lists the blobs <env>/onboarding/*.tfstate (one per agent) and <env>/landing-zones/*.tfstate (one per landing zone,
ADR-052) in tfstate-gateway-config and prints every agent with no onboarding/<env>/<agent>.yaml and every landing zone
with no onboarding/<env>/landing-zones/<workload>.yaml in the checkout, one per line (landing zones as
landing-zones/<workload>). CD destroys the agents' states first, then the landing zones'. Needs `az login` (or a
pipeline identity) with Storage Blob Data Reader on the container. Runs the same discovery as terraform_stack.py, so
it shows exactly what the pipeline would act on, without recovering any file.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from pipeline_lib import CommandError, Runner
from terraform_stack import Backend, list_state_blobs, names_from_blobs, present_files

CONTAINER = "tfstate-gateway-config"
# (state key, file glob, printed prefix): agents first, then landing zones, as the CD pipeline destroys them.
KINDS = (
    ("{env}/onboarding/{{name}}.tfstate", "onboarding/{env}/*.yaml", ""),
    ("{env}/landing-zones/{{name}}.tfstate", "onboarding/{env}/landing-zones/*.yaml", "landing-zones/"),
)


def orphans(runner: Runner, account: str, environment: str, repository_root: Path) -> list[str]:
    backend = Backend(tenant_id="", subscription_id="", resource_group="", storage_account=account, container=CONTAINER)
    found: list[str] = []
    for key_pattern, glob, prefix in KINDS:
        key = key_pattern.format(env=environment)
        names = names_from_blobs(list_state_blobs(runner, backend, key), key)
        present = present_files(repository_root, glob.format(env=environment))
        found.extend(f"{prefix}{n}" for n in names if n not in present)
    return found


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", required=True, choices=["dev", "prod"])
    parser.add_argument("--state-account", required=True)
    parser.add_argument("--repository-root", type=Path, default=Path.cwd(), help="the aiplz-gateway-config checkout")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        for name in orphans(runner or Runner(), args.state_account, args.environment, args.repository_root):
            print(name)
    except (CommandError, ValueError) as exc:
        print(f"list_orphan_states: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
