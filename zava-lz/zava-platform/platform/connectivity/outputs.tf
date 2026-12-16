output "hub_virtual_network_ids" {
  description = "Hub VNets by hub key."
  value       = local.hub_vnet_ids
}

output "hub_layout" {
  description = "Subnet prefixes per hub (platform ADR-0084)."
  value       = local.layout
}

output "firewall_private_ip" {
  description = "Next hop for spoke route tables: host .4 of AzureFirewallSubnet (stable while the firewall is toggled off)."
  value       = cidrhost(local.layout.primary.firewall, 4)
}

output "dns_resolver_inbound_ip" {
  description = "Spoke DNS server: static host .4 of the resolver inbound subnet."
  value       = cidrhost(local.layout.primary.dns_inbound, 4)
}

output "firewall_rule_collection_groups" {
  description = "Rule collection groups on the hub firewall policy (empty while the firewall is off)."
  value       = { for k, v in azurerm_firewall_policy_rule_collection_group.landing_zone : k => { name = v.name, priority = v.priority } }
}

output "ampls_id" {
  description = "Hub Azure Monitor Private Link Scope."
  value       = azurerm_monitor_private_link_scope.hub.id
}

output "network_manager_id" {
  description = "Azure Virtual Network Manager."
  value       = azurerm_network_manager.hub.id
}

output "ipam_pool_ids" {
  description = "IPAM pools (vending allocates /22 spokes from nonprod and prod)."
  value       = merge({ region = azurerm_network_manager_ipam_pool.region.id }, { for k, v in azurerm_network_manager_ipam_pool.child : k => v.id })
}
