# =============================================================================
# stacks/monitoring: Log Analytics and App Insights of the environment (guide page 10). The gateway stack writes
# to them; gateway-config and the agent find App Insights by name. With usage_pipeline_enabled (off in the lab) also
# the per-request usage pipeline (ADR-051): Event Hubs, the usage ledger function and AiplzUsage_CL in this workspace.
# =============================================================================

data "azurerm_resource_group" "monitoring" {
  name = local.names.resource_groups.monitoring
}

locals {
  action_group = var.action_group_enabled ? {
    name       = local.names.action_group
    short_name = "aiplz${var.environment}"
  } : null
}

module "monitoring" {
  source = "../../modules/monitoring"

  resource_group_name          = data.azurerm_resource_group.monitoring.name
  location                     = var.location
  log_analytics_workspace_name = local.names.log_analytics_workspace
  application_insights_name    = local.names.application_insights
  retention_in_days            = var.log_analytics_retention_days
  action_group                 = local.action_group

  showback_workbook = var.showback_workbook_enabled ? {
    display_name = "AI gateway showback (${var.environment})"
  } : null
  usage_ledger_table = var.usage_pipeline_enabled ? local.names.usage_pipeline.table : null

  tags = local.tags
}

# --- the optional usage pipeline (ADR-051): off in the lab ------------------------------------------------------
# What stacks/network created for it, found by name.

data "azurerm_subnet" "private_endpoints" {
  count = var.usage_pipeline_enabled ? 1 : 0

  name                 = local.names.subnets.private_endpoints
  virtual_network_name = local.names.hub_virtual_network
  resource_group_name  = local.names.resource_groups.network
}

data "azurerm_subnet" "functions" {
  count = var.usage_pipeline_enabled ? 1 : 0

  name                 = local.names.subnets.functions
  virtual_network_name = local.names.hub_virtual_network
  resource_group_name  = local.names.resource_groups.network
}

data "azurerm_private_dns_zone" "event_hubs" {
  count = var.usage_pipeline_enabled ? 1 : 0

  name                = module.naming.optional_private_dns_zones.event_hubs
  resource_group_name = local.names.resource_groups.network
}

data "azurerm_application_security_group" "event_hubs" {
  count = var.usage_pipeline_enabled ? 1 : 0

  name                = local.names.application_security_groups.eventhub_private_endpoint
  resource_group_name = local.names.resource_groups.network
}

module "usage_pipeline" {
  source = "../../modules/usage-pipeline"
  count  = var.usage_pipeline_enabled ? 1 : 0

  names                      = local.names.usage_pipeline
  resource_group_name        = data.azurerm_resource_group.monitoring.name
  location                   = var.location
  log_analytics_workspace_id = module.monitoring.log_analytics_workspace_id
  application_insights = {
    id                = module.monitoring.application_insights_id
    connection_string = module.monitoring.application_insights_connection_string
  }
  private_endpoint = {
    subnet_id                     = data.azurerm_subnet.private_endpoints[0].id
    private_dns_zone_id           = data.azurerm_private_dns_zone.event_hubs[0].id
    application_security_group_id = data.azurerm_application_security_group.event_hubs[0].id
  }
  functions_subnet_id  = data.azurerm_subnet.functions[0].id
  event_retention_days = var.usage_event_retention_days
  table_retention_days = var.usage_table_retention_days
  tags                 = local.tags
}
