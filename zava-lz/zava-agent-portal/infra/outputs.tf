output "resource_group_name" {
  description = "Workload resource group of this environment (created by vending)."
  value       = data.azurerm_resource_group.workload.name
}

output "static_web_app" {
  description = "Static Web App: name, host name and the SPA redirect URI to register on app-portal-<env>."
  value = {
    name           = azurerm_static_web_app.this.name
    default_host   = azurerm_static_web_app.this.default_host_name
    redirect_uri   = "https://${azurerm_static_web_app.this.default_host_name}/"
    linked_backend = azapi_resource.linked_backend.id
  }
}

output "backend" {
  description = "Backend container app, its registry and its managed identity (principal ID: the federated credential subject on app-portal-<env> and the grantee of the gateway's Key Vault and API Center roles)."
  value = {
    container_app_name = azurerm_container_app.backend.name
    fqdn               = azurerm_container_app.backend.ingress[0].fqdn
    registry_name      = azurerm_container_registry.this.name
    registry_server    = azurerm_container_registry.this.login_server
    image_repository   = "${azurerm_container_registry.this.login_server}/portal-api"
    identity_name      = azurerm_user_assigned_identity.backend.name
    identity_client_id = azurerm_user_assigned_identity.backend.client_id
    principal_id       = azurerm_user_assigned_identity.backend.principal_id
  }
}

output "spa_config" {
  description = "Runtime configuration the pipeline writes to the SPA's /config.json (portal ADR-0113)."
  value = {
    tenantId    = data.azurerm_client_config.current.tenant_id
    clientId    = local.portal_client_id
    apiScope    = "api://${local.portal_client_id}/access_as_user"
    apiBaseUrl  = "/api"
    tokenHeader = "X-Portal-Authorization"
    mockApi     = false
  }
}

output "gateway" {
  description = "The gateway resources the backend uses (for the gateway's role assignments)."
  value = {
    subscription_id     = local.gateway_subscription_id
    url                 = local.gateway_url
    app_id_uri          = "api://${local.gateway_client_id}"
    api_center_id       = data.azapi_resource.api_center.id
    key_vault_id        = data.azapi_resource.gateway_key_vault.id
    key_secret_name     = var.gateway.key_secret_name
    trace_workspace_id  = data.azapi_resource.trace_workspace.id
    access_contract_key = "zava-ai-gateway-config/${var.environment}/access-contracts/portal-backend.tfvars"
  }
}

output "data" {
  description = "Conversation index."
  value = {
    cosmos_account = azurerm_cosmosdb_account.this.name
    endpoint       = azurerm_cosmosdb_account.this.endpoint
    database       = local.cosmos.database
    container      = local.cosmos.container
  }
}

output "subnets" {
  description = "Subnets created in the vended spoke."
  value = {
    container_apps    = { id = module.subnet_container_apps.subnet_id, address_prefix = module.subnet_container_apps.address_prefix }
    private_endpoints = { id = module.subnet_private_endpoints.subnet_id, address_prefix = module.subnet_private_endpoints.address_prefix }
  }
}
