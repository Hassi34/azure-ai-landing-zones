from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import FakeRunner

import terraform_stack as ts
from pipeline_lib import Result

BLOBS = ["dev/onboarding/staff-assistant.tfstate", "dev/onboarding/old-app.tfstate", "dev/apis.tfstate", "dev/onboarding/x/y.tfstate"]


def repository(tmp_path: Path) -> Path:
    root = tmp_path / "aiplz-gateway-config"
    (root / "stacks" / "onboarding").mkdir(parents=True)
    (root / "onboarding" / "dev").mkdir(parents=True)
    (root / "onboarding" / "dev" / "staff-assistant.yaml").write_text("app: staff-assistant\n", encoding="utf-8")
    (root / "onboarding" / "dev" / "ward-rota.yaml").write_text("app: ward-rota\n", encoding="utf-8")
    (root / "environments" / "dev").mkdir(parents=True)
    (root / "environments" / "dev" / "onboarding.tfvars").write_text("", encoding="utf-8")
    return root


def plan_json(*actions: list[str]) -> str:
    return json.dumps({"resource_changes": [{"change": {"actions": a}} for a in actions]})


class Terraform:
    """Answers terraform and az like a backend with BLOBS; plan exit codes per call from `plan_codes`."""

    def __init__(self, plan_codes: list[int] | None = None, show: str | None = None, missing: set[str] | None = None) -> None:
        self.plan_codes = list(plan_codes or [])
        self.show = show or plan_json(["create"])
        self.missing = set(missing or ())  # state keys that do not exist yet

    def __call__(self, args, env):
        if args[:4] == ["az", "storage", "blob", "exists"]:
            return "false" if args[args.index("--name") + 1] in self.missing else "true"
        if args[:4] == ["az", "storage", "blob", "list"]:
            prefix = args[args.index("--prefix") + 1]
            return [b for b in BLOBS if b.startswith(prefix)]
        if args[0] == "terraform" and "plan" in args:
            Path(next(a for a in args if a.startswith("-out="))[5:]).write_text("plan", encoding="utf-8")
            return Result(self.plan_codes.pop(0) if self.plan_codes else 2, "", "")
        if args[0] == "terraform" and "show" in args:
            return self.show
        return ""


def stack(
    tmp_path: Path, runner: FakeRunner, *, key: str = "dev/onboarding/{name}.tfstate", variable: str | None = "onboarding_file"
) -> ts.Stack:
    root = repository(tmp_path)
    return ts.Stack(
        chdir=root / "stacks" / "onboarding",
        repository_root=root,
        backend=ts.Backend("t", "s", "rg", "staiplztfabcde", "tfstate-gateway-config"),
        state_key=key,
        var_files=[root / "environments" / "dev" / "onboarding.tfvars"],
        instance_variable=variable,
        data_dir=tmp_path / "tfdata",
        runner=runner,
    )


def test_backend_config_is_partial_and_entra_only() -> None:
    args = ts.Backend("t", "s", "rg", "acct", "c").config_args("dev/network.tfstate")
    assert "-backend-config=key=dev/network.tfstate" in args
    assert "-backend-config=use_azuread_auth=true" in args
    assert "-backend-config=use_oidc=true" in args
    assert "-backend-config=use_oidc=true" not in ts.Backend("t", "s", "rg", "acct", "c", use_oidc=False).config_args("k")


@pytest.mark.parametrize("pattern", ["onboarding/dev", "onboarding/dev/app.yaml", "*.yaml", "onboarding/dev/*a*.yaml"])
def test_only_dir_star_extension_globs(pattern: str) -> None:
    with pytest.raises(ValueError, match="glob"):
        ts.split_glob(pattern)


def test_state_keys_for_instances_need_one_name_placeholder() -> None:
    with pytest.raises(ValueError, match=r"\{name\}"):
        ts.split_key("dev/onboarding/app.tfstate")


def test_names_from_blobs_ignores_other_keys() -> None:
    assert ts.names_from_blobs(BLOBS, "dev/onboarding/{name}.tfstate") == ["old-app", "staff-assistant"]


def test_single_instance(tmp_path: Path) -> None:
    instances = ts.discover("single", stack(tmp_path, FakeRunner(), key="dev/apis.tfstate", variable=None))
    assert [(i.name, i.key, i.file) for i in instances] == [("default", "dev/apis.tfstate", None)]


