"""The stage graph every pipeline expands to, for every runtime parameter value (offline, scripts/ado_expand.py).

Checks what only a run would otherwise show: stage names unique, dependencies and gate outputs wired, and each
pipeline using exactly the service connections and environments the bootstrap authorises (devops-authorizations.tf).
The platform project's pipelines (lab-up, lab-down included) touch no agent, and the agent workload's -up and -down
pipelines, in its own project, follow lab-up and run before lab-down (ADR-047). A workload with two container agents
expands to one image, one smoke test and one promotion per agent (ADR-052).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

import ado_expand as ax

REPOS = ("aiplz-platform", "aiplz-gateway-config", "agent-staff-assistant")
PIPELINES = {
    "aiplz-platform-ci": "aiplz-platform",
    "aiplz-platform-cd": "aiplz-platform",
    "lab-up": "aiplz-platform",
    "lab-down": "aiplz-platform",
    "aiplz-gateway-config-ci": "aiplz-gateway-config",
    "aiplz-gateway-config-cd": "aiplz-gateway-config",
    "agent-staff-assistant-ci": "agent-staff-assistant",
    "agent-staff-assistant-cd": "agent-staff-assistant",
    "agent-staff-assistant-up": "agent-staff-assistant",
    "agent-staff-assistant-down": "agent-staff-assistant",
}
PLATFORM_REPOS = ("aiplz-platform", "aiplz-gateway-config")


def connections(repo: str, roles: tuple[str, ...], envs: tuple[str, ...] = ("dev", "prod")) -> set[str]:
    return {f"sc-{repo}-{e}-{r}" for e in envs for r in roles}


# What bootstrap/devops-authorizations.tf grants each pipeline (kept in step by hand: change both together).
ALLOWED_CONNECTIONS = {
    "aiplz-platform-ci": connections("aiplz-platform", ("plan",)),
    "aiplz-platform-cd": connections("aiplz-platform", ("plan", "apply")),
    "lab-up": set().union(*(connections(r, ("plan", "apply")) for r in PLATFORM_REPOS)),
    "lab-down": set().union(*(connections(r, ("apply",)) for r in PLATFORM_REPOS)),
    "aiplz-gateway-config-ci": connections("aiplz-gateway-config", ("plan",)),
    "aiplz-gateway-config-cd": connections("aiplz-gateway-config", ("plan", "apply")),
    "agent-staff-assistant-ci": connections("agent-staff-assistant", ("plan",)),
    "agent-staff-assistant-cd": connections("agent-staff-assistant", ("plan", "apply")),
    "agent-staff-assistant-up": connections("agent-staff-assistant", ("plan", "apply")),
    "agent-staff-assistant-down": connections("agent-staff-assistant", ("apply",)),
}
ALLOWED_ENVIRONMENTS = {
    "aiplz-platform-ci": set(),
    "aiplz-platform-cd": {"aiplz-platform-dev", "aiplz-platform-prod"},
    "lab-up": {f"{r}-{e}" for r in PLATFORM_REPOS for e in ("dev", "prod")},
    "lab-down": set(),
    "aiplz-gateway-config-ci": set(),
    "aiplz-gateway-config-cd": {"aiplz-gateway-config-dev", "aiplz-gateway-config-prod"},
    "agent-staff-assistant-ci": set(),
    "agent-staff-assistant-cd": {"agent-staff-assistant-dev", "agent-staff-assistant-prod"},
    "agent-staff-assistant-up": {"agent-staff-assistant-dev", "agent-staff-assistant-prod"},
    "agent-staff-assistant-down": set(),
}


@pytest.fixture(scope="module")
def repositories() -> dict[str, Path]:
    lab = Path(__file__).resolve().parents[3]
    found = {name: lab / name for name in REPOS if (lab / name / "pipelines").is_dir()}
    if len(found) < 3:
        pytest.skip("the three repositories are not side by side")
    return found


def runs(repositories: dict[str, Path], name: str) -> list[tuple[dict, dict]]:
    path = repositories[PIPELINES[name]] / "pipelines" / f"{name}.yml"
    return [(combo, ax.expand_pipeline(path, repositories, combo)) for combo in ax.parameter_combinations(path)]


def stage(pipeline: dict, name: str) -> dict:
    return next(s for s in pipeline["stages"] if s["stage"] == name)


@pytest.mark.parametrize("name", sorted(PIPELINES))
def test_graph_is_consistent(repositories, name) -> None:
    for combo, pipeline in runs(repositories, name):
        assert ax.stage_problems(pipeline) == [], (name, combo)


@pytest.mark.parametrize("name", sorted(PIPELINES))
def test_apply_stages_do_not_depend_on_earlier_skips(repositories, name) -> None:
    # An unchanged stack skips its apply stage; with succeeded() every later apply stage would be skipped too.
    for combo, pipeline in runs(repositories, name):
        for s in pipeline["stages"]:
            if s["stage"].startswith("apply_"):
                plan = "plan_" + s["stage"][len("apply_") :]
                assert "succeeded()" not in s["condition"], (name, combo, s["stage"])
                assert f"dependencies.{plan}.result" in s["condition"], (name, combo, s["stage"])
                assert f"dependencies.{plan}.outputs['plan.plan.hasChanges']" in s["condition"], (name, combo, s["stage"])


@pytest.mark.parametrize("name", sorted(PIPELINES))
def test_only_authorised_connections_and_environments(repositories, name) -> None:
    for combo, pipeline in runs(repositories, name):
        assert ax.service_connections(pipeline) <= ALLOWED_CONNECTIONS[name], (name, combo)
        assert ax.deployment_environments(pipeline) <= ALLOWED_ENVIRONMENTS[name], (name, combo)


def test_lab_down_never_waits_for_an_approval(repositories) -> None:
    # ADR-028: teardown jobs are plain jobs, and the environment is torn down in reverse order, tag last. The agents
    # are not in it (ADR-047): their own -down runs first.
    for combo, pipeline in runs(repositories, "lab-down"):
        assert ax.deployment_environments(pipeline) == set()
        envs = ["dev", "prod"] if combo["environment"] == "both" else [combo["environment"]]
        assert [s["stage"] for s in pipeline["stages"]] == [
            n for e in envs for n in (f"lab_gate_{e}", f"gwcfg_{e}_down", f"platform_{e}_down", f"lab_down_{e}")
        ]
        for e in envs:
            assert stage(pipeline, f"lab_gate_{e}")["dependsOn"] == []  # each environment's chain is independent
            assert "gate.check.isUp" in stage(pipeline, f"lab_down_{e}")["condition"]


def test_lab_down_runs_nightly_even_without_changes(repositories) -> None:
    path = repositories["aiplz-platform"] / "pipelines" / "lab-down.yml"
    schedule = ax.load(path)["schedules"][0]
    assert schedule["cron"] == "0 2 * * *"
    assert schedule["always"] is True


def test_gateway_config_down_destroys_apis_then_agents_then_landing_zones(repositories) -> None:
    pipeline = runs(repositories, "lab-down")[0][1]
    steps = ax.steps_of(stage(pipeline, "gwcfg_dev_down")["jobs"][0])
    scripts = [s["inputs"]["inlineScript"] for s in steps if "inputs" in s]
    assert "stacks/apis" in scripts[0]
    assert "states:onboarding/dev/*.yaml" in scripts[1]
    assert "states:onboarding/dev/landing-zones/*.yaml" in scripts[2]  # one peering per landing zone, last (ADR-052)


def test_lab_up_order_and_two_passes(repositories) -> None:
    for combo, pipeline in runs(repositories, "lab-up"):
        e = combo["environment"]
        names = [s["stage"] for s in pipeline["stages"]]
        assert names[0] == f"lab_up_{e}"  # lab-state=up first
        assert names.index(f"apply_platform_{e}_gateway") < names.index(f"lab_up_{e}") + 11
        assert not any("agent" in n for n in names)  # the agents come up in their own projects (ADR-047)
        if not combo["platformOnly"]:
            # gateway-config: landing-zone attachments, agent onboarding, APIs, removed agents, removed landing zones.
            order = [
                f"apply_platform_{e}_gateway",
                f"plan_gwcfg_{e}_landing_zones",
                f"plan_gwcfg_{e}_onboarding",
                f"plan_gwcfg_{e}_apis",
                f"apply_gwcfg_{e}_orphans",
                f"apply_gwcfg_{e}_landing_zone_orphans",
                f"lab_prove_{e}",
            ]
            assert [names.index(n) for n in order] == sorted(names.index(n) for n in order)
            assert stage(pipeline, f"plan_gwcfg_{e}_landing_zones")["dependsOn"] == [
                f"plan_platform_{e}_gateway",
                f"apply_platform_{e}_gateway",
            ]
            assert set(stage(pipeline, f"plan_gwcfg_{e}_onboarding")["dependsOn"]) >= {
                f"plan_gwcfg_{e}_landing_zones",
                f"apply_gwcfg_{e}_landing_zones",
            }
            prove = stage(pipeline, f"lab_prove_{e}")
            assert set(prove["dependsOn"]) == {
                f"{k}_{x}_{e}_{y}"
                for k, x, y in [
                    ("plan", "platform", "gateway"),
                    ("apply", "platform", "gateway"),
                    ("plan", "gwcfg", "landing_zone_orphans"),
                    ("apply", "gwcfg", "landing_zone_orphans"),
                ]
            }
            # It triggers the agents: skipped when anything before it failed, not when an apply had no changes.
            assert prove["condition"] == "and(not(failed()), not(canceled()))"
        else:
            assert not any(n.startswith(("plan_gwcfg", "lab_prove")) for n in names)  # nothing triggers an agent
        gateway = ax.steps_of(stage(pipeline, f"apply_platform_{e}_gateway")["jobs"][0])
        assert any("--max-passes 2" in s.get("inputs", {}).get("inlineScript", "") for s in gateway)


def test_platform_pipelines_declare_no_agent_repository(repositories) -> None:
    for name, repo in PIPELINES.items():
        if repo in PLATFORM_REPOS:
            for _, pipeline in runs(repositories, name):
                declared = [r["name"] for r in (pipeline.get("resources") or {}).get("repositories") or []]
                assert not any("agent-" in n for n in declared), (name, declared)


def test_repository_resources_are_in_the_platform_project_on_the_release_branch(repositories) -> None:
    # Every repository a pipeline declares lives in the platform team's project; the other repositories take
    # aiplz-platform from its protected release branch (a tag fails prod's branch check, ADR-054), lab-up and
    # lab-down deploy the latest main.
    for name, repo in PIPELINES.items():
        for _, pipeline in runs(repositories, name):
            for r in (pipeline.get("resources") or {}).get("repositories") or []:
                assert r["name"].split("/")[0] == "ai-platform", (name, r)
                expected = "refs/heads/main" if repo == "aiplz-platform" else "refs/heads/release/v1"
                assert r["ref"] == expected, (name, r)


def test_agent_up_follows_lab_up_per_environment(repositories) -> None:
    lab_up = {c["environment"]: {s["stage"] for s in p["stages"]} for c, p in runs(repositories, "lab-up") if not c["platformOnly"]}
    for combo, pipeline in runs(repositories, "agent-staff-assistant-up"):
        resources = ax.pipeline_resources(pipeline)
        assert set(resources) == {"labUpDev", "labUpProd"}
        for alias, e in (("labUpDev", "dev"), ("labUpProd", "prod")):
            r = resources[alias]
            assert r["project"] == "ai-platform"
            assert r["source"] == "\\aiplz-platform\\lab-up"  # lab-up's folder (the bootstrap's definition path)
            assert r["trigger"]["branches"]["include"] == ["main"]
            assert r["trigger"]["stages"] == [f"lab_prove_{e}"]
            assert f"lab_prove_{e}" in lab_up[e]  # the stage filter names a stage lab-up really has
        names = [s["stage"] for s in pipeline["stages"]]
        envs = {"auto": ["dev", "prod"], "dev": ["dev"], "prod": ["prod"]}[combo["environment"]]
        assert {e for n in names for e in ("dev", "prod") if f"_{e}_" in f"{n}_"} == set(envs)  # only the chains asked for
        for e in envs:
            gate = stage(pipeline, f"agent_gate_{e}")
            assert gate["dependsOn"] == []  # each environment's chain is independent
            want = {
                "dev": "ne(variables['Resources.TriggeringAlias'], 'labUpProd')",
                "prod": "eq(variables['Resources.TriggeringAlias'], 'labUpProd')",
            }
            assert (want[e] in gate["condition"]) == (combo["environment"] == "auto"), (combo, gate["condition"])
            chain = [f"agent_gate_{e}", f"agent_{e}_image", f"plan_agent_{e}_infra", f"apply_agent_{e}_infra", f"agent_{e}_smoke"]
            assert [names.index(n) for n in chain] == sorted(names.index(n) for n in chain)
            for n in (chain[1], chain[2], chain[4]):  # the apply follows its plan
                assert f"dependencies.agent_gate_{e}.outputs['gate.check.isUp']" in stage(pipeline, n)["condition"]
            image = ax.steps_of(stage(pipeline, f"agent_{e}_image")["jobs"][0])
            assert any('image_tags.py" resolve' in s.get("inputs", {}).get("inlineScript", "") for s in image)
        assert not any(s["stage"].endswith("_promote") for s in pipeline["stages"])


def test_agent_deployment_jobs_download_only_their_own_plan(repositories) -> None:
    # A deployment job without a download step would fetch every artifact of every pipeline resource (lab-up's, in
    # another project); terraform-apply.yml names its saved plan instead.
    for combo, pipeline in runs(repositories, "agent-staff-assistant-up"):
        for s in pipeline["stages"]:
            for job in s["jobs"]:
                if "deployment" in job:
                    downloads = [st for st in ax.steps_of(job) if "download" in st]
                    assert downloads, (combo, s["stage"])
                    assert all(d["download"] == "current" and d.get("artifact") for d in downloads), (combo, s["stage"])


def test_agent_down_runs_nightly_before_lab_down_without_approval(repositories) -> None:
    path = repositories["agent-staff-assistant"] / "pipelines" / "agent-staff-assistant-down.yml"
    schedule = ax.load(path)["schedules"][0]
    assert schedule["cron"] == "30 1 * * *"  # lab-down: 0 2 * * *
    assert schedule["always"] is True
    assert schedule["branches"]["include"] == ["main"]
    for combo, pipeline in runs(repositories, "agent-staff-assistant-down"):
        assert ax.deployment_environments(pipeline) == set()
        envs = ["dev", "prod"] if combo["environment"] == "both" else [combo["environment"]]
        assert [s["stage"] for s in pipeline["stages"]] == [n for e in envs for n in (f"agent_gate_{e}", f"agent_{e}_down")]
        for e in envs:
            assert stage(pipeline, f"agent_gate_{e}")["dependsOn"] == []
            assert all(c.endswith("-apply") for c in ax.service_connections(pipeline))


def test_cd_stages_are_gated_before_any_approval(repositories) -> None:
    pipeline = runs(repositories, "aiplz-platform-cd")[0][1]
    for s in pipeline["stages"]:
        if s["stage"].startswith(("plan_platform_dev", "plan_platform_prod")):
            gate = "platform_gate_dev" if "_dev_" in s["stage"] else "platform_gate_prod"
            assert f"dependencies.{gate}.outputs['gate.check.isUp']" in s["condition"]
        if s["stage"].startswith("apply_"):
            assert "outputs['plan.plan.hasChanges']" in s["condition"]  # no changes, no approval (ADR-033)
    governance = stage(pipeline, "plan_platform_shared_governance")
    assert "gate.check.isUp" not in governance["condition"]  # subscription-wide: applies while both are down


def test_agent_prod_needs_dev_smoke_and_the_same_digest(repositories) -> None:
    pipeline = runs(repositories, "agent-staff-assistant-cd")[0][1]
    prod = stage(pipeline, "plan_agent_prod_infra")
    assert "dependencies.agent_dev_smoke.result" in prod["condition"]
    variables = prod["jobs"][0]["variables"]
    assert any("stageDependencies.agent_build.image.outputs['image.images']" in str(v) for v in variables)
    promote = next(j for j in stage(pipeline, "agent_prod_smoke")["jobs"] if j.get("job") == "promote_staff_assistant_asst")
    assert "env-prod" in str(promote)
    assert "image.ref_staff_assistant_asst" in str(promote["variables"])


# ------------------------------------------------------------------------------------------------ several agents (ADR-052)
TWO_AGENTS = ['"staff-assistant:asst"', '"leave-planner:leave"']


@pytest.fixture(scope="module")
def two_agent_repositories(repositories, tmp_path_factory) -> dict[str, Path]:
    """The agent repository's pipelines with a second container agent in both agent lists (build.yml, deploy.yml)."""
    root = tmp_path_factory.mktemp("workload") / "agent-staff-assistant"
    shutil.copytree(repositories["agent-staff-assistant"] / "pipelines", root / "pipelines")
    for name in ("build.yml", "deploy.yml"):
        path = root / "pipelines" / "stages" / name
        text = path.read_text(encoding="utf-8")
        one = '    default:\n      - "staff-assistant:asst"\n'
        assert text.count(one) == 1, name  # the list this test widens
        path.write_text(text.replace(one, "    default:\n" + "".join(f"      - {a}\n" for a in TWO_AGENTS)), encoding="utf-8")
    return {**repositories, "agent-staff-assistant": root}


