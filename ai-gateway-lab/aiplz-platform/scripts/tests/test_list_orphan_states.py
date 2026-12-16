from __future__ import annotations

from pathlib import Path

from conftest import FakeRunner

import list_orphan_states

BLOBS = {
    "dev/onboarding/": ["dev/onboarding/staff-assistant.tfstate", "dev/onboarding/old-app.tfstate"],
    "dev/landing-zones/": ["dev/landing-zones/sta.tfstate", "dev/landing-zones/old.tfstate"],
}


def test_orphans_are_states_without_a_file_agents_then_landing_zones(tmp_path: Path, capsys) -> None:
    (tmp_path / "onboarding" / "dev" / "landing-zones").mkdir(parents=True)
    (tmp_path / "onboarding" / "dev" / "staff-assistant.yaml").write_text("", encoding="utf-8")
    (tmp_path / "onboarding" / "dev" / "landing-zones" / "sta.yaml").write_text("", encoding="utf-8")
    runner = FakeRunner(lambda args, env: BLOBS[args[args.index("--prefix") + 1]])
    code = list_orphan_states.main(
        ["--environment", "dev", "--state-account", "staiplztfabcde", "--repository-root", str(tmp_path)], runner=runner
    )
    assert code == 0
    assert capsys.readouterr().out.split() == ["old-app", "landing-zones/old"]
    prefixes = [args[args.index("--prefix") + 1] for args, _ in runner.calls]
    assert prefixes == ["dev/onboarding/", "dev/landing-zones/"]
    assert all(args[args.index("--container-name") + 1] == "tfstate-gateway-config" for args, _ in runner.calls)
