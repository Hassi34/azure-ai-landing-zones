# Subscription budget with 50/80/100% alerts and a daily cost anomaly alert (platform ADR-0062, ADR-0078,
# ADR-0256). AzAPI with an explicit scope, so one root can manage budgets in many subscriptions.

locals {
  scope = "/subscriptions/${var.subscription_id}"

  start_date = coalesce(var.start_date, formatdate("YYYY-MM-01", time_static.created.rfc3339))

  notifications = merge(
    { for t in distinct(var.actual_thresholds) : "actual_GreaterThanOrEqualTo_${t}_Percent" => { type = "Actual", threshold = t } },
    { for t in distinct(var.forecast_thresholds) : "forecasted_GreaterThanOrEqualTo_${t}_Percent" => { type = "Forecasted", threshold = t } },
  )

  anomaly_emails       = var.anomaly_alert.emails != null ? var.anomaly_alert.emails : var.contact_emails
  anomaly_display_name = coalesce(var.anomaly_alert.display_name, "Daily cost anomalies")
  anomaly_end_date = (
    var.anomaly_alert.end_date != null
    ? "${var.anomaly_alert.end_date}T00:00:00Z"
    : formatdate("YYYY-MM-DD'T'00:00:00Z", timeadd(time_static.created.rfc3339, "43800h")) # five years
  )
}

# Fixes the creation time so start dates don't move on later plans.
resource "time_static" "created" {}

resource "azapi_resource" "budget" {
  type      = "Microsoft.Consumption/budgets@2021-10-01"
  name      = var.name
  parent_id = local.scope

  body = {
    properties = {
      amount    = var.amount
      category  = "Cost"
      timeGrain = var.time_grain
      timePeriod = merge(
        { startDate = "${local.start_date}T00:00:00Z" },
        var.end_date == null ? {} : { endDate = "${var.end_date}T00:00:00Z" },
      )
      notifications = {
        for key, n in local.notifications : key => {
          enabled       = true
          operator      = "GreaterThanOrEqualTo"
          threshold     = n.threshold
          thresholdType = n.type
          contactEmails = var.contact_emails
          contactRoles  = var.contact_roles
          contactGroups = var.contact_groups
          locale        = "en-us"
        }
      }
    }
  }
}

# Cost Management anomaly detection runs daily on every subscription; this alert emails its findings.
resource "azapi_resource" "anomaly_alert" {
  count = var.anomaly_alert.enabled ? 1 : 0

  type      = "Microsoft.CostManagement/scheduledActions@2022-10-01"
  name      = var.anomaly_alert.name
  parent_id = local.scope

  body = {
    kind = "InsightAlert"
    properties = {
      displayName = local.anomaly_display_name
      status      = "Enabled"
      viewId      = "${local.scope}/providers/Microsoft.CostManagement/views/ms:DailyAnomalyByResourceGroup"
      notification = {
        to      = local.anomaly_emails
        subject = substr("Cost anomaly: ${local.anomaly_display_name}", 0, 70)
      }
      notificationEmail = local.anomaly_emails[0]
      schedule = {
        frequency = "Daily"
        startDate = time_static.created.rfc3339
        endDate   = local.anomaly_end_date
      }
    }
  }
}