def test_two_agents_build_deploy_smoke_and_promote_each(two_agent_repositories) -> None:
    pipeline = runs(two_agent_repositories, "agent-staff-assistant-cd")[0][1]
    assert ax.stage_problems(pipeline) == []
    assert ax.service_connections(pipeline) <= ALLOWED_CONNECTIONS["agent-staff-assistant-cd"]
    # One image per agent, from its own folder, then one step resolving both digests.
    steps = ax.steps_of(stage(pipeline, "agent_build")["jobs"][0])
    builds = [s for s in steps if str(s.get("name", "")).startswith("build_")]
    assert [s["name"] for s in builds] == ["build_staff_assistant_asst", "build_leave_planner_leave"]
    digest = next(s for s in steps if s.get("name") == "image")["inputs"]["inlineScript"]
    assert "--agents staff-assistant:asst leave-planner:leave" in digest
    for e in ("dev", "prod"):
        # Terraform gets every agent's image in one map; both run in the one landing zone.
        plan = stage(pipeline, f"plan_agent_{e}_infra")
        assert any("image.images" in str(v) for v in plan["jobs"][0]["variables"])
        smoke = {j.get("job"): j for j in stage(pipeline, f"agent_{e}_smoke")["jobs"]}
        assert set(smoke) == {
            "smoke_staff_assistant_asst",
            "smoke_leave_planner_leave",
            "promote_staff_assistant_asst",
            "promote_leave_planner_leave",
        }
        for agent, job in (("staff-assistant:asst", "staff_assistant_asst"), ("leave-planner:leave", "leave_planner_leave")):
            run = ax.steps_of(smoke[f"smoke_{job}"])[-1]["inputs"]["inlineScript"]
            assert f"--agent {agent}" in run
            assert f"image.ref_{job}" in smoke[f"smoke_{job}"]["condition"]  # skipped when the agent has no image
            promote = smoke[f"promote_{job}"]
            assert promote["dependsOn"] == f"smoke_{job}"  # an agent's tag moves only after its own smoke test
            assert f"image.ref_{job}" in str(promote["variables"])
            assert f"env-{e}" in ax.steps_of(promote)[-1]["inputs"]["inlineScript"]


