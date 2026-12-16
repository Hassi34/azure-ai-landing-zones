# AMBA-minimal connectivity alerts (platform ADR-0049, ADR-0212), sent to the platform action group
# created by ../management (found by its deterministic ID, platform ADR-0080). Activity log alerts are
# free; the firewall health metric alert costs cents per month and exists only while the firewall does.

locals {
  hub_delete_alerts = {
    vnet-delete          = { description = "A hub virtual network is being deleted.", operation_name = "Microsoft.Network/virtualNetworks/delete" }
    firewall-delete      = { description = "The hub firewall is being deleted.", operation_name = "Microsoft.Network/azureFirewalls/delete" }
    peering-delete       = { description = "A hub peering is being deleted.", operation_name = "Microsoft.Network/virtualNetworks/virtualNetworkPeerings/delete" }
    route-table-change   = { description = "A route table changed.", operation_name = "Microsoft.Network/routeTables/write" }
    private-zone-delete  = { description = "A central private DNS zone is being deleted.", operation_name = "Microsoft.Network/privateDnsZones/delete" }
    dns-resolver-delete  = { description = "The DNS private resolver is being deleted.", operation_name = "Microsoft.Network/dnsResolvers/delete" }
    network-manager-edit = { description = "The network manager or an IP pool changed.", operation_name = "Microsoft.Network/networkManagers/write" }
  }
}

resource "azurerm_monitor_activity_log_alert" "hub" {
  for_each = local.hub_delete_alerts

  name                = "${local.primary.alerts_prefix}-${each.key}"
  resource_group_name = azurerm_resource_group.hub["primary"].name
  location            = "global"
  scopes              = [azurerm_resource_group.hub["primary"].id, azurerm_resource_group.dns.id]
  description         = each.value.description
  tags                = module.tags.tags

  criteria {
    category       = "Administrative"
    operation_name = each.value.operation_name
  }

  action {
    action_group_id = local.mgmt.action_group_id
  }
}

resource "azurerm_monitor_metric_alert" "firewall_health" {
  count = var.enable_firewall ? 1 : 0

  name                = "${local.primary.alerts_prefix}-firewall-health"
  resource_group_name = azurerm_resource_group.hub["primary"].name
  scopes              = [module.hub.firewall_resource_ids["primary"]]
  description         = "Firewall health below 90 % (AMBA threshold)."
  severity            = 1
  frequency           = "PT5M"
  window_size         = "PT15M"
  tags                = module.tags.tags

  criteria {
    metric_namespace = "Microsoft.Network/azureFirewalls"
    metric_name      = "FirewallHealth"
    aggregation      = "Average"
    operator         = "LessThan"
    threshold        = 90
  }

  action {
    action_group_id = local.mgmt.action_group_id
  }
}
