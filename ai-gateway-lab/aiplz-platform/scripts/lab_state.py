#!/usr/bin/env python3
"""Read or write an environment's on/off switch: the tag lab-state on rg-aiplz-net-<env>-<region> (ADR-029).

  lab_state.py get  --environment dev                 prints up or down
  lab_state.py gate --environment dev [--force]       sets the step output isUp; warns when the environment is down
  lab_state.py set  --environment dev --state up      merges the tag (only the platform apply identity may)

Every pipeline identity can read the tag (Reader on that resource group, bootstrap); a missing or unknown value
counts as down, so nothing is deployed into an environment nobody brought up.
"""

from __future__ import annotations

import argparse
import sys

from pipeline_lib import LAB_STATE_TAG, CommandError, LabNames, Runner, set_output, warning

STATES = ("up", "down")


def read_state(runner: Runner, names: LabNames) -> tuple[str, str]:
    """Return (state, resource group ID). Anything but "up" is "down"."""
    group = runner.json(["az", "group", "show", "--name", names.network_resource_group, "--output", "json"])
    if not isinstance(group, dict):
        raise RuntimeError(f"unexpected answer for resource group {names.network_resource_group}")
    tags = group.get("tags") or {}
    value = str(tags.get(LAB_STATE_TAG, "")).strip().lower()
    return ("up" if value == "up" else "down"), str(group["id"])


def gate(runner: Runner, names: LabNames, *, force: bool, output_name: str = "isUp") -> bool:
    state, _ = read_state(runner, names)
    is_up = state == "up" or force
    rg = names.network_resource_group
    if state != "up" and force:
        warning(f"{names.environment} is down ({LAB_STATE_TAG}={state} on {rg}); force=true, so it is treated as up.")
    elif state != "up":
        warning(
            f"{names.environment} is down ({LAB_STATE_TAG}={state} on {rg}): its stages are skipped. "
            f"Run lab-up with environment {names.environment} to bring it up; it applies the latest main, and each "
            "agent project's -up pipeline follows it."
        )
    else:
        print(f"{names.environment} is up ({LAB_STATE_TAG}=up on {rg}).")
    set_output(output_name, is_up)
    return is_up


def write_state(runner: Runner, names: LabNames, state: str) -> None:
    if state not in STATES:
        raise ValueError(f"state must be one of {STATES}")
    _, rg_id = read_state(runner, names)
    runner.run(
        [
            "az",
            "tag",
            "update",
            "--resource-id",
            rg_id,
            "--operation",
            "Merge",
            "--tags",
            f"{LAB_STATE_TAG}={state}",
            "--output",
            "none",
        ]
    )
    print(f"{names.environment}: {LAB_STATE_TAG}={state} on {names.network_resource_group}.")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("get", "gate", "set"):
        p = sub.add_parser(name)
        p.add_argument("--environment", required=True, choices=["dev", "prod"])
        p.add_argument("--location", default="eastus2")
        if name == "gate":
            p.add_argument("--force", default="false", choices=["true", "false"], help="treat a down environment as up")
            p.add_argument("--output-name", default="isUp")
        if name == "set":
            p.add_argument("--state", required=True, choices=list(STATES))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, runner: Runner | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    runner = runner or Runner()
    names = LabNames(environment=args.environment, location=args.location)
    try:
        if args.command == "get":
            print(read_state(runner, names)[0])
        elif args.command == "gate":
            gate(runner, names, force=args.force == "true", output_name=args.output_name)
        else:
            write_state(runner, names, args.state)
    except CommandError as exc:
        print(f"lab_state: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
