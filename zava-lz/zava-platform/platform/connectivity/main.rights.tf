# Rights other layers need on connectivity resources.

# --- Vending (platform ADR-0103, ADR-0206): hub peering, IP pools, AVNM read -------------------------

module "naming_vending_apply" {
  source   = "../../modules/naming"
  for_each = var.vending_environments

  workload    = "vending-apply"
  environment = each.key
  location    = var.location
}

module "naming_vending_state" {
  source = "../../modules/naming"

  workload = "tfstate-vending"
  location = var.location
}

# Created by bootstrap in sub-platform (platform ADR-0092, ADR-0120): id-vending-apply-<env>-eus2-001.
data "azurerm_user_assigned_identity" "vending_apply" {
  for_each = var.vending_environments

  name                = module.naming_vending_apply[each.key].names.user_assigned_identity
  resource_group_name = module.naming_vending_state.names.resource_group
}

resource "azurerm_role_definition" "hub_peering" {
  name        = "Zava Hub Peering"
  scope       = "/subscriptions/${var.subscription_ids.platform}"
  description = "Create and remove peerings between the hub and vended spokes, both directions (platform ADR-0103)."

  permissions {
    actions = [
      "Microsoft.Network/virtualNetworks/read",
      "Microsoft.Network/virtualNetworks/peer/action",
      "Microsoft.Network/virtualNetworks/virtualNetworkPeerings/read",
      "Microsoft.Network/virtualNetworks/virtualNetworkPeerings/write",
      "Microsoft.Network/virtualNetworks/virtualNetworkPeerings/delete",
    ]
    not_actions = []
  }

  assignable_scopes = ["/subscriptions/${var.subscription_ids.platform}"]
}

resource "azurerm_role_assignment" "vending_hub_peering" {
  for_each = var.vending_environments

  scope              = local.hub_vnet_ids.primary
  role_definition_id = azurerm_role_definition.hub_peering.role_definition_resource_id
  principal_id       = data.azurerm_user_assigned_identity.vending_apply[each.key].principal_id
  principal_type     = "ServicePrincipal"
  description        = "Vending ${each.key}: hub peering (platform ADR-0103)."
}

locals {
  vending_pool_grants = merge([
    for env, v in var.vending_environments : {
      for pool in v.pools : "${env}/${pool}" => { environment = env, pool = pool }
    }
  ]...)
}

resource "azurerm_role_assignment" "vending_ipam_pool_user" {
  for_each = local.vending_pool_grants

  scope                = azurerm_network_manager_ipam_pool.child[each.value.pool].id
  role_definition_name = "IPAM Pool User"
  principal_id         = data.azurerm_user_assigned_identity.vending_apply[each.value.environment].principal_id
  principal_type       = "ServicePrincipal"
  description          = "Vending ${each.value.environment}: /22 spokes from the ${each.value.pool} pool (platform ADR-0067)."
}

resource "azurerm_role_assignment" "vending_network_manager_read" {
  for_each = var.vending_environments

  scope                = azurerm_network_manager.hub.id
  role_definition_name = "Network Manager Read"
  principal_id         = data.azurerm_user_assigned_identity.vending_apply[each.key].principal_id
  principal_type       = "ServicePrincipal"
  description          = "Vending ${each.key}: discover the IP pools."
}

# --- Landing zones joining the hub AMPLS (platform ADR-0123) ---------------------------------------------
# A narrow role for scoped resources only (Monitoring Contributor could delete the scope itself), and a
# delegation: vending's apply identities may assign exactly this role and Reader on the AMPLS to the
# landing-zone identities they create.

resource "azurerm_role_definition" "ampls_scoped_resource_contributor" {
  role_definition_id = module.names["primary"].custom_roles.ampls_scoped_resource_contributor.guid
  name               = module.names["primary"].custom_roles.ampls_scoped_resource_contributor.name
  scope              = "/subscriptions/${var.subscription_ids.platform}"
  description        = "Add and remove resources in the hub Azure Monitor Private Link Scope (platform ADR-0123)."

  permissions {
    actions = [
      "Microsoft.Insights/privateLinkScopes/read",
      "Microsoft.Insights/privateLinkScopes/scopedResources/read",
      "Microsoft.Insights/privateLinkScopes/scopedResources/write",
      "Microsoft.Insights/privateLinkScopes/scopedResources/delete",
      "Microsoft.Insights/privateLinkScopeOperationStatuses/read",
    ]
    not_actions = []
  }

  assignable_scopes = ["/subscriptions/${var.subscription_ids.platform}"]
}

locals {
  reader_role_guid = "acdd72a7-3385-48ef-bd42-f606fba81ae7"

  # Role Based Access Control Administrator, limited to assigning or removing the AMPLS role and Reader.
  ampls_delegable_roles = "${azurerm_role_definition.ampls_scoped_resource_contributor.role_definition_id}, ${local.reader_role_guid}"
  ampls_delegation_condition = join("\n", [
    "(",
    " (",
    "  !(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})",
    " )",
    " OR",
    " (",
    "  @Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${local.ampls_delegable_roles}}",
    " )",
    ")",
    "AND",
    "(",
    " (",
    "  !(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})",
    " )",
    " OR",
    " (",
    "  @Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${local.ampls_delegable_roles}}",
    " )",
    ")",
  ])
}

resource "azurerm_role_assignment" "vending_ampls_delegation" {
  for_each = var.vending_environments

  scope                = azurerm_monitor_private_link_scope.hub.id
  role_definition_name = "Role Based Access Control Administrator"
  principal_id         = data.azurerm_user_assigned_identity.vending_apply[each.key].principal_id
  principal_type       = "ServicePrincipal"
  condition            = local.ampls_delegation_condition
  condition_version    = "2.0"
  description          = "Vending ${each.key}: let landing-zone identities join the hub AMPLS (platform ADR-0123)."
}

# --- DNS policies (platform ADR-0039, ADR-0205): write zone groups into the central zones -------------

data "azurerm_policy_assignment" "dns" {
  for_each = var.dns_policy_assignments

  name     = each.value.assignment_name
  scope_id = "/providers/Microsoft.Management/managementGroups/${each.value.management_group}"
}

resource "azurerm_role_assignment" "dns_policy_zone_contributor" {
  for_each = var.dns_policy_assignments

  scope                = azurerm_resource_group.dns.id
  role_definition_name = "Private DNS Zone Contributor"
  principal_id         = data.azurerm_policy_assignment.dns[each.key].identity[0].principal_id
  principal_type       = "ServicePrincipal"
  description          = "Policy ${each.value.assignment_name} at ${each.value.management_group} writes private endpoint DNS records."
}
