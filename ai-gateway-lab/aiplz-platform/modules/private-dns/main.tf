# =============================================================================
# private-dns: the environment's privatelink.* zones and their VNet links (azurerm v5: links take
# private_dns_zone_id). Records are written by the private endpoints' zone groups, not here. The gateway zone is also
# linked to every app VNet by onboarding (aiplz-gateway-config); the Foundry zones stay linked to the hub only (T8).
# =============================================================================

resource "azurerm_private_dns_zone" "this" {
  for_each = var.zones

  name                = each.value
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

locals {
  links = merge([
    for link_key, link in var.virtual_network_links : {
      for zone_key in(link.zone_keys == null ? keys(var.zones) : link.zone_keys) :
      "${zone_key}/${link_key}" => { zone_key = zone_key, name = link.name, virtual_network_id = link.virtual_network_id }
    }
  ]...)
}

resource "azurerm_private_dns_zone_virtual_network_link" "this" {
  for_each = local.links

  name                 = each.value.name
  private_dns_zone_id  = azurerm_private_dns_zone.this[each.value.zone_key].id
  virtual_network_id   = each.value.virtual_network_id
  registration_enabled = false
  resolution_policy    = "Default"
  tags                 = var.tags
}
