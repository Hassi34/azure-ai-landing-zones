output "zone_ids" {
  description = "Zone key => resource ID of the private DNS zone."
  value       = { for k, z in azurerm_private_dns_zone.this : k => z.id }
}

output "zone_names" {
  description = "Zone key => zone name."
  value       = { for k, z in azurerm_private_dns_zone.this : k => z.name }
}

output "virtual_network_link_ids" {
  description = "<zone key>/<link key> => resource ID of the VNet link."
  value       = { for k, l in azurerm_private_dns_zone_virtual_network_link.this : k => l.id }
}
