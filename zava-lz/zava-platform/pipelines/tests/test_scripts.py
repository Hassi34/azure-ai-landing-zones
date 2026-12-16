"""Unit tests for the pipeline helper scripts. Run: python3 -m unittest discover -s pipelines/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "scripts")


def change(address, rtype, actions, before=None):
    return {"address": address, "type": rtype, "change": {"actions": actions, "before": before}}


def run(script, *args, env=None):
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, script), *args],
        capture_output=True, text=True, env={**os.environ, **(env or {})},
    )


class PlanFile:
    def __init__(self, changes):
        self.changes = changes

    def __enter__(self):
        fd, self.path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as f:
            json.dump({"resource_changes": self.changes}, f)
        return self.path

    def __exit__(self, *exc):
        os.unlink(self.path)


class DeleteGuardTests(unittest.TestCase):
    def test_passes_without_protected_deletes(self):
        with PlanFile([change("azurerm_role_assignment.x", "azurerm_role_assignment", ["delete"]),
                       change("azuread_group.g", "azuread_group", ["update"])]) as p:
            self.assertEqual(run("delete_guard.py", p).returncode, 0)

    def test_fails_on_protected_delete(self):
        with PlanFile([change("azuread_group.g", "azuread_group", ["delete"])]) as p:
            result = run("delete_guard.py", p)
        self.assertEqual(result.returncode, 1)
        self.assertIn("delete: azuread_group.g", result.stdout)

    def test_fails_on_replace_of_azapi_storage_account(self):
        before = {"type": "Microsoft.Storage/storageAccounts@2023-05-01"}
        with PlanFile([change("module.s.azapi_resource.this", "azapi_resource", ["delete", "create"], before)]) as p:
            result = run("delete_guard.py", p)
        self.assertEqual(result.returncode, 1)
        self.assertIn("replace:", result.stdout)

    def test_override_allows(self):
        with PlanFile([change("azuread_group.g", "azuread_group", ["delete"])]) as p:
            self.assertEqual(run("delete_guard.py", p, env={"ALLOW_PROTECTED_DELETES": "true"}).returncode, 0)

    def test_fails_on_ai_services(self):
        foundry = {"type": "Microsoft.CognitiveServices/accounts@2025-06-01"}
        with PlanFile([change("module.apim.azurerm_api_management.this", "azurerm_api_management", ["delete"]),
                       change("module.foundry.azapi_resource.account", "azapi_resource", ["delete", "create"], foundry)]) as p:
            result = run("delete_guard.py", p)
        self.assertEqual(result.returncode, 1)
        self.assertIn("delete: module.apim.azurerm_api_management.this", result.stdout)
        self.assertIn("replace: module.foundry.azapi_resource.account", result.stdout)

    def test_child_resources_of_protected_services_pass(self):
        api = {"type": "Microsoft.ApiManagement/service/apis@2024-05-01"}
        with PlanFile([change("azapi_resource.api", "azapi_resource", ["delete"], api)]) as p:
            self.assertEqual(run("delete_guard.py", p).returncode, 0)


class PlanSummaryTests(unittest.TestCase):
    def test_counts_and_rows(self):
        with PlanFile([change("a.one", "a", ["create"]), change("a.two", "a", ["update"]),
                       change("a.three", "a", ["delete", "create"]), change("a.four", "a", ["no-op"])]) as p:
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "s.md")
                self.assertEqual(run("plan_summary.py", p, out, "identity (prod)").returncode, 0)
                with open(out, encoding="utf-8") as f:
                    text = f.read()
        self.assertIn("1 to add, 1 to change, 1 to replace, 0 to destroy", text)
        self.assertNotIn("a.four", text)

    def test_no_changes(self):
        with PlanFile([change("a.one", "a", ["no-op"])]) as p:
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "s.md")
                run("plan_summary.py", p, out, "t")
                with open(out, encoding="utf-8") as f:
                    self.assertIn("No changes.", f.read())


if __name__ == "__main__":
    unittest.main()
