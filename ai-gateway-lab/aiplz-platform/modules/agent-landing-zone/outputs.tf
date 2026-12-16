output "vnet_id" {
  description = "Resource ID of the landing zone's VNet: network.vnet_id of its attachment file in aiplz-gateway-config (onboarding/<env>/landing-zones/<workload>.yaml)."
  value       = azurerm_virtual_network.this.id
}

output "vnet_name" {
  description = "Name of the landing zone's VNet."
  value       = azurerm_virtual_network.this.name
}

output "subnet_ids" {
  description = "Subnet IDs: container_apps (snet-aca) and private_endpoints (snet-pe)."
  value = {
    container_apps    = azurerm_subnet.container_apps.id
    private_endpoints = azurerm_subnet.private_endpoints.id
  }
}

output "agents" {
  description = <<-EOT
    Per agent (ADR-052), keyed by agent name:
      kind, code     as given
      principal_id   the gateway caller's object ID: callers[].object_id of the agent's onboarding file (a container
                     agent's user-assigned identity, a Foundry agent's project identity)
      identity_name  that caller's name (the identity, or the Foundry project)
      container      kind container, else null: identity_id (attach it to the agent's Container App and test job),
                     client_id (its AZURE_CLIENT_ID), container_app_name and test_job_name (the names to create) and
                     gateway_key_secret_uri, the versionless URI of its gateway key in the landing zone's Key Vault
                     (GATEWAY_KEY_SECRET_URI: the agent reads it at run time; the secret exists once it is onboarded,
                     ADR-053)
      foundry        kind foundry, else null: project_name, project_id, project_endpoint (Agents v2 and Responses API),
                     connection_name (created by the project's onboarding state, ADR-053) and model_references
                     (<connection>/<deployment>, what agents use)
  EOT
  value = {
    for name, a in var.agents : name => {
      kind          = a.kind
      code          = a.code
      principal_id  = a.kind == "container" ? azurerm_user_assigned_identity.agent[name].principal_id : local.foundry_principal_ids[name]
      identity_name = a.kind == "container" ? local.agent_names[name].identity : local.agent_names[name].foundry_project
      container = a.kind == "container" ? {
        identity_id        = azurerm_user_assigned_identity.agent[name].id
        client_id          = azurerm_user_assigned_identity.agent[name].client_id
        container_app_name = local.agent_names[name].container_app
        test_job_name      = local.agent_names[name].test_job
        # Versionless, so the agent always reads the current key (a rotation writes a new version, ADR-053).
        gateway_key_secret_uri = "${azurerm_key_vault.this.vault_uri}secrets/${local.gateway_key_name_prefix}${name}"
      } : null
      foundry = a.kind == "foundry" ? {
        project_name     = azapi_resource.foundry_project[name].name
        project_id       = azapi_resource.foundry_project[name].id
        project_endpoint = "https://${local.names.foundry_account}.services.ai.azure.com/api/projects/${local.agent_names[name].foundry_project}"
        connection_name  = local.names.foundry_gateway_connection
        model_references = [for m in a.models : "${local.names.foundry_gateway_connection}/${m}"]
      } : null
    }
  }
}

output "key_vault" {
  description = "The landing zone's Key Vault (ADR-053): id, name, uri (https://<name>.vault.azure.net/) and private_endpoint_name (its private endpoint in snet-pe, whose address the landing zone's attachment writes into the hub's privatelink.vaultcore.azure.net). It holds each onboarded container agent's gateway key; the keys are written by aiplz-gateway-config, never by this module."
  value = {
    id                    = azurerm_key_vault.this.id
    name                  = azurerm_key_vault.this.name
    uri                   = azurerm_key_vault.this.vault_uri
    private_endpoint_name = azurerm_private_endpoint.key_vault.name
  }
}

output "probe_identity_id" {
  description = "Resource ID of the probe identity (never onboarded; test T4)."
  value       = azurerm_user_assigned_identity.probe.id
}

output "probe_identity_principal_id" {
  description = "Object ID of the probe identity."
  value       = azurerm_user_assigned_identity.probe.principal_id
}

output "probe_identity_client_id" {
  description = "Client ID of the probe identity (the test job's PROBE_CLIENT_ID)."
  value       = azurerm_user_assigned_identity.probe.client_id
}

output "container_app_environment_id" {
  description = "Resource ID of the Container Apps environment; null while runtime_enabled is false."
  value       = one(azurerm_container_app_environment.this[*].id)
}

output "container_app_environment_default_domain" {
  description = "Default domain of the Container Apps environment; null while runtime_enabled is false."
  value       = one(azurerm_container_app_environment.this[*].default_domain)
}

output "log_analytics_workspace_id" {
  description = "Resource ID of the landing zone's Log Analytics workspace (Container Apps logs, ADR-031)."
  value       = azurerm_log_analytics_workspace.this.id
}

output "resource_group_name" {
  description = "Resource group of the landing zone (the input, passed through for the agents' own resources)."
  value       = var.resource_group_name
}

output "telemetry_env" {
  description = "The telemetry contract (ADR-049): environment variables every container of the landing zone sets. APPLICATIONINSIGHTS_CONNECTION_STRING (the platform App Insights), ENABLE_INSTRUMENTATION=true, ENABLE_SENSITIVE_DATA=false (no message content in the agents' spans), OTEL_RESOURCE_ATTRIBUTES (deployment.environment and service.namespace = the landing zone). OTEL_SERVICE_NAME is left to each container. Sensitive because the connection string comes from a sensitive provider attribute: plans hide the whole map."
  value       = local.telemetry_env
  sensitive   = true
}

output "foundry" {
  description = "The landing zone's Foundry resource (ADR-050), null while no agent has kind foundry: account_name, setup (basic or standard) and, for standard, the stores its projects share (document, blob, vector). Each Foundry agent's project is in the output agents."
  value = local.foundry ? {
    account_name = azurerm_cognitive_account.foundry[0].name
    setup        = var.foundry_setup
    stores = local.standard ? {
      document = azurerm_cosmosdb_account.foundry[0].id
      blob     = azurerm_storage_account.foundry[0].id
      vector   = azurerm_search_service.foundry[0].id
    } : null
  } : null
}
