output "vnet_id" {
  description = "Resource ID of the hub VNet."
  value       = azurerm_virtual_network.this.id
}

output "vnet_name" {
  description = "Name of the hub VNet."
  value       = azurerm_virtual_network.this.name
}

output "subnet_ids" {
  description = "Subnet IDs: apim_outbound, private_endpoints and, with the usage pipeline, functions."
  value = merge({
    apim_outbound     = azurerm_subnet.apim_outbound.id
    private_endpoints = azurerm_subnet.private_endpoints.id
  }, { for s in azurerm_subnet.functions : "functions" => s.id })
}

output "subnet_address_prefixes" {
  description = "Subnet prefixes: apim_outbound, private_endpoints (the agent template's gateway_subnet_cidr) and, with the usage pipeline, functions."
  value       = { for k, s in var.subnets : k => s.address_prefix if s != null }
}

output "network_security_group_ids" {
  description = "NSG IDs: apim_outbound, private_endpoints and, with the usage pipeline, functions."
  value       = { for k, n in azurerm_network_security_group.this : k => n.id }
}

output "application_security_group_ids" {
  description = "ASG IDs: apim_private_endpoint, foundry_private_endpoint and the optional deid_private_endpoint and eventhub_private_endpoint."
  value       = { for k, a in azurerm_application_security_group.this : k => a.id }
}

output "nsg_rule_names" {
  description = "Names of the NSG rules of every NSG (the de-identification and usage pipeline rules exist only with their ASGs)."
  value       = sort(keys(azurerm_network_security_rule.this))
}