def test_files_one_instance_per_onboarding_file(tmp_path: Path) -> None:
    instances = ts.discover("files:onboarding/dev/*.yaml", stack(tmp_path, FakeRunner(Terraform())))
    assert [(i.name, i.key, i.file) for i in instances] == [
        ("staff-assistant", "dev/onboarding/staff-assistant.tfstate", "onboarding/dev/staff-assistant.yaml"),
        ("ward-rota", "dev/onboarding/ward-rota.tfstate", "onboarding/dev/ward-rota.yaml"),
    ]


def test_orphans_are_states_without_a_file(tmp_path: Path) -> None:
    instances = ts.discover("orphans:onboarding/dev/*.yaml", stack(tmp_path, FakeRunner(Terraform())))
    assert [(i.name, i.file, i.delete_state_after_destroy) for i in instances] == [("old-app", "onboarding/dev/old-app.yaml", True)]


def test_states_are_every_state(tmp_path: Path) -> None:
    instances = ts.discover("states:onboarding/dev/*.yaml", stack(tmp_path, FakeRunner(Terraform())))
    assert {i.name: i.delete_state_after_destroy for i in instances} == {"old-app": True, "staff-assistant": False}


def test_bad_file_names_are_refused(tmp_path: Path) -> None:
    s = stack(tmp_path, FakeRunner())
    (s.repository_root / "onboarding" / "dev" / "Bad_Name.yaml").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="lowercase"):
        ts.discover("files:onboarding/dev/*.yaml", s)


def test_summarise_counts_actions() -> None:
    plan = json.loads(plan_json(["create"], ["update"], ["delete", "create"], ["delete"], ["no-op"], ["read"]))
    assert ts.summarise(plan) == {"create": 1, "update": 1, "replace": 1, "delete": 1}


def test_plan_writes_instances_and_sets_has_changes(tmp_path: Path, capsys) -> None:
    runner = FakeRunner(Terraform(plan_codes=[2, 0]))
    s = stack(tmp_path, runner)
    assert ts.command_plan(s, "files:onboarding/dev/*.yaml", tmp_path / "plans", destroy=False, title="onboarding") is True
    data = json.loads((tmp_path / "plans" / "instances.json").read_text(encoding="utf-8"))
    assert [(i["name"], i["changes"]) for i in data["instances"]] == [("staff-assistant", True), ("ward-rota", False)]
    assert "output hasChanges=true" in capsys.readouterr().out
    plans = [a for a in runner.commands("terraform") if "plan" in a]
    assert all("-lock=false" in a and "-detailed-exitcode" in a for a in plans)
    envs = [e for a, e in runner.calls if a[0] == "terraform" and "plan" in a]
    assert envs[0]["TF_VAR_onboarding_file"].endswith("onboarding/dev/staff-assistant.yaml")
    assert envs[0]["TF_DATA_DIR"] != envs[1]["TF_DATA_DIR"]


def test_plan_without_files_has_no_changes(tmp_path: Path, capsys) -> None:
    s = stack(tmp_path, FakeRunner(Terraform()))
    for f in (s.repository_root / "onboarding" / "dev").iterdir():
        f.unlink()
    assert ts.command_plan(s, "files:onboarding/dev/*.yaml", tmp_path / "plans", destroy=False, title="t") is False
    assert "output hasChanges=false" in capsys.readouterr().out


def test_plan_failure_is_an_error(tmp_path: Path) -> None:
    s = stack(tmp_path, FakeRunner(Terraform(plan_codes=[1])), key="dev/apis.tfstate", variable=None)
    with pytest.raises(ts.CommandError):
        ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="apis")


def test_apply_applies_the_saved_plan_then_replans_until_converged(tmp_path: Path) -> None:
    planner = FakeRunner(Terraform(plan_codes=[2]))
    s = stack(tmp_path, planner, key="dev/gateway.tfstate", variable=None)
    ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="gateway")
    applier = FakeRunner(Terraform(plan_codes=[2, 0]))
    s.runner = applier
    ts.command_apply(s, tmp_path / "plans", max_passes=3)
    steps = [a[2] for a in applier.commands("terraform")]
    assert steps == ["init", "apply", "plan", "apply", "plan"]
    first_apply = applier.commands("terraform")[1]
    assert first_apply[-1] == str((tmp_path / "plans" / "default" / "tfplan").resolve())
    replan = applier.commands("terraform")[2]
    assert "-lock=false" not in replan  # the apply identity re-plans with the state lock


