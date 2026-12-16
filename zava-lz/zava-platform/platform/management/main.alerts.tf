# Platform alerting, AMBA-minimal (platform ADR-0049, ADR-0212): one action group, free activity-log
# alerts on deletion of the management resources, and an hourly daily-cap alert. Service health alerts
# come from the ALZ Deploy-SvcHealth-BuiltIn assignment (../governance). Connectivity alerts live in
# ../connectivity next to the resources and use this action group by name (platform ADR-0080).

resource "azurerm_monitor_action_group" "platform" {
  name                = local.names.action_group_name
  resource_group_name = local.names.resource_group_name
  short_name          = local.names.action_group_short_name
  tags                = module.tags.tags

  dynamic "email_receiver" {
    for_each = toset(var.alert_email_addresses)

    content {
      name                    = "email-${index(var.alert_email_addresses, email_receiver.value)}"
      email_address           = email_receiver.value
      use_common_alert_schema = true
    }
  }

  depends_on = [module.management]
}

locals {
  delete_alerts = {
    workspace-delete = {
      description    = "The central Log Analytics workspace is being deleted."
      operation_name = "Microsoft.OperationalInsights/workspaces/delete"
    }
    workspace-purge = {
      description    = "Data is being purged from the central Log Analytics workspace."
      operation_name = "Microsoft.OperationalInsights/workspaces/purge/action"
    }
    action-group-delete = {
      description    = "A platform action group is being deleted."
      operation_name = "Microsoft.Insights/actionGroups/delete"
    }
  }
}

resource "azurerm_monitor_activity_log_alert" "delete" {
  for_each = local.delete_alerts

  name                = "${local.names.alerts_prefix}-${each.key}"
  resource_group_name = local.names.resource_group_name
  location            = "global"
  scopes              = ["/subscriptions/${var.subscription_ids.platform}"]
  description         = each.value.description
  tags                = module.tags.tags

  criteria {
    category       = "Administrative"
    operation_name = each.value.operation_name
  }

  action {
    action_group_id = azurerm_monitor_action_group.platform.id
  }
}

# The lab daily cap (platform ADR-0210) stops ingestion when reached — say so.
resource "azurerm_monitor_scheduled_query_rules_alert_v2" "daily_cap" {
  count = var.log_analytics.daily_quota_gb > 0 ? 1 : 0

  name                 = "${local.names.alerts_prefix}-daily-cap"
  resource_group_name  = local.names.resource_group_name
  location             = var.location
  scopes               = [module.management.resource_id]
  description          = "The central workspace reached its daily cap; ingestion is paused until the next day."
  severity             = 2
  evaluation_frequency = "PT1H"
  window_duration      = "PT1H"
  tags                 = module.tags.tags

  criteria {
    query                   = "_LogOperation | where Category =~ \"Ingestion\" and Operation has \"Data collection\" and Detail has \"daily\""
    time_aggregation_method = "Count"
    operator                = "GreaterThan"
    threshold               = 0
  }

  action {
    action_groups = [azurerm_monitor_action_group.platform.id]
  }
}
