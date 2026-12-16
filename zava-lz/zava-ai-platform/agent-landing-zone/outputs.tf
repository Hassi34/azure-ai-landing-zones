output "names" {
  description = "Deterministic names of the landing zone's resources (platform ADR-0080): other layers look them up by these."
  value       = merge(local.names, { projects = local.project_names, subnets = { for k, s in local.subnets : k => s.name } })
}

output "resource_group_id" {
  description = "Workload resource group."
  value       = local.resource_group_id
}

output "subnets" {
  description = "Subnets created in the vended spoke: name, address prefix, ID and NSG ID by purpose (agent, pe, aca, acr)."
  value = {
    for k, s in module.subnet : k => {
      name                      = s.subnet_name
      address_prefix            = s.address_prefix
      delegation                = local.subnets[k].delegation
      id                        = s.subnet_id
      network_security_group_id = s.network_security_group_id
    }
  }
}

output "foundry" {
  description = "Foundry account and projects. `project_endpoint` is what agent code and the SDK use."
  value = {
    account_id           = azapi_resource.foundry_account.id
    account_name         = local.names.foundry_account
    account_endpoint     = "https://${local.names.foundry_account}.cognitiveservices.azure.com/"
    account_principal_id = azapi_resource.foundry_account.identity[0].principal_id
    projects = {
      for k, p in azapi_resource.foundry_project : k => {
        id                 = p.id
        name               = local.project_names[k]
        endpoint           = "https://${local.names.foundry_account}.services.ai.azure.com/api/projects/${local.project_names[k]}"
        principal_id       = p.identity[0].principal_id
        capability_host_id = azapi_resource.capability_host[k].id
      }
    }
  }
}

output "ai_gateway_connection" {
  description = "Gateway connection used by prompt agents: model names are `<model_prefix><model>`. Null when ai_gateway is not set."
  value = local.gateway_enabled ? {
    name         = local.gateway_connection_name
    model_prefix = "${local.gateway_connection_name}/"
    models       = [for m in var.ai_gateway.models : "${local.gateway_connection_name}/${m.name}"]
    target       = local.gateway_target
    key_delivery = var.ai_gateway.key_delivery
  } : null
}

output "principals_for_gateway_app_roles" {
  description = "Managed identities that need an app role on the gateway app registration (Model.Invoke for projects; the AI Search identity for its embeddings contract). Assigned in zava-platform/identity/assignments (platform ADR-0112)."
  value = {
    foundry_projects = local.project_principal_ids
    search           = local.search_principal_id
  }
}

output "search" {
  description = "AI Search service (vector stores, Foundry IQ)."
  value = {
    id           = module.search.resource_id
    name         = local.names.search
    endpoint     = "https://${local.names.search}.search.windows.net"
    principal_id = local.search_principal_id
  }
}

output "storage" {
  description = "Agent Service storage and the knowledge document storage."
  value = {
    agent_id                = module.agent_storage.resource_id
    agent_name              = local.names.agent_storage
    documents_id            = module.documents_storage.resource_id
    documents_name          = local.names.documents_storage
    documents_blob_url      = "https://${local.names.documents_storage}.blob.core.windows.net/"
    documents_container_ids = { for c in var.documents_containers : c => "${module.documents_storage.resource_id}/blobServices/default/containers/${c}" }
  }
}

output "cosmos_db" {
  description = "Cosmos DB account of the Agent Service (threads)."
  value = {
    id       = module.cosmos.resource_id
    name     = local.names.cosmos
    endpoint = "https://${local.names.cosmos}.documents.azure.com:443/"
  }
}

output "container_registry" {
  description = "Private container registry (images of Hosted Agents, MCP servers, workers) and its ACR Tasks agent pool."
  value = {
    id            = module.container_registry.resource_id
    name          = local.names.container_registry
    login_server  = "${local.names.container_registry}.azurecr.io"
    agent_pool    = var.acr_tasks_agent_pool.enabled ? local.names.acr_agent_pool : null
    agent_pool_id = var.acr_tasks_agent_pool.enabled ? azapi_resource.acr_agent_pool[0].id : null
  }
}

output "app_configuration" {
  description = "App Configuration store."
  value = {
    id       = module.app_configuration.resource_id
    name     = local.names.app_configuration
    endpoint = "https://${local.names.app_configuration}.azconfig.io"
  }
}

output "key_vault" {
  description = "Key Vault (RBAC)."
  value = {
    id   = module.key_vault.resource_id
    name = local.names.key_vault
    uri  = "https://${local.names.key_vault}.vault.azure.net/"
  }
}

output "application_insights" {
  description = "Application Insights bound to the AI trace workspace."
  value = {
    id                    = module.application_insights.resource_id
    name                  = local.names.application_insights
    ai_trace_workspace_id = local.ai_trace_workspace_id
    ampls_id              = local.ampls_id
  }
}

output "application_insights_connection_string" {
  description = "Connection string for OpenTelemetry exporters (senders authenticate with Entra; local auth is off)."
  value       = module.application_insights.connection_string
  sensitive   = true
}

output "container_apps_environment" {
  description = "Container Apps environment and the workload identity, or null when disabled."
  value = var.enable_container_apps ? {
    id                          = azapi_resource.container_apps_environment[0].id
    name                        = local.names.container_apps_environment
    default_domain              = azapi_resource.container_apps_environment[0].output.properties.defaultDomain
    workload_identity_id        = module.workload_identity[0].resource_id
    workload_identity_client_id = module.workload_identity[0].client_id
    workload_principal_id       = module.workload_identity[0].principal_id
  } : null
}

output "durable_task_scheduler" {
  description = "Durable Task Scheduler and task hubs, or null when disabled."
  value = var.enable_durable_task_scheduler ? {
    id        = azapi_resource.durable_task_scheduler[0].id
    name      = local.names.durable_task_scheduler
    endpoint  = azapi_resource.durable_task_scheduler[0].output.properties.endpoint
    task_hubs = { for k, h in azapi_resource.durable_task_hub : k => h.id }
  } : null
}

output "postgresql" {
  description = "PostgreSQL Flexible Server, or null when disabled."
  value = var.enable_postgresql ? {
    id   = module.postgresql[0].resource_id
    name = local.names.postgresql
    fqdn = module.postgresql[0].fqdn
  } : null
}

output "grounding_with_bing" {
  description = "Grounding with Bing resource and connection, or null when disabled."
  value = var.enable_grounding_with_bing ? {
    id              = azapi_resource.bing[0].id
    connection_name = local.names.bing
  } : null
}
