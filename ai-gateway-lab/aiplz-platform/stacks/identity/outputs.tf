output "gateway_app_client_id" {
  description = "Client ID of app-aigw-<env> (the aud of v2 tokens)."
  value       = module.gateway_app.client_id
}

output "gateway_audience" {
  description = "Identifier URI of app-aigw-<env>: callers request <audience>/.default."
  value       = module.gateway_app.identifier_uri
}

output "gateway_app_service_principal_object_id" {
  description = "Object ID of the app's service principal."
  value       = module.gateway_app.service_principal_object_id
}
