# Plan-only tests with mocked providers: no Azure access.

mock_provider "azurerm" {}
mock_provider "azapi" {}
mock_provider "modtm" {}
mock_provider "random" {}

variables {
  environment = "prod"
  subscription_ids = {
    platform = "00000000-0000-0000-0000-000000000001"
  }
  alert_email_addresses = ["platform-alerts@example.com"]
  enable_telemetry      = false
}

run "central_workspace_follows_the_names_governance_uses" {
  command = plan

  assert {
    condition     = output.log_analytics_workspace_name == "log-mgmt-eus2-001"
    error_message = "Workspace name must match ../names (the ALZ policies point at it)."
  }

  assert {
    condition     = module.management.log_analytics_workspace.name == "log-mgmt-eus2-001" || module.management.log_analytics_workspace.name == null
    error_message = "Unexpected workspace name in the management module."
  }
}

run "audit_tables_keep_six_years" {
  command = plan

  assert {
    condition     = length(azapi_update_resource.audit_table_retention) == 9 && alltrue([for t in azapi_update_resource.audit_table_retention : t.body.properties.totalRetentionInDays == 2191 && t.body.properties.retentionInDays == 90])
    error_message = "Audit tables need 90 days interactive and 2191 days total retention (platform ADR-0045, ADR-0072)."
  }

  assert {
    condition     = contains(keys(azapi_update_resource.audit_table_retention), "AzureActivity") && contains(keys(azapi_update_resource.audit_table_retention), "AZFWApplicationRule")
    error_message = "Activity and firewall logs belong to the audit set."
  }
}

run "entra_export_is_off_by_default" {
  command = plan

  assert {
    condition     = length(azurerm_monitor_aad_diagnostic_setting.entra_audit) == 0
    error_message = "Tenant diagnostic settings need an Entra role; off unless an administrator applies them."
  }
}

run "one_budget_for_sub_platform" {
  command = plan

  assert {
    condition     = azurerm_consumption_budget_subscription.platform.amount == 420 && azurerm_consumption_budget_subscription.platform.subscription_id == "/subscriptions/00000000-0000-0000-0000-000000000001"
    error_message = "sub-platform budget is $420 (platform ADR-0120)."
  }

  assert {
    condition     = toset([for n in azurerm_consumption_budget_subscription.platform.notification : n.threshold]) == toset([50, 80, 100])
    error_message = "Budget alerts at 50/80/100 % (platform ADR-0062)."
  }

  assert {
    condition     = length(azurerm_cost_anomaly_alert.platform) == 1
    error_message = "sub-platform gets a cost anomaly alert."
  }
}

run "lab_cost_guard" {
  command = plan

  assert {
    condition     = length(azurerm_monitor_scheduled_query_rules_alert_v2.daily_cap) == 1
    error_message = "The lab daily cap needs an alert (platform ADR-0210)."
  }
}

run "canary_is_not_deployed" {
  command = plan

  variables {
    environment = "canary"
  }

  expect_failures = [var.environment]
}
