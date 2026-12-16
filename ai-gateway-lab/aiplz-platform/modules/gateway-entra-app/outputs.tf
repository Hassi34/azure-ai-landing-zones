output "client_id" {
  description = "Client (application) ID: the aud of v2 tokens and the aiplz-gateway-app-client-id named value."
  value       = azuread_application.gateway.client_id
}

output "object_id" {
  description = "Object ID of the application."
  value       = azuread_application.gateway.object_id
}

output "service_principal_object_id" {
  description = "Object ID of the service principal."
  value       = azuread_service_principal.gateway.object_id
}

output "identifier_uri" {
  description = "Application ID URI (the audience callers request: <uri>/.default)."
  value       = var.identifier_uri
}

output "display_name" {
  description = "Display name of the application."
  value       = azuread_application.gateway.display_name
}

output "invoke_role_id" {
  description = "ID of the Gateway.Invoke app role (for production assignments)."
  value       = local.invoke_role_id
}

output "tenant_id" {
  description = "Tenant of the application."
  value       = data.azuread_client_config.current.tenant_id
}
