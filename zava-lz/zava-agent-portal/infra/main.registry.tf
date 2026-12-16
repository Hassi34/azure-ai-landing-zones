# Container registry (portal ADR-0109): Basic, one per environment — the cheapest SKU; private endpoints
# need Premium (~$50/month). Entra only (no admin user, no anonymous pull). The backend pulls with its
# managed identity; the pipeline's apply identity pushes.

resource "azurerm_container_registry" "this" {
  name                          = local.names.container_registry
  location                      = var.location
  resource_group_name           = data.azurerm_resource_group.workload.name
  sku                           = "Basic"
  admin_enabled                 = false
  anonymous_pull_enabled        = false
  public_network_access_enabled = true
  tags                          = local.tags
}

resource "azurerm_role_assignment" "backend_acr_pull" {
  scope                = azurerm_container_registry.this.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.backend.principal_id
  principal_type       = "ServicePrincipal"
  description          = "Portal backend pulls its image (portal ADR-0109)."
}

# The identity running this apply (the vended id-portal-apply-<env>-eus2-001) pushes images in the app
# deployment stage.
resource "azurerm_role_assignment" "pipeline_acr_push" {
  scope                = azurerm_container_registry.this.id
  role_definition_name = "AcrPush"
  principal_id         = data.azurerm_client_config.current.object_id
  description          = "Portal pipeline (apply identity) pushes backend images (portal ADR-0115)."
}
