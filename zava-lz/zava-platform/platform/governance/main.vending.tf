# Vending's scoped rights on the landing-zone management groups (platform ADR-0103, ADR-0206).
# Prod: zava-landingzones and zava-ai-platform; canary: the same groups of the canary tree.
# Hub peering and IP pool rights are granted by ../connectivity, next to those resources.

module "naming_vending_apply" {
  source = "../../modules/naming"

  workload    = "vending-apply"
  environment = var.environment
  location    = var.location
}

module "naming_vending_state" {
  source = "../../modules/naming"

  workload = "tfstate-vending"
  location = var.location
}

# Created by bootstrap in sub-platform (platform ADR-0092, ADR-0120): id-vending-apply-<env>-eus2-001.
data "azurerm_user_assigned_identity" "vending_apply" {
  count = var.vending_rights_enabled ? 1 : 0

  name                = module.naming_vending_apply.names.user_assigned_identity
  resource_group_name = module.naming_vending_state.names.resource_group
}

resource "azurerm_role_definition" "landing_zone_owner" {
  name        = "Zava Landing Zone Owner${local.is_canary ? " (canary)" : ""}"
  scope       = local.management_group_resource_ids.root
  description = "Subscription vending: adopt subscriptions into landing-zone management groups and build everything inside them, without changing policy, management groups, custom roles or hybrid connectivity (platform ADR-0103)."

  permissions {
    actions = ["*"]
    not_actions = [
      "Microsoft.Authorization/policyAssignments/write",
      "Microsoft.Authorization/policyAssignments/delete",
      "Microsoft.Authorization/policyDefinitions/write",
      "Microsoft.Authorization/policyDefinitions/delete",
      "Microsoft.Authorization/policySetDefinitions/write",
      "Microsoft.Authorization/policySetDefinitions/delete",
      "Microsoft.Authorization/policyExemptions/write",
      "Microsoft.Authorization/policyExemptions/delete",
      "Microsoft.Authorization/roleDefinitions/write",
      "Microsoft.Authorization/roleDefinitions/delete",
      "Microsoft.Management/managementGroups/write",
      "Microsoft.Management/managementGroups/delete",
      "Microsoft.Management/managementGroups/settings/write",
      "Microsoft.Management/managementGroups/settings/delete",
      "Microsoft.Network/expressRouteCircuits/*",
      "Microsoft.Network/vpnGateways/*",
      "Microsoft.Network/vpnSites/*",
      "Microsoft.Network/virtualWans/*",
      "Microsoft.Network/virtualHubs/*",
    ]
  }

  assignable_scopes = [local.management_group_resource_ids.root]

  depends_on = [module.alz]
}

resource "azurerm_role_assignment" "vending_landing_zone_owner" {
  for_each = var.vending_rights_enabled ? toset(["landingzones", "ai_platform"]) : toset([])

  scope              = local.management_group_resource_ids[each.key]
  role_definition_id = azurerm_role_definition.landing_zone_owner.role_definition_resource_id
  principal_id       = data.azurerm_user_assigned_identity.vending_apply[0].principal_id
  principal_type     = "ServicePrincipal"
  description        = "Vending ${var.environment} apply identity (platform ADR-0103)."
}

# Plan identities of landing zones (assigned by vending, platform ADR-0123): Reader plus the list actions
# Terraform calls when it refreshes existing resources, which plain Reader lacks. From the forked gateway's
# upstream plan role, extended for the agent landing zone's services.
resource "azurerm_role_definition" "landing_zone_plan_reader" {
  role_definition_id = module.names.custom_roles.landing_zone_plan_reader[local.is_canary ? "canary" : "prod"].guid
  name               = module.names.custom_roles.landing_zone_plan_reader[local.is_canary ? "canary" : "prod"].name
  scope              = local.management_group_resource_ids.root
  description        = "Landing-zone plan identities: read everything and call the list actions Terraform needs to refresh state (platform ADR-0123)."

  permissions {
    actions = [
      "*/read",
      "Microsoft.ApiManagement/service/*/listSecrets/action",
      "Microsoft.ApiManagement/service/*/listValue/action",
      "Microsoft.AppConfiguration/configurationStores/ListKeys/action",
      "Microsoft.CognitiveServices/accounts/listKeys/action",
      "Microsoft.ContainerRegistry/registries/listCredentials/action",
      "Microsoft.DocumentDB/databaseAccounts/listConnectionStrings/action",
      "Microsoft.DocumentDB/databaseAccounts/listKeys/action",
      "Microsoft.DocumentDB/databaseAccounts/readonlykeys/action",
      "Microsoft.EventHub/namespaces/authorizationRules/listKeys/action",
      "Microsoft.OperationalInsights/workspaces/sharedKeys/action",
      "Microsoft.Search/searchServices/listAdminKeys/action",
      "Microsoft.Search/searchServices/listQueryKeys/action",
      "Microsoft.Storage/storageAccounts/listKeys/action",
      "Microsoft.Web/sites/config/list/action",
      "Microsoft.Web/sites/host/listkeys/action",
    ]
    not_actions = []
    data_actions = [
      "Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read",
    ]
    not_data_actions = []
  }

  assignable_scopes = [local.management_group_resource_ids.root]

  depends_on = [module.alz]
}
