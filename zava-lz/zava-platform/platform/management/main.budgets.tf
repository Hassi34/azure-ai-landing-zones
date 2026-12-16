# Budget with 50/80/100 % alerts and a cost anomaly alert for sub-platform (platform ADR-0062, ADR-0078,
# ADR-0120). Landing-zone subscriptions get theirs from vending.

resource "azurerm_consumption_budget_subscription" "platform" {
  name            = "budget-platform"
  subscription_id = "/subscriptions/${var.subscription_ids.platform}"
  amount          = var.budget_amount
  time_grain      = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  dynamic "notification" {
    for_each = [50, 80, 100]

    content {
      enabled        = true
      threshold      = notification.value
      operator       = "GreaterThanOrEqualTo"
      threshold_type = "Actual"
      contact_emails = var.alert_email_addresses
      contact_groups = [azurerm_monitor_action_group.platform.id]
      contact_roles  = ["Owner"]
    }
  }

  lifecycle {
    # Azure moves the start date forward; changing it in code would recreate the budget.
    ignore_changes = [time_period]
  }
}

resource "azurerm_cost_anomaly_alert" "platform" {
  count = length(var.alert_email_addresses) > 0 ? 1 : 0

  name            = "anomaly-platform"
  display_name    = "Zava sub-platform cost anomaly"
  subscription_id = "/subscriptions/${var.subscription_ids.platform}"
  email_subject   = "Cost anomaly in sub-platform"
  email_addresses = var.alert_email_addresses
}
