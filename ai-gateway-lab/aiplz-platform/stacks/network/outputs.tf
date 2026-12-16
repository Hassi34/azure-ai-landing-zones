output "hub_vnet_id" {
  description = "Resource ID of the hub VNet (onboarding peers app VNets to it)."
  value       = module.network_hub.vnet_id
}

output "subnet_ids" {
  description = "Hub subnet IDs: apim_outbound, private_endpoints and, with usage_pipeline_enabled, functions."
  value       = module.network_hub.subnet_ids
}

output "gateway_subnet_cidr" {
  description = "snet-pe prefix: the agent template's gateway_subnet_cidr."
  value       = module.network_hub.subnet_address_prefixes.private_endpoints
}

output "private_dns_zone_ids" {
  description = "Zone key => private DNS zone ID."
  value       = module.private_dns.zone_ids
}

output "application_security_group_ids" {
  description = "ASG IDs: apim_private_endpoint, foundry_private_endpoint and, with deid_enabled, deid_private_endpoint; with usage_pipeline_enabled, eventhub_private_endpoint."
  value       = module.network_hub.application_security_group_ids
}
