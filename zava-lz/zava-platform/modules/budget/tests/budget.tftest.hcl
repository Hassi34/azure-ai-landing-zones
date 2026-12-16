# Mocked providers: no Azure access. `apply` runs against the mocks only, so computed values are known.

mock_provider "azapi" {}

mock_provider "time" {
  mock_resource "time_static" {
    defaults = {
      rfc3339 = "2026-11-15T10:20:30Z"
    }
  }
}

variables {
  subscription_id = "11111111-2222-3333-4444-555555555555"
  amount          = 100
  contact_emails  = ["finops@example.com"]
}

run "defaults_alert_at_50_80_100_percent" {
  command = apply

  assert {
    condition     = toset(output.notification_keys) == toset(["actual_GreaterThanOrEqualTo_50_Percent", "actual_GreaterThanOrEqualTo_80_Percent", "actual_GreaterThanOrEqualTo_100_Percent"])
    error_message = "Default thresholds must be 50/80/100% of actual cost (platform ADR-0062)."
  }

  assert {
    condition     = azapi_resource.budget.parent_id == "/subscriptions/11111111-2222-3333-4444-555555555555"
    error_message = "Budget must be scoped to the subscription."
  }

  assert {
    condition     = azapi_resource.budget.body.properties.amount == 100 && azapi_resource.budget.body.properties.timeGrain == "Monthly"
    error_message = "Amount or time grain is wrong."
  }

  assert {
    condition     = azapi_resource.budget.body.properties.timePeriod.startDate == "2026-11-01T00:00:00Z"
    error_message = "Start date must be the first day of the creation month: ${azapi_resource.budget.body.properties.timePeriod.startDate}"
  }

  assert {
    condition     = !contains(keys(azapi_resource.budget.body.properties.timePeriod), "endDate")
    error_message = "No end date unless one is given (Azure defaults to ten years)."
  }

  assert {
    condition = alltrue([
      for n in values(azapi_resource.budget.body.properties.notifications) :
      n.contactRoles == tolist(["Owner"]) && n.contactEmails == tolist(["finops@example.com"]) && n.operator == "GreaterThanOrEqualTo"
    ])
    error_message = "Every notification goes to the same recipients."
  }

  assert {
    condition     = length(azapi_resource.anomaly_alert) == 1 && azapi_resource.anomaly_alert[0].body.kind == "InsightAlert"
    error_message = "A daily anomaly alert is created by default."
  }

  assert {
    condition     = azapi_resource.anomaly_alert[0].body.properties.schedule.endDate == "2031-11-14T00:00:00Z"
    error_message = "Anomaly alert must run for five years by default: ${azapi_resource.anomaly_alert[0].body.properties.schedule.endDate}"
  }

  assert {
    condition     = azapi_resource.anomaly_alert[0].body.properties.viewId == "/subscriptions/11111111-2222-3333-4444-555555555555/providers/Microsoft.CostManagement/views/ms:DailyAnomalyByResourceGroup"
    error_message = "Anomaly alert must use the daily anomaly view of the subscription."
  }

  assert {
    condition     = length(azapi_resource.anomaly_alert[0].body.properties.notification.subject) <= 70
    error_message = "Anomaly alert subject exceeds 70 characters."
  }
}

run "forecast_dates_and_separate_anomaly_recipients" {
  command = apply

  variables {
    name                = "budget-sub-aigw-prod"
    amount              = 200
    forecast_thresholds = [100]
    start_date          = "2027-01-01"
    end_date            = "2030-12-31"
    contact_roles       = ["Owner", "Contributor"]
    anomaly_alert = {
      name         = "anomaly-sub-aigw-prod"
      display_name = "sub-aigw-prod"
      emails       = ["platform@example.com", "finops@example.com"]
      end_date     = "2028-06-30"
    }
  }

  assert {
    condition     = length(output.notification_keys) == 4 && contains(output.notification_keys, "forecasted_GreaterThanOrEqualTo_100_Percent")
    error_message = "Expected three actual and one forecast notification."
  }

  assert {
    condition     = azapi_resource.budget.body.properties.timePeriod.startDate == "2027-01-01T00:00:00Z" && azapi_resource.budget.body.properties.timePeriod.endDate == "2030-12-31T00:00:00Z"
    error_message = "Explicit start and end dates must be used."
  }

  assert {
    condition     = azapi_resource.anomaly_alert[0].body.properties.notification.to == tolist(["platform@example.com", "finops@example.com"]) && azapi_resource.anomaly_alert[0].body.properties.notificationEmail == "platform@example.com"
    error_message = "Anomaly alert must use its own recipients."
  }

  assert {
    condition     = azapi_resource.anomaly_alert[0].body.properties.schedule.endDate == "2028-06-30T00:00:00Z"
    error_message = "Explicit anomaly alert end date must be used."
  }
}

run "roles_only_without_anomaly_alert" {
  command = apply

  variables {
    contact_emails = []
    contact_roles  = ["Owner"]
    anomaly_alert  = { enabled = false }
  }

  assert {
    condition     = length(azapi_resource.anomaly_alert) == 0 && output.anomaly_alert_id == null
    error_message = "Anomaly alert must be skippable."
  }
}

run "rejects_more_than_five_notifications" {
  command = plan

  variables {
    actual_thresholds   = [25, 50, 75, 100]
    forecast_thresholds = [90, 110]
  }

  expect_failures = [var.forecast_thresholds]
}

run "rejects_budget_without_recipients" {
  command = plan

  variables {
    contact_emails = []
    contact_roles  = []
    anomaly_alert  = { enabled = false }
  }

  expect_failures = [var.contact_groups]
}

run "rejects_anomaly_alert_without_email" {
  command = plan

  variables {
    contact_emails = []
  }

  expect_failures = [var.anomaly_alert]
}

run "rejects_start_date_not_on_the_first" {
  command = plan

  variables {
    start_date = "2027-01-15"
  }

  expect_failures = [var.start_date]
}
