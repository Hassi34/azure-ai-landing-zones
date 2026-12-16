"""Pipeline YAML tests (python3 -m unittest discover -s pipelines/tests).

Every YAML file parses; portal.yml and ci.yml expand for each branch and action with zava-platform's
templates (PLATFORM_ROOT, default ../zava-platform next to this repository): every template reference
resolves, every parameter is declared, stage dependencies exist, and each environment uses only its own
variable group, service connection and Azure DevOps environment. The values the deploy stage reads from
`terraform output` must exist in infra/outputs.tf.
"""

from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

import yaml

from expand import Expander, TemplateError, walk

REPO = Path(__file__).resolve().parents[2]
PLATFORM = Path(os.environ.get("PLATFORM_ROOT", REPO.parent / "zava-platform")).resolve()
PIPELINES = REPO / "pipelines"


def expand(file: str, branch: str, **parameters: object) -> dict:
    expander = Expander(REPO, {"zava-platform": PLATFORM}, {"Build.SourceBranch": branch})
    return expander.pipeline(PIPELINES / file, parameters)


def stages(document: dict) -> dict[str, dict]:
    names = [s["stage"] for s in document["stages"]]
    assert len(names) == len(set(names)), f"duplicate stage names: {names}"
    return {s["stage"]: s for s in document["stages"]}


class ParseTest(unittest.TestCase):
    def test_every_yaml_file_parses(self) -> None:
        files = sorted(PIPELINES.rglob("*.yml"))
        self.assertGreaterEqual(len(files), 6)
        for path in files:
            with self.subTest(path=path.name), path.open() as f:
                self.assertIsInstance(yaml.safe_load(f), dict)

    def test_platform_checkout_is_available(self) -> None:
        self.assertTrue((PLATFORM / "pipelines/templates/stages/terraform-layer.yml").is_file(), f"zava-platform not found at {PLATFORM}")


