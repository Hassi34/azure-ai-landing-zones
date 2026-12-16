# Cross-layer lookups by deterministic name (platform ADR-0080; ai-platform ADR-0151). No remote state.
# AzAPI reads by full resource ID, so resources in other subscriptions (gateway, hub) need no provider alias.

locals {
  trace = {
    resource_id         = var.ai_trace_workspace.resource_id
    subscription_name   = coalesce(var.ai_trace_workspace.subscription_name, "sub-aigw-${var.environment}")
    resource_group_name = coalesce(var.ai_trace_workspace.resource_group_name, "rg-aigw-${var.environment}-${local.region}-001")
    name                = coalesce(var.ai_trace_workspace.name, "log-aigw-trace-${var.environment}-${local.region}-001")
  }

  ampls_enabled = var.azure_monitor_private_link_scope.enabled
  ampls = {
    resource_id         = var.azure_monitor_private_link_scope.resource_id
    subscription_name   = var.azure_monitor_private_link_scope.subscription_name
    resource_group_name = coalesce(var.azure_monitor_private_link_scope.resource_group_name, "rg-hub-${local.region}-001")
    name                = coalesce(var.azure_monitor_private_link_scope.name, "ampls-hub-${local.region}-001")
  }

  lookup_trace = local.trace.resource_id == null
  lookup_ampls = local.ampls_enabled && local.ampls.resource_id == null

  # Subscriptions are found by display name (sub-<workload>-<env>, platform ADR-0058) unless an ID is given.
  subscription_names_to_find = toset(compact([
    local.lookup_trace && var.ai_trace_workspace.subscription_id == null ? local.trace.subscription_name : "",
    local.lookup_ampls && var.azure_monitor_private_link_scope.subscription_id == null ? local.ampls.subscription_name : "",
  ]))
}

data "azurerm_subscriptions" "by_name" {
  for_each = local.subscription_names_to_find

  display_name_prefix = each.key
}

locals {
  found_subscription_ids = {
    for name, result in data.azurerm_subscriptions.by_name : name => one([
      for s in result.subscriptions : s.subscription_id if s.display_name == name && s.tenant_id == local.tenant_id
    ])
  }

  trace_subscription_id = coalesce(var.ai_trace_workspace.subscription_id, lookup(local.found_subscription_ids, local.trace.subscription_name, null), "not-found")
  ampls_subscription_id = coalesce(var.azure_monitor_private_link_scope.subscription_id, lookup(local.found_subscription_ids, local.ampls.subscription_name, null), "not-found")
}

data "azapi_resource" "ai_trace_workspace" {
  count = local.lookup_trace ? 1 : 0

  type      = "Microsoft.OperationalInsights/workspaces@2025-02-01"
  name      = local.trace.name
  parent_id = "/subscriptions/${local.trace_subscription_id}/resourceGroups/${local.trace.resource_group_name}"

  lifecycle {
    precondition {
      condition     = local.trace_subscription_id != "not-found"
      error_message = "AI trace workspace lookup: no subscription named ${local.trace.subscription_name} in this tenant is visible to the identity. Set ai_trace_workspace.subscription_id or .resource_id."
    }
  }
}

data "azapi_resource" "ampls" {
  count = local.lookup_ampls ? 1 : 0

  type      = "Microsoft.Insights/privateLinkScopes@2023-06-01-preview"
  name      = local.ampls.name
  parent_id = "/subscriptions/${local.ampls_subscription_id}/resourceGroups/${local.ampls.resource_group_name}"

  lifecycle {
    precondition {
      condition     = local.ampls_subscription_id != "not-found"
      error_message = "AMPLS lookup: no subscription named ${local.ampls.subscription_name} in this tenant is visible to the identity. Set azure_monitor_private_link_scope.subscription_id or .resource_id."
    }
  }
}

locals {
  ai_trace_workspace_id = local.lookup_trace ? data.azapi_resource.ai_trace_workspace[0].id : local.trace.resource_id
  ampls_id              = !local.ampls_enabled ? null : (local.lookup_ampls ? data.azapi_resource.ampls[0].id : local.ampls.resource_id)
}

# The vended spoke: its address space drives the default subnet layout.
data "azapi_resource" "virtual_network" {
  type                   = "Microsoft.Network/virtualNetworks@2024-07-01"
  resource_id            = var.virtual_network_id
  response_export_values = ["properties.addressSpace.addressPrefixes"]

  lifecycle {
    postcondition {
      condition     = lower(replace(self.location, " ", "")) == var.location
      error_message = "The spoke VNet is in ${self.location}; var.location is ${var.location}."
    }

    postcondition {
      condition = endswith(self.output.properties.addressSpace.addressPrefixes[0], "/22") || alltrue([
        for k in ["agent", "private_endpoints", "container_apps", "acr_tasks"] : var.subnet_address_prefixes[k] != null
      ])
      error_message = "The spoke's first address prefix is not a /22: set all four subnet_address_prefixes."
    }
  }
}
