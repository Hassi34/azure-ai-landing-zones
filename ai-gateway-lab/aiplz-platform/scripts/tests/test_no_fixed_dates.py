"""No fixed timestamp in the Terraform code. Azure refuses some dates once they are in the past (a monthly budget that
starts before the current month: the first build failed on one), so a date written into a .tf or .tfvars file breaks
a rebuild weeks later. Dates are worked out when the resource is created (modules/governance/main.tf); tests may use
fixed dates."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TIMESTAMP = re.compile(r"\b20\d\d-\d\d-\d\dT\d\d:\d\d")  # RFC 3339; API versions (2024-05-01) have no time part


def fixed_dates(root: Path) -> list[str]:
    found = []
    for path in sorted([*root.rglob("*.tf"), *root.rglob("*.tfvars"), *root.rglob("*.tfvars.example")]):
        rel = path.relative_to(root)
        if {"tests", ".terraform"} & set(rel.parts[:-1]):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if TIMESTAMP.search(line.split("#", 1)[0]):
                found.append(f"{rel}:{number}: {line.strip()}")
    return found


def test_the_terraform_code_has_no_fixed_timestamp() -> None:
    assert fixed_dates(REPO) == []


def test_a_fixed_timestamp_is_reported(tmp_path: Path) -> None:
    (tmp_path / "stacks" / "x").mkdir(parents=True)
    (tmp_path / "stacks" / "x" / "main.tf").write_text('start = "2026-11-01T00:00:00Z"\napi = "2024-05-01"\n', encoding="utf-8")
    (tmp_path / "x.tfvars").write_text("# 2026-11-01T00:00:00Z in a comment is fine\n", encoding="utf-8")
    (tmp_path / "stacks" / "x" / "tests").mkdir()
    (tmp_path / "stacks" / "x" / "tests" / "x.tftest.tf").write_text('d = "2030-01-01T00:00:00Z"\n', encoding="utf-8")
    assert fixed_dates(tmp_path) == ['stacks/x/main.tf:1: start = "2026-11-01T00:00:00Z"']
