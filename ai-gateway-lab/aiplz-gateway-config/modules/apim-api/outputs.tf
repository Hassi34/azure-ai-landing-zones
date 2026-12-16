output "id" {
  description = "Resource ID of the API."
  value       = azurerm_api_management_api.this.id
}

output "name" {
  description = "API ID."
  value       = azurerm_api_management_api.this.name
}

output "path" {
  description = "URL suffix of the API on the gateway host."
  value       = azurerm_api_management_api.this.path
}

output "operations" {
  description = "Published operations (method, path, operation ID), as listed in the OpenAPI document."
  value       = local.operations
}

output "policy_xml" {
  description = "The API-scope policy sent to API Management."
  value       = azurerm_api_management_api_policy.this.xml_content
}