class PortalPipelineTest(unittest.TestCase):
    def check_environment(self, document: dict, env: str) -> None:
        for node in walk(document):
            if "group" in node:
                self.assertEqual(node["group"], f"vg-portal-{env}")
            if "environment" in node and "deployment" in node:
                self.assertEqual(node["environment"], f"portal-{env}")
            if node.get("task", "").startswith("AzureCLI@"):
                self.assertEqual(node["inputs"]["azureSubscription"], f"sc-portal-{env}-apply")
            if "checkout" in node:
                self.assertIn(node["checkout"], ("self", "zava-platform"))
                self.assertIn(node.get("path"), ("s/zava-agent-portal", "s/zava-platform"))
        for stage in document["stages"]:
            depends = stage.get("dependsOn") or []
            for dependency in [depends] if isinstance(depends, str) else depends:
                self.assertIn(dependency, stages(document), f"{stage['stage']} depends on a missing stage")

    def test_branches_choose_the_environment(self) -> None:
        cases = {
            "refs/heads/develop": "dev",
            "refs/heads/feature/x": "dev",
            "refs/heads/main": "prod",
            "refs/heads/release/1.0": "prod",
            "refs/heads/hotfix/fix": "prod",
        }
        for branch, env in cases.items():
            with self.subTest(branch=branch):
                document = expand("portal.yml", branch)
                self.assertEqual(
                    list(stages(document)),
                    ["validate", "build", f"plan_portal_{env}_infra", f"apply_portal_{env}_infra", f"deploy_portal_{env}"],
                )
                self.check_environment(document, env)

    def test_apply_and_deploy_run_on_the_environments_branch_only(self) -> None:
        for branch, env, apply_branch in (("refs/heads/develop", "dev", "refs/heads/develop"), ("refs/heads/main", "prod", "refs/heads/main")):
            s = stages(expand("portal.yml", branch))
            self.assertIn(f"eq(variables['Build.SourceBranch'], '{apply_branch}')", s[f"apply_portal_{env}_infra"]["condition"])
            self.assertIn(f"eq(variables['Build.SourceBranch'], '{apply_branch}')", s[f"deploy_portal_{env}"]["condition"])
            self.assertEqual(
                s[f"deploy_portal_{env}"]["dependsOn"], ["build", f"plan_portal_{env}_infra", f"apply_portal_{env}_infra"]
            )
            self.assertEqual(s[f"plan_portal_{env}_infra"]["dependsOn"], ["validate"])

    def test_infra_stage_uses_the_portal_root_and_state_key(self) -> None:
        s = stages(expand("portal.yml", "refs/heads/develop"))
        plan = s["plan_portal_dev_infra"]["jobs"][0]
        scripts = "\n".join(step.get("bash", "") for step in plan["steps"])
        self.assertIn('-var-file="environments/dev.tfvars"', scripts)
        self.assertIn("key=infra.tfstate", scripts)
        self.assertIn("-lock=false", scripts)
        working = {step.get("workingDirectory") for step in plan["steps"] if "bash" in step}
        self.assertIn("$(Pipeline.Workspace)/s/zava-agent-portal/infra", working)
        checkouts = [step["checkout"] for step in plan["steps"] if "checkout" in step]
        self.assertEqual(checkouts, ["self", "zava-platform"])

    def test_destroy_runs_only_the_infrastructure(self) -> None:
        for branch, env in (("refs/heads/develop", "dev"), ("refs/heads/main", "prod")):
            document = expand("portal.yml", branch, action="destroy", allowProtectedDeletes=True)
            s = stages(document)
            self.assertEqual(list(s), [f"plan_portal_{env}_infra", f"apply_portal_{env}_infra"])
            plan_script = "\n".join(step.get("bash", "") for step in s[f"plan_portal_{env}_infra"]["jobs"][0]["steps"])
            self.assertIn("-destroy", plan_script)
            guard = next(step for step in s[f"plan_portal_{env}_infra"]["jobs"][0]["steps"] if "delete_guard.py" in step.get("bash", ""))
            self.assertIs(guard["env"]["ALLOW_PROTECTED_DELETES"], True)

    def test_unknown_action_is_rejected(self) -> None:
        with self.assertRaises(TemplateError):
            expand("portal.yml", "refs/heads/develop", action="redeploy")

    def test_deploy_reads_existing_terraform_outputs(self) -> None:
        outputs = set(re.findall(r'^output "([a-z_]+)"', (REPO / "infra/outputs.tf").read_text(), re.M))
        deploy = (PIPELINES / "templates/deploy.yml").read_text()
        used = set(re.findall(r"jq -r? ?'\.([a-z_]+)\.value", deploy))
        self.assertTrue(used, "deploy.yml reads no outputs?")
        self.assertLessEqual(used, outputs)

    def test_deploy_never_prints_the_deployment_token(self) -> None:
        deploy = (PIPELINES / "templates/deploy.yml").read_text()
        self.assertIn('##vso[task.setsecret]$token', deploy)
        self.assertNotIn("--deployment-token", deploy)
        self.assertNotIn("--print-token", deploy)


class CiPipelineTest(unittest.TestCase):
    def test_ci_validates_and_builds_without_azure(self) -> None:
        document = expand("ci.yml", "refs/heads/feature/x")
        self.assertEqual(list(stages(document)), ["validate", "build"])
        for node in walk(document):
            self.assertNotIn("group", node)
            self.assertFalse(node.get("task", "").startswith("AzureCLI@"))
            self.assertNotIn("deployment", node)

    def test_validate_runs_every_check(self) -> None:
        steps = stages(expand("ci.yml", "refs/heads/develop"))["validate"]["jobs"][0]["steps"]
        scripts = "\n".join(step.get("bash", "") for step in steps)
        for check in ("terraform fmt", "terraform validate", "tflint", "terraform test", "checkov", "gitleaks", "ruff check", "pytest", "unittest", "npm run typecheck", "npm test"):
            self.assertIn(check, scripts)
        install = next(step for step in steps if "install-tools.sh" in step.get("bash", ""))
        self.assertIn("terraform tflint gitleaks checkov", install["bash"])
        self.assertEqual(install["env"]["TERRAFORM_VERSION_FILE"], "$(Pipeline.Workspace)/s/zava-agent-portal/.terraform-version")

    def test_build_publishes_both_artifacts(self) -> None:
        steps = stages(expand("ci.yml", "refs/heads/develop"))["build"]["jobs"][0]["steps"]
        self.assertEqual(sorted(step["artifact"] for step in steps if "publish" in step), ["backend-image", "spa"])
        self.assertTrue(any("trivy image" in step.get("bash", "") for step in steps))


if __name__ == "__main__":
    unittest.main()