def test_two_agents_in_ci_and_up(two_agent_repositories) -> None:
    ci = runs(two_agent_repositories, "agent-staff-assistant-ci")[0][1]
    assert ax.stage_problems(ci) == []
    jobs = {j.get("job") for j in stage(ci, "agent_build")["jobs"]}
    assert jobs == {"workload", "unit_staff_assistant_asst", "unit_leave_planner_leave", "image"}
    image = ax.steps_of(stage(ci, "agent_build")["jobs"][-1])
    assert sum("docker build" in s.get("bash", "") for s in image) == 2
    current = ax.steps_of(stage(ci, "agent_dev_image")["jobs"][0])
    assert any(
        "current" in s.get("inputs", {}).get("inlineScript", "") and "leave-planner:leave" in s["inputs"]["inlineScript"] for s in current
    )
    for combo, up in runs(two_agent_repositories, "agent-staff-assistant-up"):
        assert ax.stage_problems(up) == [], combo
        for s in up["stages"]:
            if s["stage"].endswith("_image"):
                resolve = ax.steps_of(s["jobs"][0])[-1]["inputs"]["inlineScript"]
                assert "resolve" in resolve
                assert "--agents staff-assistant:asst leave-planner:leave" in resolve


def test_ci_never_applies(repositories) -> None:
    for name in ("aiplz-platform-ci", "aiplz-gateway-config-ci", "agent-staff-assistant-ci"):
        for _, pipeline in runs(repositories, name):
            assert not any(s["stage"].startswith("apply_") for s in pipeline["stages"])
            assert ax.deployment_environments(pipeline) == set()


