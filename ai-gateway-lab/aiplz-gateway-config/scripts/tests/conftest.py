"""Shared fixtures: a throw-away copy of the repository's onboarding/ and environments/ layout."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

VALID = """\
app: staff-assistant
env: dev
owner_group: grp-agent-sta-devs
data_origin: synthetic
callers:
  - name: id-agent-sta-asst-dev-eus2
    object_id: 11111111-1111-4111-8111-111111111111
landing_zone: sta
models: [gpt-5-mini, text-embedding-3-small]
limits:
  tokens_per_minute: 5000
  tokens_per_month: 500000
content_safety:
  prompt_shields: true
data_protection:
  data_classification: confidential
"""

# The landing zone VALID names (aiplz-platform ADR-052): one workload, its owner, the non-PHI side of the boundary.
LANDING_ZONE = """\
landing_zone: sta
env: dev
owner_group: grp-agent-sta-devs
data_boundary: non-phi
network:
  vnet_id: /subscriptions/22222222-2222-4222-8222-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A copy of onboarding/ (schemas, examples) and environments/, with landing zone sta attached in dev and prod and
    no agent files."""
    root = tmp_path / "repo"
    (root / "onboarding" / "dev").mkdir(parents=True)
    (root / "onboarding" / "prod").mkdir(parents=True)
    for schema in ("schema.json", "landing-zone.schema.json"):
        shutil.copy(REPO / "onboarding" / schema, root / "onboarding" / schema)
    shutil.copytree(REPO / "onboarding" / "examples", root / "onboarding" / "examples")
    shutil.copytree(REPO / "environments", root / "environments")
    write(root, "dev/landing-zones/sta.yaml", LANDING_ZONE)
    write(root, "prod/landing-zones/sta.yaml", LANDING_ZONE.replace("env: dev", "env: prod").replace("-dev-", "-prod-"))
    return root


def write(repo: Path, relative: str, text: str = VALID) -> Path:
    path = repo / "onboarding" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def write_agent(repo: Path, relative: str, text: str = VALID) -> Path:
    """An agent file, with its landing zone on the agent's side of the PHI boundary (ADR-052), so a test of another rule
    never trips the boundary: highly_confidential data needs a phi landing zone, everything else a non-phi one."""
    env = relative.split("/")[0]
    boundary = "phi" if "data_classification: highly_confidential" in text else "non-phi"
    zone = repo / "onboarding" / env / "landing-zones" / "sta.yaml"
    if zone.is_file():
        zone.write_text(
            zone.read_text(encoding="utf-8").replace("data_boundary: non-phi", f"data_boundary: {boundary}"),
            encoding="utf-8",
        )
    return write(repo, relative, text)
