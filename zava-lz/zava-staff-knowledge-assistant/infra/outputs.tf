output "release_settings" {
  description = "Everything the release jobs (knowledge/deploy.py, agent/deploy.py, evaluation/run.py) need; the pipeline saves `terraform output -json` as an artifact (ska ADR-0113). No secrets."
  value = {
    environment = var.environment

    foundry_project_name     = module.agent_landing_zone.foundry.projects[local.project_key].name
    foundry_project_endpoint = module.agent_landing_zone.foundry.projects[local.project_key].endpoint
    # Prompt agents address models as <connection>/<model>, e.g. ai-gateway/gpt-5-nano.
    model_prefix = module.agent_landing_zone.ai_gateway_connection.model_prefix

    search_name     = module.agent_landing_zone.search.name
    search_endpoint = module.agent_landing_zone.search.endpoint
    # The template's project connection to AI Search is named after the service (Entra auth).
    search_connection_name = module.agent_landing_zone.search.name

    # The Search data source connects with ResourceId=<documents_storage_id>; and its managed identity.
    documents_storage_name  = module.agent_landing_zone.storage.documents_name
    documents_blob_endpoint = module.agent_landing_zone.storage.documents_blob_url
    documents_storage_id    = module.agent_landing_zone.storage.documents_id
    documents_containers    = local.documents_containers

    # Integrated vectorisation calls the gateway's search-embeddings adapter (ska ADR-0107, ADR-0121): Search's
    # custom Web API skill and vectorizer ask for a token for this audience (the gateway app, api://<client id>).
    ai_gateway_endpoint = var.ai_gateway_endpoint
    ai_gateway_audience = var.ai_gateway_audience
  }
}

output "foundry_project_endpoint" {
  description = "Endpoint the agent code and evaluations use."
  value       = module.agent_landing_zone.foundry.projects[local.project_key].endpoint
}

output "model_names" {
  description = "Model names for prompt agents (<connection>/<model>)."
  value       = module.agent_landing_zone.ai_gateway_connection.models
}

output "principals_for_gateway_app_roles" {
  description = "Add these to zava-platform/identity/assignments: the project identity gets Model.Invoke on app-aigw-<env> (docs/handover-to-platform.md)."
  value       = module.agent_landing_zone.principals_for_gateway_app_roles
}

output "search_principal_id" {
  description = "AI Search system-assigned identity: subject of the SharePoint indexer app's federated credential (ska ADR-0109)."
  value       = module.agent_landing_zone.search.principal_id
}

output "data_plane_role_assignments" {
  description = "Data-plane roles this root grants (ska ADR-0101): key → role and scope."
  value       = { for k, a in local.data_plane_role_assignments : k => { role = a.role, scope = a.scope } }
}

output "names" {
  description = "Deterministic resource names."
  value       = module.agent_landing_zone.names
}