def test_apply_with_one_pass_does_not_replan(tmp_path: Path) -> None:
    s = stack(tmp_path, FakeRunner(Terraform(plan_codes=[2])), key="dev/infra.tfstate", variable=None)
    ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="infra")
    s.runner = applier = FakeRunner(Terraform())
    ts.command_apply(s, tmp_path / "plans", max_passes=1)
    assert [a[2] for a in applier.commands("terraform")] == ["init", "apply"]


def test_destroy_plan_of_orphans_deletes_their_state(tmp_path: Path) -> None:
    s = stack(tmp_path, FakeRunner(Terraform(plan_codes=[2])))
    ts.command_plan(s, "orphans:onboarding/dev/*.yaml", tmp_path / "plans", destroy=True, title="removed apps")
    assert any("-destroy" in a for a in s.runner.commands("terraform") if "plan" in a)
    s.runner = applier = FakeRunner(Terraform())
    ts.command_apply(s, tmp_path / "plans", max_passes=2)
    deletes = [a for a in applier.commands("az") if a[:4] == ["az", "storage", "blob", "delete"]]
    assert len(deletes) == 1
    assert deletes[0][deletes[0].index("--name") + 1] == "dev/onboarding/old-app.tfstate"
    assert [a[2] for a in applier.commands("terraform")] == ["init", "apply"]  # no re-plan after a destroy


def test_direct_destroy_skips_apply_when_nothing_exists(tmp_path: Path) -> None:
    runner = FakeRunner(Terraform(plan_codes=[0]))
    s = stack(tmp_path, runner, key="dev/apis.tfstate", variable=None)
    ts.command_direct(s, "single", destroy=True, work_dir=tmp_path / "work")
    assert [a[2] for a in runner.commands("terraform")] == ["init", "plan"]


def test_converge_applies_changes(tmp_path: Path) -> None:
    runner = FakeRunner(Terraform(plan_codes=[2]))
    s = stack(tmp_path, runner, key="dev/infra.tfstate", variable=None)
    ts.command_direct(s, "single", destroy=False, work_dir=tmp_path / "work")
    assert [a[2] for a in runner.commands("terraform")] == ["init", "plan", "show", "apply"]
    assert not any("-destroy" in a for a in runner.commands("terraform"))


def test_cli_resolves_comma_separated_var_files(tmp_path: Path) -> None:
    root = repository(tmp_path)
    args = ts.parse_args(
        [
            "plan", "--chdir", str(root / "stacks" / "onboarding"), "--repository-root", str(root),
            "--tenant-id", "t", "--subscription-id", "s", "--state-resource-group", "rg", "--state-account", "a",
            "--state-container", "c", "--state-key", "k", "--var-file", "environments/dev/onboarding.tfvars,",
        ]
    )  # fmt: skip
    built = ts.build_stack(args, FakeRunner())
    assert built.var_files == [(root / "environments" / "dev" / "onboarding.tfvars").resolve()]


def test_cli_refuses_missing_var_files(tmp_path: Path) -> None:
    root = repository(tmp_path)
    code = ts.main(
        [
            "list", "--chdir", str(root), "--tenant-id", "t", "--subscription-id", "s", "--state-resource-group", "rg",
            "--state-account", "a", "--state-container", "c", "--state-key", "k", "--var-file", "missing.tfvars",
        ],
        runner=FakeRunner(),
    )  # fmt: skip
    assert code == 1


# ------------------------------------------------------------------------------------------------ a state that does not exist yet
def addressed(*pairs: tuple[str, list[str]]) -> str:
    return json.dumps({"resource_changes": [{"address": a, "change": {"actions": x}} for a, x in pairs]})


REVIEWED = addressed(("azurerm_subscription_policy_assignment.deny", ["create"]), ("data.azurerm_subscription.this", ["read"]))


def test_plan_of_a_new_state_uses_an_empty_local_state(tmp_path: Path) -> None:
    runner = FakeRunner(Terraform(plan_codes=[2], show=REVIEWED, missing={"shared/governance.tfstate"}))
    s = stack(tmp_path, runner, key="shared/governance.tfstate", variable=None)
    seen = {}
    real_run = runner.run

    def run(args, **kwargs):
        if args[:1] == ["terraform"] and "init" in args:
            seen["override"] = (s.chdir / ts.LOCAL_BACKEND_OVERRIDE).read_text(encoding="utf-8")
        return real_run(args, **kwargs)

    runner.run = run
    assert ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="governance") is True
    inits = [a for a in runner.commands("terraform") if "init" in a]
    assert inits
    assert not any(x.startswith("-backend-config=") for x in inits[0])  # never touches the backend
    assert 'backend "local"' in seen["override"]
    assert not (s.chdir / ts.LOCAL_BACKEND_OVERRIDE).exists()  # removed again
    data = json.loads((tmp_path / "plans" / "instances.json").read_text(encoding="utf-8"))["instances"][0]
    assert data["new_state"] is True
    assert data["reviewed"] == ["azurerm_subscription_policy_assignment.deny create"]  # reads are not changes


