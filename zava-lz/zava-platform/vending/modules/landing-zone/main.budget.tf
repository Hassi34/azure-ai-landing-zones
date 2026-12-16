# Budget with 50/80/100% alerts plus a daily cost anomaly alert (platform ADR-0062, ADR-0078, ADR-0256).
module "budget" {
  source = "../../../modules/budget"

  subscription_id     = local.subscription_id
  name                = "budget-${local.lz.subscription.display_name}"
  amount              = local.lz.budget.amount
  actual_thresholds   = local.lz.budget.actual_thresholds
  forecast_thresholds = local.lz.budget.forecast_thresholds
  contact_roles       = ["Owner"]
  contact_emails      = var.cost_alert_emails

  anomaly_alert = {
    name         = "anomaly-${local.lz.subscription.display_name}"
    display_name = local.lz.subscription.display_name
  }

  depends_on = [time_sleep.resource_providers]
}
