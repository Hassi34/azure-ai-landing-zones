# Custom roles at the Tenant Root Group, following the ALZ accelerator pattern (platform ADR-0097).

resource "azurerm_role_definition" "mg_contributor" {
  name        = "Zava Platform Management Group Contributor"
  scope       = local.tenant_root_scope
  description = "Manage the management group tree, subscription placement, policy, role definitions and assignments, management group diagnostics, and Microsoft.Network registration for AVNM."

  permissions {
    actions = [
      "*/read",
      "Microsoft.Management/managementGroups/write",
      "Microsoft.Management/managementGroups/delete",
      "Microsoft.Management/managementGroups/subscriptions/write",
      "Microsoft.Management/managementGroups/subscriptions/delete",
      "Microsoft.Management/managementGroups/settings/write",
      "Microsoft.Management/managementGroups/settings/delete",
      "Microsoft.Authorization/policyDefinitions/*",
      "Microsoft.Authorization/policySetDefinitions/*",
      "Microsoft.Authorization/policyAssignments/*",
      "Microsoft.Authorization/policyExemptions/*",
      "Microsoft.Authorization/roleDefinitions/*",
      "Microsoft.Authorization/roleAssignments/*",
      "Microsoft.Insights/diagnosticSettings/*",
      "Microsoft.PolicyInsights/*",
      "Microsoft.Resources/deployments/*",
      "Microsoft.Network/register/action", # AVNM needs Microsoft.Network registered at its management group scope (platform ADR-0214)
    ]
    not_actions = []
  }

  assignable_scopes = [local.tenant_root_scope]
}

resource "azurerm_role_definition" "subscription_owner" {
  name        = "Zava Platform Subscription Owner"
  scope       = local.tenant_root_scope
  description = "Full control of a platform subscription; assigned per subscription only."

  permissions {
    actions     = ["*"]
    not_actions = []
  }

  assignable_scopes = [local.tenant_root_scope]
}

resource "azurerm_role_definition" "reader" {
  name        = "Zava Platform Reader"
  scope       = local.tenant_root_scope
  description = "Read-only access for plan identities."

  permissions {
    actions     = ["*/read"]
    not_actions = []
  }

  assignable_scopes = [local.tenant_root_scope]
}

resource "azurerm_role_assignment" "mg_contributor" {
  for_each = local.mg_contributor_identities

  scope              = local.tenant_root_scope
  role_definition_id = azurerm_role_definition.mg_contributor.role_definition_resource_id
  principal_id       = module.identity[each.key].principal_id
  principal_type     = "ServicePrincipal"
}

resource "azurerm_role_assignment" "subscription_owner" {
  for_each = local.platform_subscription_owner_assignments

  scope              = "/subscriptions/${each.value.subscription_id}"
  role_definition_id = azurerm_role_definition.subscription_owner.role_definition_resource_id
  principal_id       = module.identity[each.value.identity].principal_id
  principal_type     = "ServicePrincipal"
}

resource "azurerm_role_assignment" "reader" {
  for_each = local.reader_identities

  scope              = local.tenant_root_scope
  role_definition_id = azurerm_role_definition.reader.role_definition_resource_id
  principal_id       = module.identity[each.key].principal_id
  principal_type     = "ServicePrincipal"
}

# Vending's Azure rights on landing-zone management groups are granted by the platform layer once those
# groups exist (platform ADR-0103), not here.
