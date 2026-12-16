#!/usr/bin/env python3
"""Redirect aiplz-platform git module sources to the sibling folder, for offline checks (make offline).

The roots of this repository consume aiplz-platform modules by git tag, for example
    source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0"
(any organisation: each developer's copy names their own). Pipelines fetch them with the job's access token.
Offline (a laptop, no Azure DevOps credentials), this script writes a
git-ignored `zz_offline_override.tf` next to every root that uses such a source, replacing each source with the relative
path of `../aiplz-platform/modules/<name>` (Terraform override files may replace a module's source). Never commit it.

Usage:
    python3 scripts/offline_override.py [--platform-dir PATH] [--clean]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

OVERRIDE_FILE = "zz_offline_override.tf"
GIT_SOURCE = re.compile(
    r'module\s+"(?P<name>[^"]+)"\s*\{[^}]*?source\s*=\s*"git::https://dev\.azure\.com/[^/"]+/'
    r'ai-platform/_git/aiplz-platform//modules/(?P<module>[A-Za-z0-9_-]+)\?ref=[^"]+"',
    re.DOTALL,
)
SKIP_DIRS = {".terraform", ".git", ".venv", "node_modules"}


def find_redirects(repo: Path) -> dict[Path, dict[str, str]]:
    """Map each directory to {module block name: platform module folder} for every git-sourced platform module."""
    found: dict[Path, dict[str, str]] = {}
    for tf in sorted(repo.rglob("*.tf")):
        if SKIP_DIRS.intersection(tf.parts) or tf.name.endswith("_override.tf"):
            continue
        for match in GIT_SOURCE.finditer(tf.read_text(encoding="utf-8")):
            found.setdefault(tf.parent, {})[match["name"]] = match["module"]
    return found


def render(directory: Path, modules: dict[str, str], platform: Path) -> str:
    lines = [
        "# Written by scripts/offline_override.py (make offline). Git-ignored: never commit.",
        "# Redirects aiplz-platform module sources from the git tag to the sibling folder for offline checks.",
    ]
    for name, module in sorted(modules.items()):
        target = Path(os.path.relpath(platform / "modules" / module, directory)).as_posix()
        lines += ["", f'module "{name}" {{', f'  source = "{target}"', "}"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    repo = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--platform-dir",
        type=Path,
        default=repo.parent / "aiplz-platform",
        help="checkout of aiplz-platform (default: the sibling folder)",
    )
    parser.add_argument("--repo", type=Path, default=repo, help=argparse.SUPPRESS)
    parser.add_argument("--clean", action="store_true", help="remove the override files instead")
    args = parser.parse_args(argv)

    redirects = find_redirects(args.repo)
    if args.clean:
        for directory in redirects:
            (directory / OVERRIDE_FILE).unlink(missing_ok=True)
            print(f"removed {directory / OVERRIDE_FILE}")
        return 0

    missing = sorted(
        {m for mods in redirects.values() for m in mods.values() if not (args.platform_dir / "modules" / m).is_dir()}
    )
    if missing:
        print(f"error: {args.platform_dir}/modules lacks {', '.join(missing)}", file=sys.stderr)
        return 1
    platform = args.platform_dir.resolve()
    for directory, modules in redirects.items():
        (directory / OVERRIDE_FILE).write_text(render(directory, modules, platform), encoding="utf-8")
        print(f"wrote {directory / OVERRIDE_FILE} ({', '.join(sorted(modules))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
