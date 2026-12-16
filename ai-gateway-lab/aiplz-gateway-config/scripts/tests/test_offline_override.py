"""offline_override.py: redirects only aiplz-platform git sources, with paths relative to each root."""

from __future__ import annotations

import re
from pathlib import Path

from offline_override import OVERRIDE_FILE, main

SOURCE = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/{}?ref=v1.0.0"


def make_tree(tmp_path: Path) -> tuple[Path, Path]:
    repo, platform = tmp_path / "aiplz-gateway-config", tmp_path / "aiplz-platform"
    (platform / "modules" / "naming").mkdir(parents=True)
    root = repo / "stacks" / "apis"
    root.mkdir(parents=True)
    (root / "naming.tf").write_text(f'module "naming" {{\n  source = "{SOURCE.format("naming")}"\n  x = 1\n}}\n')
    (root / "main.tf").write_text('module "local" {\n  source = "../../modules/policy-fragment"\n}\n')
    return repo, platform


def test_writes_relative_redirects_and_cleans_up(tmp_path):
    repo, platform = make_tree(tmp_path)
    assert main(["--repo", str(repo), "--platform-dir", str(platform)]) == 0
    override = (repo / "stacks" / "apis" / OVERRIDE_FILE).read_text()
    assert 'module "naming" {\n  source = "../../../aiplz-platform/modules/naming"\n}' in override
    assert "policy-fragment" not in override
    assert main(["--repo", str(repo), "--platform-dir", str(platform), "--clean"]) == 0
    assert not (repo / "stacks" / "apis" / OVERRIDE_FILE).exists()


def test_any_organisation_is_redirected(tmp_path):
    # Each developer's copy names their own Azure DevOps organisation in the module sources.
    repo, platform = make_tree(tmp_path)
    naming = repo / "stacks" / "apis" / "naming.tf"
    naming.write_text(re.sub(r"dev\.azure\.com/[^/]+/", "dev.azure.com/another-org-0042/", naming.read_text()))
    assert "another-org-0042" in naming.read_text()
    assert main(["--repo", str(repo), "--platform-dir", str(platform)]) == 0
    assert "aiplz-platform/modules/naming" in (repo / "stacks" / "apis" / OVERRIDE_FILE).read_text()


def test_fails_when_the_platform_module_is_missing(tmp_path, capsys):
    repo, platform = make_tree(tmp_path)
    (platform / "modules" / "naming").rmdir()
    assert main(["--repo", str(repo), "--platform-dir", str(platform)]) == 1
    assert "lacks naming" in capsys.readouterr().err
