"""Static checks of the Azure DevOps YAML (ska ADR-0111). No Azure DevOps access.

Parses every pipeline and template, resolves each `template:` reference (local, or `@zava-platform`
against the sibling checkout), and checks the parameters passed against those the target declares, the
repository aliases, checkout paths, Python modules and files the steps name.
Run: python -m unittest discover -s pipelines/tests
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
PIPELINES = REPO / "pipelines"
SIBLINGS = {"zava-platform": REPO.parent / "zava-platform"}
TOP_LEVEL = ("ci.yml", "infra.yml", "release.yml")
EXPRESSION = re.compile(r"^\$\{\{.*\}\}$")
CHECKOUT_PATH = "s/zava-staff-knowledge-assistant"


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def walk(node, visit):
    visit(node)
    if isinstance(node, dict):
        for value in node.values():
            walk(value, visit)
    elif isinstance(node, list):
        for value in node:
            walk(value, visit)


def keys_including_conditionals(params: dict) -> set[str]:
    """Parameter names passed, counting names inside `${{ if }}` / `${{ else }}` blocks."""
    names = set()
    for key, value in (params or {}).items():
        if EXPRESSION.match(str(key)) and isinstance(value, dict):
            names |= keys_including_conditionals(value)
        else:
            names.add(key)
    return names


def resolve(ref: str, from_file: Path) -> Path:
    if "@" in ref:
        path, alias = ref.rsplit("@", 1)
        base = REPO if alias == "self" else SIBLINGS[alias]
        return base / path
    return (from_file.parent / ref).resolve()


def template_refs(path: Path) -> list[tuple[str, dict, Path]]:
    refs = []

    def visit(node):
        if isinstance(node, dict) and isinstance(node.get("template"), str):
            refs.append((node["template"], node.get("parameters") or {}, path))

    walk(load(path), visit)
    return refs


def local_closure(path: Path) -> list[Path]:
    """The file and every local template it reaches (sibling-repository templates are not followed)."""
    seen, todo = [], [path]
    while todo:
        current = todo.pop()
        if current in seen:
            continue
        seen.append(current)
        for ref, _, src in template_refs(current):
            if "@" not in ref:
                todo.append(resolve(ref, src))
    return seen


class TemplateReferenceTests(unittest.TestCase):
    def test_sibling_repository_is_checked_out(self):
        self.assertTrue((SIBLINGS["zava-platform"] / "pipelines/templates/stages/terraform-layer.yml").exists(),
                        "zava-platform must sit next to this repository")

    def test_every_reference_resolves_and_parameters_match(self):
        for top in TOP_LEVEL:
            for path in local_closure(PIPELINES / top):
                for ref, params, src in template_refs(path):
                    target = resolve(ref, src)
                    with self.subTest(file=src.name, template=ref):
                        self.assertTrue(target.exists(), f"{ref} → {target}")
                        declared = load(target)
                        if not isinstance(declared, dict) or "parameters" not in declared:
                            continue  # variables templates
                        spec = {p["name"]: p for p in declared["parameters"]}
                        passed = keys_including_conditionals(params)
                        self.assertFalse(passed - set(spec), f"unknown parameters {passed - set(spec)}")
                        required = {n for n, p in spec.items() if "default" not in p}
                        self.assertFalse(required - passed, f"missing parameters {required - passed}")
                        for name, value in params.items():
                            allowed = spec.get(name, {}).get("values")
                            if allowed and isinstance(value, str) and not EXPRESSION.match(value) and "${{" not in value:
                                self.assertIn(value, allowed, f"{name}={value}")

    def test_repository_aliases_are_declared(self):
        for top in TOP_LEVEL:
            declared = {r["repository"] for r in load(PIPELINES / top).get("resources", {}).get("repositories", [])} | {"self"}
            used = set()
            for path in local_closure(PIPELINES / top):
                text = path.read_text(encoding="utf-8")
                used |= set(re.findall(r"checkout:\s*([\w-]+)", text))
                used |= set(re.findall(r"\.yml@([\w-]+)\s*$", text, re.MULTILINE))
            with self.subTest(pipeline=top):
                self.assertFalse(used - declared, f"undeclared repositories {used - declared}")


class ContentTests(unittest.TestCase):
    def all_text(self, top: str) -> str:
        return "\n".join(p.read_text(encoding="utf-8") for p in local_closure(PIPELINES / top))

    def test_this_repository_is_always_checked_out_at_the_same_path(self):
        for top in TOP_LEVEL:
            text = self.all_text(top)
            with self.subTest(pipeline=top):
                self.assertIn(f"checkout: self\n", text.replace("\r", ""))
                self.assertRegex(text, rf"checkout: self\s+path: {re.escape(CHECKOUT_PATH)}")

    def test_python_modules_and_files_named_by_steps_exist(self):
        text = "\n".join(self.all_text(t) for t in TOP_LEVEL)
        modules = set(re.findall(r"-m (ska_\w+)\.(\w+)", text))
        self.assertEqual({m for m, _ in modules}, {"ska_knowledge", "ska_agent", "ska_eval"})
        folders = {"ska_knowledge": "knowledge", "ska_agent": "agent", "ska_eval": "evaluation"}
        for package, module in modules:
            self.assertTrue((REPO / folders[package] / package / f"{module}.py").exists(), f"{package}.{module}")
        for rel in set(re.findall(r"(pipelines/tests/fixtures/infra-outputs-)\$env(\.json)", text)):
            for env in ("dev", "prod"):
                self.assertTrue((REPO / f"{rel[0]}{env}{rel[1]}").exists())
        self.assertTrue((REPO / "requirements.txt").exists())

    def test_trigger_paths_exist(self):
        for top in ("infra.yml", "release.yml"):
            for p in load(PIPELINES / top)["trigger"]["paths"]["include"]:
                with self.subTest(pipeline=top, path=p):
                    self.assertTrue((REPO / p).exists(), p)

    def test_branch_mapping(self):
        for top in ("infra.yml", "release.yml"):
            doc = load(PIPELINES / top)
            stages = doc["stages"]
            prod = next(v for s in stages for k, v in s.items() if "refs/heads/main" in k)[0]["parameters"]
            dev = next(v for s in stages for k, v in s.items() if "else" in k)[0]["parameters"]
            with self.subTest(pipeline=top):
                self.assertEqual((prod["environment"], dev["environment"]), ("prod", "dev"))
                branch_key = "applyBranch" if top == "infra.yml" else "releaseBranch"
                self.assertEqual((prod[branch_key], dev[branch_key]), ("refs/heads/main", "refs/heads/develop"))

    def test_infra_plan_never_applies_and_destroy_needs_no_gateway(self):
        text = (PIPELINES / "templates/infra-stages.yml").read_text(encoding="utf-8")
        self.assertIn("applyBranch: refs/heads/plan-only-never-applies", text)
        self.assertRegex(text, r"if ne\(parameters\.action, 'destroy'\) \}\}:\s+- task: AzureKeyVault@2")
        self.assertIn("TF_VAR_ai_gateway_subscription_key: $(SKA-ASSISTANT-LLM-KEY)", text)

    def test_secrets_are_mapped_explicitly_and_never_echoed(self):
        for top in TOP_LEVEL:
            text = self.all_text(top)
            with self.subTest(pipeline=top):
                self.assertNotRegex(text, r"echo .*\$\((SKA-|SYSTEM_ACCESSTOKEN|System\.AccessToken)")
                self.assertNotRegex(text, r"--[\w-]*key[\w-]* \$\(", "keys travel in env, not on the command line")

    def test_variables_files_have_placeholders_until_the_gateway_exists(self):
        for env in ("dev", "prod"):
            doc = load(PIPELINES / "variables" / f"{env}.yml")
            value = {v["name"]: v["value"] for v in doc["variables"]}["AIGW_KEY_VAULT_NAME"]
            self.assertRegex(value, rf"^kv-aigw-{env}-eus2-[0-9a-fx]{{4}}$")


if __name__ == "__main__":
    unittest.main()
