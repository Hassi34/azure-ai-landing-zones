output "foundry_project_endpoint" {
  description = "Endpoint the assistant's agent code and evaluations use."
  value       = module.agent_landing_zone.foundry.projects["assistant"].endpoint
}

output "model_names" {
  description = "Model names for prompt agents (<connection>/<model>)."
  value       = module.agent_landing_zone.ai_gateway_connection.models
}

output "principals_for_gateway_app_roles" {
  description = "Add these to zava-platform/identity/assignments: project → Model.Invoke, Search → its embeddings contract."
  value       = module.agent_landing_zone.principals_for_gateway_app_roles
}

output "search_endpoint" {
  description = "AI Search endpoint for the indexers (Blob and SharePoint)."
  value       = module.agent_landing_zone.search.endpoint
}

output "documents_storage" {
  description = "Document storage account and container IDs."
  value       = module.agent_landing_zone.storage
}

output "container_registry_login_server" {
  description = "Registry for Hosted Agent images."
  value       = module.agent_landing_zone.container_registry.login_server
}

output "names" {
  description = "Deterministic resource names."
  value       = module.agent_landing_zone.names
}