def test_pipeline_resources_are_checked() -> None:
    deploy = {"deployment": "apply", "environment": "x", "strategy": {"runOnce": {"deploy": {"steps": [{"bash": "true"}]}}}}
    pipeline = {
        "resources": {"pipelines": [{"pipeline": "labUpDev", "project": "ai-platform", "source": "lab-up"}]},
        "stages": [
            {
                "stage": "a",
                "dependsOn": [],
                "condition": "eq(variables['Resources.TriggeringAlias'], 'labUpProd')",
                "jobs": [deploy, {"job": "j", "steps": [{"download": "other"}]}],
            }
        ],
    }
    problems = ax.stage_problems(pipeline)
    assert any("labUpProd, not a pipeline resource" in p for p in problems)
    assert any("download from other" in p for p in problems)
    assert any("no download step" in p for p in problems)


def test_aliases_follow_cross_project_repository_names(tmp_path: Path) -> None:
    platform, agent = tmp_path / "aiplz-platform", tmp_path / "agent-x"
    (platform / "pipelines").mkdir(parents=True)
    (agent / "pipelines").mkdir(parents=True)
    (platform / "pipelines" / "t.yml").write_text("stages:\n  - stage: from_platform\n    dependsOn: []\n    jobs: []\n")
    (agent / "pipelines" / "p.yml").write_text(
        "resources:\n  repositories:\n    - repository: tpl\n      type: git\n      name: ai-platform/aiplz-platform\n"
        "stages:\n  - template: pipelines/t.yml@tpl\n"
    )
    pipeline = ax.expand_pipeline(agent / "pipelines" / "p.yml", {"aiplz-platform": platform}, {})
    assert [s["stage"] for s in pipeline["stages"]] == ["from_platform"]
