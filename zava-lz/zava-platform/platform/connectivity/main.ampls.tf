# Hub Azure Monitor Private Link Scope (platform ADR-0046, ADR-0071): one scope for every landing zone,
# ingestion and query Open first. Landing zones join their workspaces and Application Insights to it
# by name (`ampls-hub-eus2-001` in `rg-hub-eus2-001`). The hub is outside the DNS policy scope, so the
# endpoint's zone group is managed here.

locals {
  monitor_zones = [
    "privatelink.monitor.azure.com",
    "privatelink.oms.opinsights.azure.com",
    "privatelink.ods.opinsights.azure.com",
    "privatelink.agentsvc.azure-automation.net",
    "privatelink.blob.core.windows.net",
  ]
}

resource "azurerm_monitor_private_link_scope" "hub" {
  name                  = local.primary.ampls_name
  resource_group_name   = azurerm_resource_group.hub["primary"].name
  ingestion_access_mode = var.ampls_access_modes.ingestion
  query_access_mode     = var.ampls_access_modes.query
  tags                  = module.tags.tags
}

# The central workspace (../management) joins the scope.
resource "azurerm_monitor_private_link_scoped_service" "central_workspace" {
  name                = "pls-${local.mgmt.log_analytics_workspace_name}"
  resource_group_name = azurerm_resource_group.hub["primary"].name
  scope_name          = azurerm_monitor_private_link_scope.hub.name
  linked_resource_id  = local.mgmt.log_analytics_workspace_id
}

module "ampls_private_endpoint" {
  source = "../../modules/private-endpoint"

  name                           = local.primary.ampls_private_endpoint_name
  location                       = local.hubs.primary.location
  resource_group_name            = azurerm_resource_group.hub["primary"].name
  subnet_id                      = local.primary_subnet_ids.private_endpoints
  private_connection_resource_id = azurerm_monitor_private_link_scope.hub.id
  subresource_names              = ["azuremonitor"]
  private_dns_zone_ids           = [for z in local.monitor_zones : "${local.primary.dns_resource_group_id}/providers/Microsoft.Network/privateDnsZones/${z}"]
  tags                           = module.tags.tags

  depends_on = [module.hub]
}
