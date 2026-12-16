output "id" {
  description = "Resource ID of the API Management service."
  value       = azurerm_api_management.this.id
}

output "name" {
  description = "Name of the API Management service."
  value       = azurerm_api_management.this.name
}

output "gateway_url" {
  description = "Gateway URL (https://<name>.azure-api.net); resolves to the private endpoint from linked VNets."
  value       = azurerm_api_management.this.gateway_url
}

output "principal_id" {
  description = "Object ID of the gateway's system-assigned identity."
  value       = local.apim_principal_id
}

output "private_endpoint_id" {
  description = "Resource ID of the gateway's private endpoint."
  value       = azurerm_private_endpoint.gateway.id
}

output "private_ip_address" {
  description = "Private IP of the gateway's private endpoint (changes at every lab-up)."
  value       = azurerm_private_endpoint.gateway.private_service_connection[0].private_ip_address
}

output "existed_before_apply" {
  description = "Whether the service existed when this plan was made (false = pass 1 of ADR-035)."
  value       = local.apim_exists
}

output "public_network_access_enabled" {
  description = "Public network access this apply sets (true after pass 1, the wanted value from pass 2 on)."
  value       = local.public_network_access_enabled
}

output "logger_id" {
  description = "Resource ID of the App Insights logger (appi-logger)."
  value       = azurerm_api_management_logger.app_insights.id
}

output "named_value_names" {
  description = "Names of the contract named values."
  value       = sort(keys(azurerm_api_management_named_value.contract))
}

output "deid_role_assignment_ids" {
  description = "The gateway identity's DeID Realtime Data User assignment on the de-identification service (empty when it is off)."
  value       = azurerm_role_assignment.deid[*].id
}

output "usage_logger_id" {
  description = "Resource ID of the usage pipeline's Event Hubs logger (null when the pipeline is off)."
  value       = one(azurerm_api_management_logger.usage[*].id)
}
