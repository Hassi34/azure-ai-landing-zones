#!/usr/bin/env python3
"""Deploy the usage ledger function's code (ADR-051): the platform CD's step after the monitoring stack.

  deploy_usage_ledger.py check  --environment dev --suffix <sfx> [--location eastus2]   plan identity: decides, sets `deploy`
  deploy_usage_ledger.py deploy --environment dev --suffix <sfx> [--location eastus2]   apply identity: packages and deploys

Nothing happens where the environment has the usage pipeline off (usage_pipeline_enabled in environments/<env>/
monitoring.tfvars, false in the lab). `check` compares the package's SHA-256 (functions/usage-ledger: the code, the
schema, host.json and requirements.txt) with the function app's usage-ledger-package tag and sets the step output
deploy=true only when they differ, so an unchanged package needs no approval (as ADR-033 does for plans). `deploy`
installs the pinned requirements for Linux x86_64 and Python 3.12 into .python_packages, zips the package, runs a
zip deployment (az functionapp deployment source config-zip, signed in with Entra: basic publishing credentials are
off) and writes the tag. Terraform ignores that tag (modules/usage-pipeline).
verify on the first deployment: the zip deployment of a Flex Consumption app whose storage admits snet-func only.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from pipeline_lib import ENVIRONMENTS, ENVIRONMENTS_DIR, CommandError, LabNames, Runner, section, set_output, usage_pipeline_enabled

FUNCTION_DIR = Path(__file__).resolve().parents[1] / "functions" / "usage-ledger"
# What the function needs at run time; tests, pyproject.toml and .funcignore stay out of the package.
PACKAGE_FILES = ("function_app.py", "usage_ledger.py", "usage_schema.json", "host.json", "requirements.txt")
TAG = "usage-ledger-package"
PYTHON_VERSION = "3.12"
# Linux wheels the Flex Consumption Python image can load (Debian 12): pip takes only the platforms named here.
PLATFORMS = ("manylinux2014_x86_64", "manylinux_2_28_x86_64", "manylinux_2_34_x86_64")


def package_hash(function_dir: Path = FUNCTION_DIR) -> str:
    digest = hashlib.sha256()
    for name in PACKAGE_FILES:
        digest.update(name.encode() + b"\0" + (function_dir / name).read_bytes() + b"\0")
    return digest.hexdigest()


def deployed_hash(runner: Runner, names: LabNames) -> str:
    result = runner.run(
        [
            "az",
            "functionapp",
            "show",
            "--resource-group",
            names.monitoring_resource_group,
            "--name",
            names.usage_function_app,
            "--query",
            f'tags."{TAG}"',
            "--output",
            "tsv",
        ]
    )
    return result.stdout.strip()


def build(runner: Runner, work: Path, function_dir: Path = FUNCTION_DIR) -> Path:
    """The zip the deployment uploads: the package files plus their dependencies in .python_packages."""
    package = work / "package"
    package.mkdir(parents=True)
    for name in PACKAGE_FILES:
        shutil.copy2(function_dir / name, package / name)
    runner.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--requirement",
            str(function_dir / "requirements.txt"),
            "--target",
            str(package / ".python_packages" / "lib" / "site-packages"),
            *(argument for platform in PLATFORMS for argument in ("--platform", platform)),
            "--python-version",
            PYTHON_VERSION,
            "--implementation",
            "cp",
            "--only-binary=:all:",
            "--no-compile",
            "--quiet",
        ]
    )
    return Path(shutil.make_archive(str(work / "usage-ledger"), "zip", package))


def deploy(runner: Runner, names: LabNames, archive: Path, digest: str) -> None:
    runner.run(
        [
            "az",
            "functionapp",
            "deployment",
            "source",
            "config-zip",
            "--resource-group",
            names.monitoring_resource_group,
            "--name",
            names.usage_function_app,
            "--src",
            str(archive),
        ],
        stream=True,
    )
    runner.run(
        [
            "az",
            "resource",
            "tag",
            "--resource-group",
            names.monitoring_resource_group,
            "--name",
            names.usage_function_app,
            "--resource-type",
            "Microsoft.Web/sites",
            "--is-incremental",
            "--tags",
            f"{TAG}={digest}",
            "--output",
            "none",
        ]
    )


def main(argv: Sequence[str] | None = None, runner: Runner | None = None, environments_dir: Path = ENVIRONMENTS_DIR) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check", "deploy"])
    parser.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
    parser.add_argument("--suffix", required=True, help="NAME_SUFFIX of vg-aiplz-common")
    parser.add_argument("--location", default="eastus2")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    names = LabNames(environment=args.environment, location=args.location, suffix=args.suffix)
    runner = runner or Runner()
    if not usage_pipeline_enabled(args.environment, environments_dir):
        print(f"usage pipeline off in {args.environment} (usage_pipeline_enabled in monitoring.tfvars): nothing to deploy")
        if args.command == "check":
            set_output("deploy", value=False)
        return 0
    digest = package_hash()
    try:
        if args.command == "check":
            current = deployed_hash(runner, names)
            changed = current != digest
            verdict = "deploy" if changed else "unchanged"
            print(f"{names.usage_function_app}: package {digest[:12]}, deployed {current[:12] or 'none'}: {verdict}")
            set_output("deploy", value=changed)
            return 0
        section(f"Deploy the usage ledger to {names.usage_function_app}")
        with tempfile.TemporaryDirectory(prefix="usage-ledger-") as work:
            archive = build(runner, Path(work))
            deploy(runner, names, archive, digest)
        print(f"{names.usage_function_app}: package {digest[:12]} deployed")
        return 0
    except CommandError as exc:
        print(f"deploy_usage_ledger: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
