# =============================================================================
# Everything the gateway needs from the other stacks, found by deterministic name (no remote state). A missing one
# fails the plan: the stacks run in order network -> monitoring -> identity -> ai-services -> gateway.
# =============================================================================

data "azurerm_resource_group" "gateway" {
  name = local.names.resource_groups.gateway
}

data "azurerm_subnet" "apim_outbound" {
  name                 = local.names.subnets.apim_outbound
  virtual_network_name = local.names.hub_virtual_network
  resource_group_name  = local.names.resource_groups.network
}

data "azurerm_subnet" "private_endpoints" {
  name                 = local.names.subnets.private_endpoints
  virtual_network_name = local.names.hub_virtual_network
  resource_group_name  = local.names.resource_groups.network
}

data "azurerm_private_dns_zone" "apim_gateway" {
  name                = module.naming.private_dns_zones.apim_gateway
  resource_group_name = local.names.resource_groups.network
}

data "azurerm_application_security_group" "apim_private_endpoint" {
  name                = local.names.application_security_groups.apim_private_endpoint
  resource_group_name = local.names.resource_groups.network
}

# A plain GET (the azurerm data source would also list the account's keys, which a Reader cannot).
data "azapi_resource" "foundry_account" {
  type        = "Microsoft.CognitiveServices/accounts@2024-10-01"
  resource_id = "/subscriptions/${var.subscription_id}/resourceGroups/${local.names.resource_groups.ai_services}/providers/Microsoft.CognitiveServices/accounts/${local.names.foundry_account}"
}

# The optional de-identification service (ADR-048), created by ai-services when deid_enabled.
data "azapi_resource" "deid" {
  count = var.deid_enabled ? 1 : 0

  type        = "Microsoft.HealthDataAIServices/deidServices@2024-09-20"
  resource_id = "/subscriptions/${var.subscription_id}/resourceGroups/${local.names.resource_groups.ai_services}/providers/Microsoft.HealthDataAIServices/deidServices/${local.names.deid_service}"
}

# The optional usage pipeline's event hub (ADR-051), created by the monitoring stack when usage_pipeline_enabled.
data "azapi_resource" "usage_event_hub" {
  count = var.usage_pipeline_enabled ? 1 : 0

  type        = "Microsoft.EventHub/namespaces/eventhubs@2024-01-01"
  resource_id = "/subscriptions/${var.subscription_id}/resourceGroups/${local.names.resource_groups.monitoring}/providers/Microsoft.EventHub/namespaces/${local.names.usage_pipeline.event_hubs_namespace}/eventhubs/${local.names.usage_pipeline.event_hub}"
}

data "azurerm_application_insights" "this" {
  name                = local.names.application_insights
  resource_group_name = local.names.resource_groups.monitoring
}

# A plain GET (the azurerm data source would read the shared keys, which a Reader cannot).
data "azapi_resource" "log_analytics_workspace" {
  type        = "Microsoft.OperationalInsights/workspaces@2023-09-01"
  resource_id = "/subscriptions/${var.subscription_id}/resourceGroups/${local.names.resource_groups.monitoring}/providers/Microsoft.OperationalInsights/workspaces/${local.names.log_analytics_workspace}"
}

# The identifier URI is unique in the tenant, unlike a display name.
data "azuread_application" "gateway" {
  identifier_uri = local.names.gateway_audience
}
