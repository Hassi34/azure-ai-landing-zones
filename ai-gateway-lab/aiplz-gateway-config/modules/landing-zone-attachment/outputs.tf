output "peering_ids" {
  description = "Peering resource IDs: hub_to_landing_zone (on the hub VNet) and landing_zone_to_hub (on the landing zone VNet)."
  value = {
    hub_to_landing_zone = azurerm_virtual_network_peering.hub_to_landing_zone.id
    landing_zone_to_hub = azurerm_virtual_network_peering.landing_zone_to_hub.id
  }
}

output "dns_zone_link_id" {
  description = "Resource ID of the landing zone VNet's link to privatelink.azure-api.net."
  value       = azurerm_private_dns_zone_virtual_network_link.landing_zone.id
}

output "key_vault_dns" {
  description = "The landing zone VNet's link to privatelink.vaultcore.azure.net and the Key Vault's record in it (ADR-053)."
  value = {
    zone_link_id = azurerm_private_dns_zone_virtual_network_link.key_vault.id
    record_fqdn  = azurerm_private_dns_a_record.key_vault.fqdn
  }
}

output "names" {
  description = "Names of the objects this module creates: the two peerings and the DNS link (the same name on both zones)."
  value       = local.names
}
