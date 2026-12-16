# Application Insights of the landing zone, bound to the environment's AI trace workspace in the gateway
# subscription (ai-platform ADR-0010, ADR-0027, ADR-0158) and joined to the hub AMPLS (platform ADR-0046,
# ADR-0071). Resource logs still go to the central workspace through policy (platform ADR-0047).

module "application_insights" {
  source  = "Azure/avm-res-insights-component/azurerm"
  version = "0.5.0"

  name         = local.names.application_insights
  location     = var.location
  parent_id    = local.resource_group_id
  workspace_id = local.ai_trace_workspace_id

  application_type              = "web"
  local_authentication_disabled = true # senders authenticate with Entra (Monitoring Metrics Publisher)
  internet_ingestion_enabled    = var.application_insights.internet_ingestion_enabled
  internet_query_enabled        = var.application_insights.internet_query_enabled
  daily_data_cap_in_gb          = var.application_insights.daily_data_cap_in_gb
  retention_in_days             = 30 # traces are kept 30 days (ai-platform ADR-0010)

  monitor_private_link_scope = local.ampls_enabled ? {
    hub = { resource_id = local.ampls_id }
  } : {}

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}
