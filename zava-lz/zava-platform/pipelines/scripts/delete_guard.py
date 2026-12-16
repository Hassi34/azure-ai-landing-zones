#!/usr/bin/env python3
"""Fail when a Terraform plan deletes or replaces a protected resource type (platform ADR-0018, ADR-0131).

Usage: delete_guard.py <plan.json>
Set ALLOW_PROTECTED_DELETES=true to report but not fail (manual pipeline parameter only).
"""
import json
import os
import sys

PROTECTED_TYPES = {
    "azurerm_resource_group",
    "azurerm_storage_account",
    "azurerm_key_vault",
    "azurerm_management_group",
    "azurerm_log_analytics_workspace",
    "azurerm_virtual_network",
    "azurerm_user_assigned_identity",
    "azurerm_role_definition",
    "azuread_group",
    "azuread_application",
    "azuread_service_principal",
    "azuredevops_project",
    "azuredevops_git_repository",
    # State-bearing or slow-to-rebuild AI services (gateway, agent landing zones).
    "azurerm_api_management",
    "azurerm_cognitive_account",
    "azurerm_cosmosdb_account",
    "azurerm_eventhub_namespace",
    "azurerm_app_service_environment_v3",
}

# azapi resources (used inside Azure Verified Modules) are matched on their ARM type.
PROTECTED_ARM_TYPES = (
    "Microsoft.Resources/resourceGroups",
    "Microsoft.Storage/storageAccounts",
    "Microsoft.KeyVault/vaults",
    "Microsoft.Management/managementGroups",
    "Microsoft.OperationalInsights/workspaces",
    "Microsoft.Network/virtualNetworks",
    "Microsoft.ManagedIdentity/userAssignedIdentities",
    "Microsoft.ApiManagement/service",
    "Microsoft.CognitiveServices/accounts",
    "Microsoft.DocumentDB/databaseAccounts",
    "Microsoft.EventHub/namespaces",
    "Microsoft.Web/hostingEnvironments",
)


def arm_type(change):
    before = change.get("change", {}).get("before") or {}
    return (before.get("type") or "").split("@")[0]


def is_protected(change):
    if change.get("type") in PROTECTED_TYPES:
        return True
    if change.get("type") == "azapi_resource":
        t = arm_type(change)
        return any(t.lower() == p.lower() for p in PROTECTED_ARM_TYPES)
    return False


def main(path):
    with open(path, encoding="utf-8") as f:
        plan = json.load(f)

    hits = []
    for change in plan.get("resource_changes", []):
        actions = change.get("change", {}).get("actions", [])
        if "delete" in actions and is_protected(change):
            verb = "replace" if "create" in actions else "delete"
            hits.append(f"{verb}: {change['address']}")

    if not hits:
        print("delete guard: no protected resources are deleted or replaced")
        return 0

    print("delete guard: the plan deletes or replaces protected resources:")
    for h in hits:
        print(f"  - {h}")

    if os.environ.get("ALLOW_PROTECTED_DELETES", "").lower() == "true":
        print("##vso[task.logissue type=warning]Protected deletes allowed by pipeline parameter.")
        return 0

    print("##vso[task.logissue type=error]Protected resources would be deleted; re-run manually with allowProtectedDeletes=true if intended.")
    return 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
