# Cross-layer lookups by deterministic name (platform ADR-0080; portal ADR-0111). No remote state. AzAPI
# reads by full resource ID, so resources in other subscriptions need no provider alias.

data "azurerm_client_config" "current" {}

# Created by vending for this environment.
data "azurerm_resource_group" "workload" {
  name = local.names.resource_group
}

data "azurerm_virtual_network" "spoke" {
  name                = local.names.virtual_network
  resource_group_name = local.names.network_resource_group

  lifecycle {
    postcondition {
      condition = endswith(self.address_space[0], "/22") || (
        var.subnet_address_prefixes.container_apps != null && var.subnet_address_prefixes.private_endpoints != null
      )
      error_message = "The spoke's first address prefix is not a /22: set both subnet_address_prefixes."
    }
  }
}

data "azurerm_route_table" "spoke" {
  name                = local.names.route_table
  resource_group_name = local.names.network_resource_group
}

# Subscriptions by display name (platform ADR-0058). Listing them needs some role in each, which vending's
# `access` grants (Reader / Log Analytics Reader on rg-aigw-<env>-eus2-001, Reader on the hub AMPLS).
locals {
  subscription_names_to_find = toset(compact([
    var.gateway.subscription_id == null ? local.gateway_subscription_name : "",
    var.monitoring.ampls_enabled && var.monitoring.platform_subscription_id == null ? local.ampls.subscription_name : "",
  ]))
}

data "azurerm_subscriptions" "by_name" {
  for_each = local.subscription_names_to_find

  display_name_prefix = each.key
}

locals {
  found_subscription_ids = {
    for name, result in data.azurerm_subscriptions.by_name : name => one([
      for s in result.subscriptions : s.subscription_id if s.display_name == name && s.tenant_id == data.azurerm_client_config.current.tenant_id
    ])
  }

  gateway_subscription_id  = coalesce(var.gateway.subscription_id, lookup(local.found_subscription_ids, local.gateway_subscription_name, null), "not-found")
  platform_subscription_id = coalesce(var.monitoring.platform_subscription_id, lookup(local.found_subscription_ids, local.ampls.subscription_name, null), "not-found")

  gateway_resource_group_id = "/subscriptions/${local.gateway_subscription_id}/resourceGroups/${local.gateway.resource_group}"
}

data "azapi_resource" "apim" {
  type                   = "Microsoft.ApiManagement/service@2024-05-01"
  name                   = local.gateway.apim
  parent_id              = local.gateway_resource_group_id
  response_export_values = ["properties.gatewayUrl"]

  lifecycle {
    precondition {
      condition     = local.gateway_subscription_id != "not-found"
      error_message = "No subscription named ${local.gateway_subscription_name} in this tenant is visible to the identity. Set gateway.subscription_id, or ask vending for access.trace_workspace = aigw."
    }
  }
}

data "azapi_resource" "api_center" {
  type      = "Microsoft.ApiCenter/services@2024-03-01"
  name      = local.gateway.api_center
  parent_id = local.gateway_resource_group_id
}

data "azapi_resource" "gateway_key_vault" {
  type                   = "Microsoft.KeyVault/vaults@2024-11-01"
  name                   = local.gateway.key_vault
  parent_id              = local.gateway_resource_group_id
  response_export_values = ["properties.vaultUri"]
}

# The environment's AI trace workspace (ai-platform ADR-0027): Application Insights is bound to it.
data "azapi_resource" "trace_workspace" {
  type      = "Microsoft.OperationalInsights/workspaces@2025-02-01"
  name      = local.gateway.trace_workspace
  parent_id = local.gateway_resource_group_id
}

data "azapi_resource" "ampls" {
  count = var.monitoring.ampls_enabled ? 1 : 0

  type      = "Microsoft.Insights/privateLinkScopes@2023-06-01-preview"
  name      = local.ampls.name
  parent_id = "/subscriptions/${local.platform_subscription_id}/resourceGroups/${local.ampls.resource_group}"

  lifecycle {
    precondition {
      condition     = local.platform_subscription_id != "not-found"
      error_message = "AMPLS lookup: no subscription named ${local.ampls.subscription_name} is visible to the identity. Set monitoring.platform_subscription_id, or ask vending for access.hub_ampls = true."
    }
  }
}

data "azuread_application" "portal" {
  count = var.entra.portal_client_id == null ? 1 : 0

  display_name = local.apps.portal
}

data "azuread_application" "gateway" {
  count = var.entra.gateway_client_id == null ? 1 : 0

  display_name = local.apps.gateway
}

locals {
  portal_client_id  = coalesce(var.entra.portal_client_id, try(data.azuread_application.portal[0].client_id, null))
  gateway_client_id = coalesce(var.entra.gateway_client_id, try(data.azuread_application.gateway[0].client_id, null))
  gateway_url       = trimsuffix(data.azapi_resource.apim.output.properties.gatewayUrl, "/")
  gateway_vault_url = data.azapi_resource.gateway_key_vault.output.properties.vaultUri
}
