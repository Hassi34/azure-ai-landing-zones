# =============================================================================
# monitoring: one Log Analytics workspace and one workspace-based App Insights component per environment
# (guide page 10). App Insights keeps local authentication off: APIM sends with its managed identity (Monitoring
# Metrics Publisher, granted by the gateway stack) and the app with its own.
# =============================================================================

resource "azurerm_log_analytics_workspace" "this" {
  name                = var.log_analytics_workspace_name
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "PerGB2018"
  retention_in_days   = var.retention_in_days
  tags                = var.tags

  # Diagnostic settings and workspace-based App Insights do not use the workspace keys.
  local_authentication_enabled = false

  # Lab compromise "Telemetry" (ADR-013): public ingestion and query, no Azure Monitor Private Link Scope.
  internet_ingestion_access_type = "Enabled"
  internet_query_access_type     = "Enabled"
}

resource "azurerm_application_insights" "this" {
  name                = var.application_insights_name
  location            = var.location
  resource_group_name = var.resource_group_name
  workspace_id        = azurerm_log_analytics_workspace.this.id
  application_type    = "web"
  tags                = var.tags

  # Entra-only ingestion: the connection string alone cannot send telemetry.
  local_authentication_enabled = false
  # Lab compromise "Telemetry": public ingestion over the AzureMonitor service tag.
  internet_ingestion_enabled = true
  internet_query_enabled     = true
}

# llm-emit-token-metric drops its dimensions unless the component opts in to custom metrics "with dimensions"
# (research app-and-policies.md §C5). The property is not in the azurerm schema, so it is set here. azurerm writes the
# whole component on its own updates; if that resets the property, this resource shows a diff and sets it again.
# verify on the first deployment: App Insights > Usage and estimated costs > Custom metrics shows "With dimensions".
resource "azapi_update_resource" "custom_metrics_with_dimensions" {
  type        = "Microsoft.Insights/components@2020-02-02"
  resource_id = azurerm_application_insights.this.id

  body = {
    properties = {
      CustomMetricsOptedInType = "WithDimensions"
    }
  }
}

# Owners by Azure role: alerts reach whoever owns the subscription, with no address in code.
resource "azurerm_monitor_action_group" "this" {
  count = var.action_group == null ? 0 : 1

  name                = var.action_group.name
  short_name          = var.action_group.short_name
  resource_group_name = var.resource_group_name
  tags                = var.tags

  arm_role_receiver {
    name                    = "subscription-owners"
    role_id                 = "8e3af657-a8ff-443c-a75c-2fe8c4bcb635" # Owner
    use_common_alert_schema = true
  }
}
