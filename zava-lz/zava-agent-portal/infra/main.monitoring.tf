# Application Insights (portal ADR-0110): bound to the environment's AI trace workspace in the gateway
# subscription (30 days; the workspace for anything that may hold prompt content, ai-platform ADR-0027),
# Entra-only ingestion (local authentication off), private ingestion through the hub AMPLS.

resource "azurerm_application_insights" "this" {
  name                = local.names.application_insights
  location            = var.location
  resource_group_name = data.azurerm_resource_group.workload.name
  application_type    = "web"
  workspace_id        = data.azapi_resource.trace_workspace.id

  local_authentication_enabled = false
  internet_ingestion_enabled   = var.monitoring.internet_ingestion_enabled
  internet_query_enabled       = true
  retention_in_days            = 30
  daily_data_cap_in_gb         = var.monitoring.daily_data_cap_in_gb

  tags = local.tags
}

resource "azapi_resource" "ampls_scoped_resource" {
  count = var.monitoring.ampls_enabled ? 1 : 0

  type      = "Microsoft.Insights/privateLinkScopes/scopedResources@2023-06-01-preview"
  name      = local.names.application_insights
  parent_id = data.azapi_resource.ampls[0].id

  body = {
    properties = {
      linkedResourceId = azurerm_application_insights.this.id
    }
  }
}

resource "azurerm_role_assignment" "backend_metrics_publisher" {
  scope                = azurerm_application_insights.this.id
  role_definition_name = "Monitoring Metrics Publisher"
  principal_id         = azurerm_user_assigned_identity.backend.principal_id
  principal_type       = "ServicePrincipal"
  description          = "Portal backend sends telemetry with Entra authentication (portal ADR-0110)."
}