def test_plan_of_an_existing_state_uses_the_backend(tmp_path: Path) -> None:
    runner = FakeRunner(Terraform(plan_codes=[2]))
    s = stack(tmp_path, runner, key="dev/apis.tfstate", variable=None)
    ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="apis")
    init = next(a for a in runner.commands("terraform") if "init" in a)
    assert "-backend-config=key=dev/apis.tfstate" in init
    assert json.loads((tmp_path / "plans" / "instances.json").read_text(encoding="utf-8"))["instances"][0]["new_state"] is False


def test_apply_of_a_new_state_replans_and_applies_only_the_reviewed_changes(tmp_path: Path) -> None:
    s = stack(
        tmp_path,
        FakeRunner(Terraform(plan_codes=[2], show=REVIEWED, missing={"shared/governance.tfstate"})),
        key="shared/governance.tfstate",
        variable=None,
    )
    ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="governance")
    s.runner = applier = FakeRunner(Terraform(plan_codes=[2], show=REVIEWED))
    ts.command_apply(s, tmp_path / "plans", max_passes=1)
    steps = [a[2] for a in applier.commands("terraform")]
    assert steps == ["init", "plan", "show", "apply"]
    init = applier.commands("terraform")[0]
    assert "-backend-config=key=shared/governance.tfstate" in init  # the apply identity creates the state
    assert applier.commands("terraform")[-1][-1].endswith(ts.NEW_STATE_PLAN_FILE)
    assert "-lock=false" not in applier.commands("terraform")[1]


def test_apply_of_a_new_state_refuses_changes_nobody_reviewed(tmp_path: Path) -> None:
    s = stack(
        tmp_path,
        FakeRunner(Terraform(plan_codes=[2], show=REVIEWED, missing={"shared/governance.tfstate"})),
        key="shared/governance.tfstate",
        variable=None,
    )
    ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="governance")
    other = addressed(("azurerm_subscription_policy_assignment.deny", ["create"]), ("azurerm_resource_group.extra", ["create"]))
    s.runner = applier = FakeRunner(Terraform(plan_codes=[2], show=other))
    with pytest.raises(ValueError, match="differs from the reviewed plan"):
        ts.command_apply(s, tmp_path / "plans", max_passes=1)
    assert "apply" not in [a[2] for a in applier.commands("terraform")]


def test_replans_in_the_apply_job_use_the_reviewed_inputs(tmp_path: Path) -> None:
    # The plan job had TF_VAR_images (a map: every agent's digest); the apply job does not. The re-plan of a new state
    # must use the reviewed values.
    images = {"staff-assistant": "cragentstaabcde.azurecr.io/staff-assistant@sha256:0123"}
    reviewed = json.dumps(
        {
            "variables": {"images": {"value": images}, "runtime_enabled": {"value": True}},
            "resource_changes": [{"address": 'azurerm_container_app.agent["staff-assistant"]', "change": {"actions": ["create"]}}],
        }
    )
    s = stack(
        tmp_path,
        FakeRunner(Terraform(plan_codes=[2], show=reviewed, missing={"dev/infra.tfstate"})),
        key="dev/infra.tfstate",
        variable=None,
    )
    ts.command_plan(s, "single", tmp_path / "plans", destroy=False, title="infra")
    saved = json.loads((tmp_path / "plans" / "default" / ts.REVIEWED_VARS_FILE).read_text(encoding="utf-8"))
    assert saved == {"images": images, "runtime_enabled": True}
    s.runner = applier = FakeRunner(Terraform(plan_codes=[2, 0], show=reviewed))
    ts.command_apply(s, tmp_path / "plans", max_passes=2)
    replans = [a for a in applier.commands("terraform") if "plan" in a]
    assert len(replans) == 2  # the new state, then pass 2
    for args in replans:
        assert args[-1] == f"-var-file={(tmp_path / 'plans' / 'default' / ts.REVIEWED_VARS_FILE).resolve()}"
