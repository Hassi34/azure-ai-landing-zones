# Azure Virtual Network Manager with IPAM pools only — no connectivity, security admin or routing
# configurations (platform ADR-0035, ADR-0067, ADR-0214). Scope: the production and canary trees, so
# canary spokes can take addresses from the non-prod pool (platform ADR-0202).

# AVNM needs Microsoft.Network registered at each management group in its scope.
resource "azapi_resource_action" "register_network_provider" {
  for_each = var.register_network_provider_on_management_groups ? toset(var.avnm_scope_management_groups) : toset([])

  type        = "Microsoft.Management/managementGroups@2021-04-01"
  resource_id = "/providers/Microsoft.Management/managementGroups/${each.key}"
  action      = "providers/Microsoft.Network/register"
  method      = "POST"
}

resource "azurerm_network_manager" "hub" {
  name                = local.primary.network_manager_name
  location            = local.hubs.primary.location
  resource_group_name = azurerm_resource_group.hub["primary"].name
  description         = "Zava IP address management (platform ADR-0067)."
  tags                = module.tags.tags

  scope {
    management_group_ids = [for mg in var.avnm_scope_management_groups : "/providers/Microsoft.Management/managementGroups/${mg}"]
  }

  depends_on = [azapi_resource_action.register_network_provider]
}

resource "azurerm_network_manager_ipam_pool" "region" {
  name               = local.primary.ipam_pool_names.root
  location           = local.hubs.primary.location
  network_manager_id = azurerm_network_manager.hub.id
  display_name       = "eastus2"
  address_prefixes   = [var.ip_pools.region]
  tags               = module.tags.tags
}

resource "azurerm_network_manager_ipam_pool" "child" {
  for_each = {
    platform = { prefix = var.ip_pools.platform, display = "platform-hub-devops" }
    nonprod  = { prefix = var.ip_pools.nonprod, display = "nonprod-spokes" }
    prod     = { prefix = var.ip_pools.prod, display = "prod-spokes" }
  }

  name               = local.primary.ipam_pool_names[each.key]
  location           = local.hubs.primary.location
  network_manager_id = azurerm_network_manager.hub.id
  parent_pool_name   = azurerm_network_manager_ipam_pool.region.name
  display_name       = each.value.display
  address_prefixes   = [each.value.prefix]
  tags               = module.tags.tags
}

# Ranges that exist outside the pools: the hub and the DevOps spoke (platform ADR-0096).
resource "azurerm_network_manager_ipam_pool_static_cidr" "platform" {
  for_each = var.ip_pools.static_reservations

  name             = each.key
  ipam_pool_id     = azurerm_network_manager_ipam_pool.child["platform"].id
  address_prefixes = [each.value]
}
