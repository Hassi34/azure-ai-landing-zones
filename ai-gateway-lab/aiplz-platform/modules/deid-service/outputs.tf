output "id" {
  description = "Resource ID of the de-identification service (scope of the gateway identity's DeID Realtime Data User role)."
  value       = azapi_resource.this.id
}

output "name" {
  description = "Name of the de-identification service (gateway-config finds it by this name)."
  value       = azapi_resource.this.name
}

output "service_url" {
  description = "The service URL (https://<generated id>.api.<region>.deid.azure.com): the real-time endpoint is <url>/deid."
  value       = azapi_resource.this.output.properties.serviceUrl
}

output "private_dns_zone_name" {
  description = "The private DNS zone the service named in its privateLinkResources (requiredZoneNames)."
  value       = azurerm_private_dns_zone.this.name
}

output "private_endpoint_group_id" {
  description = "The private endpoint's subresource, from the service's privateLinkResources (groupId)."
  value       = local.private_link.groupId
}
