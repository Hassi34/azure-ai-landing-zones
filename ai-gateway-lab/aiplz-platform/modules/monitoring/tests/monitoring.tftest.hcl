# modules/monitoring: Entra-only App Insights, the WithDimensions opt-in, optional action group and workbook.
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan

  mock_resource "azurerm_application_insights" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/components/appi-aiplz-dev-eus2"
    }
  }
  mock_resource "azurerm_log_analytics_workspace" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
    }
  }
}

mock_provider "azapi" {
  override_during = plan
}

variables {
  resource_group_name          = "rg-aiplz-mon-dev-eus2"
  location                     = "eastus2"
  log_analytics_workspace_name = "log-aiplz-dev-eus2"
  application_insights_name    = "appi-aiplz-dev-eus2"
}

run "defaults" {
  command = plan

  assert {
    condition = (
      azurerm_log_analytics_workspace.this.sku == "PerGB2018" &&
      azurerm_log_analytics_workspace.this.retention_in_days == 30 &&
      azurerm_log_analytics_workspace.this.local_authentication_enabled == false
    )
    error_message = "PerGB2018, 30 days, no shared-key access."
  }

  assert {
    condition     = azurerm_application_insights.this.local_authentication_enabled == false && azurerm_application_insights.this.application_type == "web"
    error_message = "App Insights is workspace-based with Entra-only ingestion."
  }

  assert {
    condition     = azapi_update_resource.custom_metrics_with_dimensions.body.properties.CustomMetricsOptedInType == "WithDimensions"
    error_message = "Custom metrics must keep their dimensions (llm-emit-token-metric)."
  }

  assert {
    condition     = length(azurerm_monitor_action_group.this) == 0 && output.action_group_id == null
    error_message = "No action group by default."
  }

  assert {
    condition     = length(azurerm_application_insights_workbook.showback) == 1 && can(regex("^[0-9a-f-]{36}$", azurerm_application_insights_workbook.showback[0].name))
    error_message = "The showback workbook is created with a deterministic GUID name."
  }

  assert {
    condition     = strcontains(azurerm_application_insights_workbook.showback[0].data_json, "Total Tokens") && strcontains(azurerm_application_insights_workbook.showback[0].data_json, "Notebook/1.0")
    error_message = "The workbook queries the token metrics."
  }
}

run "usage_ledger_adds_the_per_request_tab" {
  command = plan

  variables {
    usage_ledger_table = "AiplzUsage_CL"
  }

  assert {
    condition = (
      strcontains(azurerm_application_insights_workbook.showback[0].data_json, "Per-request usage") &&
      strcontains(azurerm_application_insights_workbook.showback[0].data_json, "AiplzUsage_CL") &&
      strcontains(azurerm_application_insights_workbook.showback[0].data_json, "microsoft.operationalinsights/workspaces") &&
      strcontains(azurerm_application_insights_workbook.showback[0].data_json, "Total Tokens")
    )
    error_message = "With the usage pipeline the workbook has two tabs: token metrics and the per-request ledger over AiplzUsage_CL (ADR-051)."
  }
  assert {
    condition     = !can(regex("(?i)(prompt_text|message|content)", join(" ", [for q in local.ledger_queries : q.query])))
    error_message = "The ledger queries read counts and metadata only."
  }
}

run "no_ledger_tab_without_the_pipeline" {
  command = plan

  assert {
    condition     = !strcontains(azurerm_application_insights_workbook.showback[0].data_json, "AiplzUsage_CL") && !strcontains(azurerm_application_insights_workbook.showback[0].data_json, "LinkItem/1.0")
    error_message = "Off (the lab's default): the workbook shows the token metrics only."
  }
}

run "action_group_notifies_owners_by_role" {
  command = plan

  variables {
    action_group      = { name = "ag-aiplz-dev-eus2", short_name = "aiplzdev" }
    showback_workbook = null
  }

  assert {
    condition     = one(azurerm_monitor_action_group.this[0].arm_role_receiver).role_id == "8e3af657-a8ff-443c-a75c-2fe8c4bcb635" && length(azurerm_monitor_action_group.this[0].email_receiver) == 0
    error_message = "The action group notifies the Owner role, never an e-mail address."
  }

  assert {
    condition     = length(azurerm_application_insights_workbook.showback) == 0
    error_message = "showback_workbook = null creates no workbook."
  }
}

run "retention_too_short" {
  command = plan

  variables {
    retention_in_days = 7
  }

  expect_failures = [var.retention_in_days]
}
