"""deploy_usage_ledger.py (ADR-051): deploys only where the usage pipeline is on and only a changed package."""

from __future__ import annotations

from pathlib import Path

from conftest import FakeRunner

import deploy_usage_ledger as dul
from pipeline_lib import Result


def environments(tmp_path: Path, on: bool) -> Path:
    (tmp_path / "dev").mkdir()
    (tmp_path / "dev" / "monitoring.tfvars").write_text(f"usage_pipeline_enabled = {str(on).lower()}\n", encoding="utf-8")
    return tmp_path


def test_off_means_nothing_to_deploy(tmp_path, capsys) -> None:
    runner = FakeRunner()
    assert (
        dul.main(["check", "--environment", "dev", "--suffix", "ab12c"], runner=runner, environments_dir=environments(tmp_path, on=False))
        == 0
    )
    assert runner.calls == []
    assert "output deploy=false" in capsys.readouterr().out


def test_check_deploys_only_a_changed_package(tmp_path, capsys) -> None:
    envs = environments(tmp_path, on=True)
    digest = dul.package_hash()
    runner = FakeRunner(lambda args, env: digest + "\n")
    assert dul.main(["check", "--environment", "dev", "--suffix", "ab12c"], runner=runner, environments_dir=envs) == 0
    [show] = runner.commands("az")
    assert show[show.index("--name") + 1] == "func-aiplz-usage-dev-eus2-ab12c"
    assert show[show.index("--resource-group") + 1] == "rg-aiplz-mon-dev-eus2"
    assert "output deploy=false" in capsys.readouterr().out
    runner = FakeRunner(lambda args, env: "\n")
    assert dul.main(["check", "--environment", "dev", "--suffix", "ab12c"], runner=runner, environments_dir=envs) == 0
    assert "output deploy=true" in capsys.readouterr().out


def test_deploy_packages_zips_deploys_and_tags(tmp_path) -> None:
    def handler(args, env):
        if "pip" in args:
            target = Path(args[args.index("--target") + 1])
            target.mkdir(parents=True)
            (target / "azure_functions.py").write_text("", encoding="utf-8")
        return Result(0, "", "")

    runner = FakeRunner(handler)
    assert (
        dul.main(["deploy", "--environment", "dev", "--suffix", "ab12c"], runner=runner, environments_dir=environments(tmp_path, on=True))
        == 0
    )
    pip, zip_deploy, tag = (args for args, _ in runner.calls)
    assert tuple(pip[i + 1] for i, a in enumerate(pip) if a == "--platform") == dul.PLATFORMS
    assert "manylinux2014_x86_64" in dul.PLATFORMS
    assert pip[pip.index("--python-version") + 1] == "3.12"
    assert "--only-binary=:all:" in pip
    assert zip_deploy[:6] == ["az", "functionapp", "deployment", "source", "config-zip", "--resource-group"]
    assert zip_deploy[zip_deploy.index("--src") + 1].endswith("usage-ledger.zip")
    assert tag[tag.index("--tags") + 1] == f"usage-ledger-package={dul.package_hash()}"


def test_the_package_holds_what_the_function_needs() -> None:
    assert set(dul.PACKAGE_FILES) == {"function_app.py", "usage_ledger.py", "usage_schema.json", "host.json", "requirements.txt"}
    assert all((dul.FUNCTION_DIR / name).is_file() for name in dul.PACKAGE_FILES)
    funcignore = (dul.FUNCTION_DIR / ".funcignore").read_text(encoding="utf-8").split()
    assert "tests/" in funcignore
