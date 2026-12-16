#!/usr/bin/env python3
"""Run one Terraform root for the pipelines: plan, apply a saved plan, destroy, or converge (ADR-033, ADR-028).

A root (--chdir) has a partial azurerm backend (brief §5.2). It runs once, or once per *instance*:

  --instances single           one state, --state-key as given
  --instances files:<glob>     one state per file matching the repository-relative glob (onboarding/dev/*.yaml);
                               instance name = file stem; the file's absolute path goes to TF_VAR_<instance-variable>
  --instances orphans:<glob>   one state per blob under the key's prefix whose file is gone; the root gets the path
                               the file had (it does not exist: the onboarding root then plans the app's removal,
                               ADR-037) and the emptied state blob is deleted after a successful destroy
  --instances states:<glob>    every state blob under the key's prefix (present file, or the missing path as above)

State keys of instances contain {name}, for example dev/onboarding/{name}.tfstate (ADR-037).

Commands
  plan      init + plan -detailed-exitcode (-lock=false) per instance into --plan-dir; writes instances.json and
            summary.md; sets the step output hasChanges. --destroy plans a destroy. A state that does not exist yet is
            planned from an empty local state: the azurerm backend would otherwise create (and lock) the blob during
            init, which the read-only plan identity may not do.
  apply     applies each saved plan that has changes, then re-plans and applies while changes remain, up to
            --max-passes in all (the gateway's pass 2, ADR-035). For a new state the apply identity's init creates
            it, re-plans, and applies only if the changes are exactly the reviewed ones.
  destroy   plain teardown: plan -destroy and apply it at once (lab-down, ADR-028).
  converge  plain apply without a saved plan (an agent's -down: runtime_enabled=false, ADR-028).
  list      prints the instances (used by list_orphan_states.py).
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

from pipeline_lib import CommandError, Runner, section, set_output, upload_summary, warning

NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
PLAN_FILE = "tfplan"
NEW_STATE_PLAN_FILE = "new-state.tfplan"
# The input values of the reviewed plan, from `terraform show -json`. A re-plan in the apply job (a new state, or the
# gateway's pass 2) uses them, because values given only to the plan job (an image digest, runtime_enabled) are not in
# the apply job's environment.
REVIEWED_VARS_FILE = "reviewed.tfvars.json"
# Written next to the root only while a new state is planned; *_override.tf is git-ignored in every repository.
LOCAL_BACKEND_OVERRIDE = "zz_new_state_override.tf"


# ------------------------------------------------------------------------------------------------ settings
@dataclass(frozen=True, slots=True)
class Backend:
    tenant_id: str
    subscription_id: str
    resource_group: str
    storage_account: str
    container: str
    use_oidc: bool = True

    def config_args(self, key: str) -> list[str]:
        values = {
            "tenant_id": self.tenant_id,
            "subscription_id": self.subscription_id,
            "resource_group_name": self.resource_group,
            "storage_account_name": self.storage_account,
            "container_name": self.container,
            "key": key,
            "use_azuread_auth": "true",
        }
        if self.use_oidc:
            values["use_oidc"] = "true"
        return [f"-backend-config={k}={v}" for k, v in values.items()]


@dataclass(slots=True)
class Instance:
    name: str
    key: str
    file: str | None = None  # repository-relative path; may not exist (an app whose file was removed)
    delete_state_after_destroy: bool = False
    changes: bool = False
    summary: dict[str, int] = field(default_factory=dict)
    new_state: bool = False  # the state blob did not exist when the plan was made
    reviewed: list[str] = field(default_factory=list)  # "<address> <actions>" of the reviewed plan


@dataclass(slots=True)
class Stack:
    chdir: Path
    repository_root: Path
    backend: Backend
    state_key: str
    var_files: list[Path]
    instance_variable: str | None
    data_dir: Path
    runner: Runner


# ------------------------------------------------------------------------------------------------ instances
def split_key(state_key: str) -> tuple[str, str]:
    if state_key.count("{name}") != 1:
        raise ValueError("a state key for instances must contain {name} exactly once")
    prefix, suffix = state_key.split("{name}")
    return prefix, suffix


def split_glob(pattern: str) -> tuple[str, str]:
    """onboarding/dev/*.yaml -> ("onboarding/dev", ".yaml"). Only <dir>/*<extension> globs are supported."""
    directory, _, base = pattern.rpartition("/")
    if not directory or not base.startswith("*") or "*" in base[1:] or "/" in base:
        raise ValueError(f"glob must look like <dir>/*<extension>, not {pattern!r}")
    return directory, base[1:]


def present_files(repository_root: Path, pattern: str) -> dict[str, str]:
    """Instance name -> repository-relative path of every file matching the glob."""
    directory, extension = split_glob(pattern)
    found: dict[str, str] = {}
    folder = repository_root / directory
    if not folder.is_dir():
        return found
    for path in sorted(folder.iterdir()):
        if path.is_file() and fnmatch.fnmatch(path.name, f"*{extension}"):
            name = path.name[: -len(extension)] if extension else path.name
            if not NAME_PATTERN.match(name):
                raise ValueError(f"{directory}/{path.name}: the file name must be a lowercase app name")
            found[name] = f"{directory}/{path.name}"
    return found


def names_from_blobs(blobs: Sequence[str], state_key: str) -> list[str]:
    prefix, suffix = split_key(state_key)
    names = []
    for blob in blobs:
        if blob.startswith(prefix) and blob.endswith(suffix):
            name = blob[len(prefix) : len(blob) - len(suffix)] if suffix else blob[len(prefix) :]
            if NAME_PATTERN.match(name):
                names.append(name)
    return sorted(set(names))


def list_state_blobs(runner: Runner, backend: Backend, state_key: str) -> list[str]:
    prefix, _ = split_key(state_key)
    blobs = runner.json(
        [
            "az",
            "storage",
            "blob",
            "list",
            "--auth-mode",
            "login",
            "--account-name",
            backend.storage_account,
            "--container-name",
            backend.container,
            "--prefix",
            prefix,
            "--query",
            "[].name",
            "--output",
            "json",
        ]
    )
    return [str(b) for b in (blobs or [])]


def discover(spec: str, stack: Stack) -> list[Instance]:
    if spec == "single":
        if "{name}" in stack.state_key:
            raise ValueError("--instances single needs a state key without {name}")
        return [Instance(name="default", key=stack.state_key)]

    kind, _, pattern = spec.partition(":")
    if kind not in ("files", "orphans", "states") or not pattern:
        raise ValueError(f"unknown --instances {spec!r}")
    if not stack.instance_variable:
        raise ValueError(f"--instances {kind} needs --instance-variable")
    present = present_files(stack.repository_root, pattern)
    if kind == "files":
        return [Instance(name=n, key=stack.state_key.format(name=n), file=p) for n, p in sorted(present.items())]

    directory, extension = split_glob(pattern)
    names = names_from_blobs(list_state_blobs(stack.runner, stack.backend, stack.state_key), stack.state_key)
    instances = []
    for name in names:
        if name in present:
            if kind == "states":
                instances.append(Instance(name=name, key=stack.state_key.format(name=name), file=present[name]))
            continue
        instances.append(
            Instance(
                name=name,
                key=stack.state_key.format(name=name),
                file=f"{directory}/{name}{extension}",
                delete_state_after_destroy=True,
            )
        )
    return instances


# ------------------------------------------------------------------------------------------------ terraform
def change_set(plan_json: dict) -> list[str]:
    """The reviewed changes as comparable lines: every resource change except no-op and read."""
    lines = []
    for change in plan_json.get("resource_changes", []) or []:
        actions = change.get("change", {}).get("actions", [])
        if actions in (["no-op"], ["read"]):
            continue
        lines.append(f"{change.get('address', '?')} {','.join(actions)}")
    return sorted(lines)


def summarise(plan_json: dict) -> dict[str, int]:
    counts = {"create": 0, "update": 0, "replace": 0, "delete": 0}
    for change in plan_json.get("resource_changes", []) or []:
        actions = change.get("change", {}).get("actions", [])
        if actions in (["delete", "create"], ["create", "delete"]):
            counts["replace"] += 1
        elif actions == ["create"]:
            counts["create"] += 1
        elif actions == ["update"]:
            counts["update"] += 1
        elif actions == ["delete"]:
            counts["delete"] += 1
    return counts


def render_summary(title: str, instances: Sequence[Instance], destroy: bool) -> str:
    lines = [f"### {title}", "", "| Instance | State key | Changes | Create | Update | Replace | Delete |", "|---|---|---|---|---|---|---|"]
    for i in instances:
        s = i.summary or {}
        lines.append(
            f"| {i.name} | `{i.key}` | {'yes' if i.changes else 'no'} | {s.get('create', 0)} | {s.get('update', 0)} "
            f"| {s.get('replace', 0)} | {s.get('delete', 0)} |"
        )
    if not instances:
        lines.append("| (none) | | no | | | | |")
    if destroy:
        lines += ["", "This is a destroy plan."]
    return "\n".join(lines) + "\n"


def tf_env(stack: Stack, instance: Instance, file_path: Path | None) -> dict[str, str]:
    env = {
        # One data directory per root and instance: inits with different state keys never share .terraform.
        "TF_DATA_DIR": str(stack.data_dir / f"{stack.chdir.name}-{instance.name}"),
        "TF_IN_AUTOMATION": "true",
        "TF_INPUT": "false",
    }
    if stack.instance_variable and file_path is not None:
        env[f"TF_VAR_{stack.instance_variable}"] = str(file_path)
    return env


def var_file_args(stack: Stack) -> list[str]:
    return [f"-var-file={p}" for p in stack.var_files]


def state_exists(stack: Stack, key: str) -> bool:
    """True unless the state blob is known to be missing (a read: the plan identity may do it)."""
    result = stack.runner.run(
        [
            "az",
            "storage",
            "blob",
            "exists",
            "--auth-mode",
            "login",
            "--account-name",
            stack.backend.storage_account,
            "--container-name",
            stack.backend.container,
            "--name",
            key,
            "--query",
            "exists",
            "--output",
            "tsv",
        ]
    )
    return result.stdout.strip().lower() != "false"


def init_local(stack: Stack, env: dict[str, str]) -> None:
    """init against an empty local state (the override file of command_plan is in place)."""
    stack.runner.run(["terraform", f"-chdir={stack.chdir}", "init", "-input=false", "-reconfigure"], env=env, stream=True)


def init(stack: Stack, instance: Instance, env: dict[str, str]) -> None:
    stack.runner.run(
        ["terraform", f"-chdir={stack.chdir}", "init", "-input=false", "-reconfigure", *stack.backend.config_args(instance.key)],
        env=env,
        stream=True,
    )


def plan(stack: Stack, env: dict[str, str], out: Path, *, destroy: bool, lock: bool, extra_var_files: Sequence[Path] = ()) -> bool:
    """Return True when the plan has changes. extra_var_files come last, so their values win."""
    args = ["terraform", f"-chdir={stack.chdir}", "plan", "-input=false", "-detailed-exitcode", f"-out={out}"]
    if not lock:
        args.append("-lock=false")
    if destroy:
        args.append("-destroy")
    extra = [f"-var-file={p}" for p in extra_var_files]
    result = stack.runner.run([*args, *var_file_args(stack), *extra], env=env, check=False, stream=True)
    if result.code not in (0, 2):
        raise CommandError(args, result.code, "terraform plan failed (see the log above)")
    return result.code == 2


def show_json(stack: Stack, env: dict[str, str], plan_file: Path) -> dict:
    result = stack.runner.run(["terraform", f"-chdir={stack.chdir}", "show", "-json", str(plan_file)], env=env)
    return json.loads(result.stdout or "{}")


def show(stack: Stack, env: dict[str, str], plan_file: Path) -> dict[str, int]:
    return summarise(show_json(stack, env, plan_file))


def apply_plan(stack: Stack, env: dict[str, str], plan_file: Path) -> None:
    stack.runner.run(["terraform", f"-chdir={stack.chdir}", "apply", "-input=false", str(plan_file)], env=env, stream=True)


def delete_state(stack: Stack, instance: Instance) -> None:
    # Versioning and soft delete keep a copy (bootstrap state account settings).
    stack.runner.run(
        [
            "az",
            "storage",
            "blob",
            "delete",
            "--auth-mode",
            "login",
            "--account-name",
            stack.backend.storage_account,
            "--container-name",
            stack.backend.container,
            "--name",
            instance.key,
            "--output",
            "none",
        ]
    )
    print(f"deleted the emptied state {instance.key}")


def resolve_file(stack: Stack, instance: Instance) -> Path | None:
    return None if instance.file is None else (stack.repository_root / instance.file).resolve()


# ------------------------------------------------------------------------------------------------ commands
def command_plan(stack: Stack, spec: str, plan_dir: Path, *, destroy: bool, title: str) -> bool:
    plan_dir.mkdir(parents=True, exist_ok=True)
    instances = discover(spec, stack)
    for inst in instances:
        section(f"plan {'-destroy ' if destroy else ''}{inst.name} ({inst.key})")
        env = tf_env(stack, inst, resolve_file(stack, inst))
        out = (plan_dir / inst.name / PLAN_FILE).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        inst.new_state = not state_exists(stack, inst.key)
        override = stack.chdir / LOCAL_BACKEND_OVERRIDE
        if inst.new_state:
            print(f"{inst.name}: {inst.key} does not exist yet: planning from an empty state; the apply identity creates it")
            override.write_text('terraform {\n  backend "local" {}\n}\n', encoding="utf-8")
        try:
            if inst.new_state:
                init_local(stack, env)
            else:
                init(stack, inst, env)
            inst.changes = plan(stack, env, out, destroy=destroy, lock=False)
            plan_json = show_json(stack, env, out)
        finally:
            if inst.new_state:
                override.unlink(missing_ok=True)
        inst.summary = summarise(plan_json)
        inst.reviewed = change_set(plan_json)
        reviewed_vars = {name: v.get("value") for name, v in (plan_json.get("variables") or {}).items()}
        (out.parent / REVIEWED_VARS_FILE).write_text(json.dumps(reviewed_vars, indent=2), encoding="utf-8")
        if inst.summary.get("delete") or inst.summary.get("replace"):
            if destroy:
                print(f"{inst.name}: destroys {inst.summary.get('delete', 0)} resources")
            else:
                warning(f"{title}/{inst.name}: the plan deletes or replaces resources; read the plan before approving.")
    has_changes = any(i.changes for i in instances)
    (plan_dir / "instances.json").write_text(
        json.dumps({"destroy": destroy, "instances": [asdict(i) for i in instances]}, indent=2), encoding="utf-8"
    )
    summary_path = plan_dir / "summary.md"
    summary_path.write_text(render_summary(title, instances, destroy), encoding="utf-8")
    upload_summary(str(summary_path.resolve()))
    print(summary_path.read_text(encoding="utf-8"))
    set_output("hasChanges", has_changes)
    return has_changes


def load_instances(plan_dir: Path) -> tuple[bool, list[Instance]]:
    data = json.loads((plan_dir / "instances.json").read_text(encoding="utf-8"))
    return bool(data.get("destroy")), [Instance(**i) for i in data["instances"]]


def command_apply(stack: Stack, plan_dir: Path, *, max_passes: int) -> None:
    if max_passes < 1:
        raise ValueError("max-passes must be at least 1")
    destroy, instances = load_instances(plan_dir)
    for inst in instances:
        if not inst.changes:
            print(f"{inst.name}: no changes in the saved plan")
            continue
        env = tf_env(stack, inst, resolve_file(stack, inst))
        reviewed_vars = (plan_dir / inst.name / REVIEWED_VARS_FILE).resolve()
        same_inputs = [reviewed_vars] if reviewed_vars.exists() else []
        # With the apply identity, init also creates the state blob when it is new.
        init(stack, inst, env)
        if inst.new_state:
            # The saved plan was made from an empty local state, so it cannot be applied to the backend: plan again
            # from the (now created, still empty) state and apply that plan only if it holds exactly the reviewed changes.
            section(f"apply {inst.name} ({inst.key}), pass 1: the new state, checked against the reviewed plan")
            out = (plan_dir / inst.name / NEW_STATE_PLAN_FILE).resolve()
            plan(stack, env, out, destroy=destroy, lock=True, extra_var_files=same_inputs)
            got = change_set(show_json(stack, env, out))
            if got != sorted(inst.reviewed):
                added = sorted(set(got) - set(inst.reviewed))
                missing = sorted(set(inst.reviewed) - set(got))
                raise ValueError(
                    f"{inst.name}: the plan against the new state differs from the reviewed plan "
                    f"(not reviewed: {added[:5]}; reviewed but gone: {missing[:5]}). Nothing was applied: run the pipeline again."
                )
            apply_plan(stack, env, out)
        else:
            section(f"apply {inst.name} ({inst.key}), pass 1: the saved plan")
            apply_plan(stack, env, (plan_dir / inst.name / PLAN_FILE).resolve())
        if destroy:
            if inst.delete_state_after_destroy:
                delete_state(stack, inst)
            continue
        for number in range(2, max_passes + 1):
            # The apply identity re-plans: a change only the first apply made possible (the gateway closing its
            # public access once its private endpoint exists, ADR-035) is applied in the same approved run.
            section(f"apply {inst.name}, pass {number}: re-plan with the apply identity")
            out = (plan_dir / inst.name / f"pass{number}.tfplan").resolve()
            if not plan(stack, env, out, destroy=False, lock=True, extra_var_files=same_inputs):
                print(f"{inst.name}: converged after {number - 1} pass(es)")
                break
            apply_plan(stack, env, out)
        else:
            if max_passes > 1:
                print(f"{inst.name}: applied {max_passes} passes")


def command_direct(stack: Stack, spec: str, *, destroy: bool, work_dir: Path) -> None:
    instances = discover(spec, stack)
    for inst in instances:
        section(f"{'destroy' if destroy else 'converge'} {inst.name} ({inst.key})")
        env = tf_env(stack, inst, resolve_file(stack, inst))
        init(stack, inst, env)
        out = (work_dir / inst.name / PLAN_FILE).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        if plan(stack, env, out, destroy=destroy, lock=True):
            inst.summary = show(stack, env, out)
            print(json.dumps({inst.name: inst.summary}))
            apply_plan(stack, env, out)
        else:
            print(f"{inst.name}: nothing to {'destroy' if destroy else 'change'}")
        if destroy and inst.delete_state_after_destroy:
            delete_state(stack, inst)


# ------------------------------------------------------------------------------------------------ CLI
def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["plan", "apply", "destroy", "converge", "list"])
    parser.add_argument("--chdir", required=True, type=Path, help="the Terraform root")
    parser.add_argument("--repository-root", type=Path, help="root of the checkout the globs are relative to")
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--subscription-id", required=True)
    parser.add_argument("--state-resource-group", required=True)
    parser.add_argument("--state-account", required=True)
    parser.add_argument("--state-container", required=True)
    parser.add_argument("--state-key", required=True)
    parser.add_argument("--no-oidc", action="store_true", help="local runs: the backend uses the Azure CLI login")
    parser.add_argument("--var-file", action="append", default=[], help="repeatable or comma-separated; relative to --repository-root")
    parser.add_argument("--instances", default="single")
    parser.add_argument("--instance-variable", help="Terraform variable that receives an instance's file path")
    parser.add_argument("--plan-dir", type=Path, help="plan/apply: where saved plans and instances.json live")
    parser.add_argument("--destroy", action="store_true", help="plan: plan a destroy")
    parser.add_argument("--max-passes", type=int, default=1)
    parser.add_argument("--title", default="terraform")
    parser.add_argument("--data-dir", type=Path, help="TF_DATA_DIR base (default: a temporary directory)")
    return parser.parse_args(argv)


def build_stack(args: argparse.Namespace, runner: Runner) -> Stack:
    chdir = args.chdir.resolve()
    if not chdir.is_dir():
        raise ValueError(f"--chdir {chdir} is not a directory")
    repository_root = (args.repository_root or chdir).resolve()
    var_files = []
    for value in args.var_file:
        # Pipelines pass one comma-separated list; relative paths are relative to the repository root.
        for item in (v.strip() for v in value.split(",")):
            if not item:
                continue
            path = Path(item) if Path(item).is_absolute() else repository_root / item
            if not path.is_file():
                raise ValueError(f"var file {path} does not exist")
            var_files.append(path.resolve())
    base = os.environ.get("AGENT_TEMPDIRECTORY") or tempfile.gettempdir()
    cache = os.environ.get("TF_PLUGIN_CACHE_DIR")
    if cache:
        Path(cache).mkdir(parents=True, exist_ok=True)  # Terraform does not create it
    return Stack(
        chdir=chdir,
        repository_root=repository_root,
        backend=Backend(
            tenant_id=args.tenant_id,
            subscription_id=args.subscription_id,
            resource_group=args.state_resource_group,
            storage_account=args.state_account,
            container=args.state_container,
            use_oidc=not args.no_oidc,
        ),
        state_key=args.state_key,
        var_files=var_files,
        instance_variable=args.instance_variable,
        data_dir=(args.data_dir or Path(base) / "tfdata").resolve(),
        runner=runner,
    )


def main(argv: Sequence[str] | None = None, runner: Runner | None = None, out: Callable[[str], None] = print) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        stack = build_stack(args, runner or Runner())
        if args.command == "list":
            for inst in discover(args.instances, stack):
                out(inst.name)
        elif args.command == "plan":
            if not args.plan_dir:
                raise ValueError("plan needs --plan-dir")
            command_plan(stack, args.instances, args.plan_dir.resolve(), destroy=args.destroy, title=args.title)
        elif args.command == "apply":
            if not args.plan_dir:
                raise ValueError("apply needs --plan-dir")
            command_apply(stack, args.plan_dir.resolve(), max_passes=args.max_passes)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                command_direct(stack, args.instances, destroy=args.command == "destroy", work_dir=Path(tmp))
    except (CommandError, ValueError, RuntimeError) as exc:
        print(f"terraform_stack: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
