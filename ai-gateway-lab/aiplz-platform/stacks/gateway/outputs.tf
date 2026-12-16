output "apim_name" {
  description = "Name of the gateway (gateway-config looks it up by this name)."
  value       = module.apim_gateway.name
}

output "apim_id" {
  description = "Resource ID of the gateway."
  value       = module.apim_gateway.id
}

output "gateway_url" {
  description = "https://<apim>.azure-api.net: resolves to the private endpoint from the hub and onboarded app VNets."
  value       = module.apim_gateway.gateway_url
}

output "gateway_private_ip" {
  description = "Private IP of the gateway's private endpoint (new at every lab-up)."
  value       = module.apim_gateway.private_ip_address
}

output "public_network_access_enabled" {
  description = "Public access this apply set: true after pass 1; from pass 2 on false, or true with foundry_agents_enabled (test T9 checks that Azure's value matches the switch)."
  value       = module.apim_gateway.public_network_access_enabled
}

output "foundry_agents_enabled" {
  description = "Whether the gateway keeps public access for the Foundry entrance (ADR-050)."
  value       = var.foundry_agents_enabled
}

output "apim_existed_before_apply" {
  description = "false = this was pass 1 (ADR-035); the apply job's re-plan then closes the gateway."
  value       = module.apim_gateway.existed_before_apply
}

output "usage_logger_id" {
  description = "Resource ID of the usage pipeline's Event Hubs logger (null when usage_pipeline_enabled is false); aiplz-gateway-config's usage event fragment names it."
  value       = module.apim_gateway.usage_logger_id
}
