# stacks/monitoring: names and toggles (mocked, plan only).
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
  mock_data "azurerm_subnet" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-func"
    }
  }
  mock_data "azurerm_private_dns_zone" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.servicebus.windows.net"
    }
  }
  mock_data "azurerm_application_security_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-evh-pe-dev-eus2"
    }
  }
  mock_resource "azurerm_eventhub_namespace" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde" }
  }
  mock_resource "azurerm_eventhub" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde/eventhubs/aiplz-usage" }
  }
  mock_resource "azurerm_private_endpoint" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Network/privateEndpoints/pe-evhns-aiplz-dev" }
  }
  mock_resource "azurerm_storage_account" {
    defaults = {
      id                    = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Storage/storageAccounts/staiplzfndevabcde"
      primary_blob_endpoint = "https://staiplzfndevabcde.blob.core.windows.net/"
    }
  }
  mock_resource "azurerm_user_assigned_identity" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-aiplz-usage-dev-eus2"
      principal_id = "00000000-0000-0000-0000-0000000000a1"
      client_id    = "00000000-0000-0000-0000-0000000000a2"
    }
  }
  mock_resource "azurerm_service_plan" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Web/serverFarms/asp-aiplz-usage-dev-eus2" }
  }
  mock_resource "azurerm_monitor_data_collection_endpoint" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/dataCollectionEndpoints/dce-aiplz-usage-dev-eus2" }
  }
  mock_resource "azurerm_monitor_data_collection_rule" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/dataCollectionRules/dcr-aiplz-usage-dev-eus2" }
  }
}

mock_provider "azapi" {
  override_during = plan
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000002"
  tenant_id       = "00000000-0000-0000-0000-000000000001"
  environment     = "dev"
}

run "dev_monitoring" {
  command = plan

  assert {
    condition     = module.monitoring.log_analytics_workspace_name == "log-aiplz-dev-eus2" && module.monitoring.application_insights_name == "appi-aiplz-dev-eus2"
    error_message = "Names follow data.py RES."
  }

  assert {
    condition     = module.monitoring.action_group_id == null
    error_message = "Defaults: no action group (the workbook itself is tested in modules/monitoring)."
  }
}

run "usage_pipeline_off_creates_nothing" {
  command = plan

  assert {
    condition     = length(module.usage_pipeline) == 0 && output.usage_event_hub_id == null && length(data.azurerm_subnet.functions) == 0
    error_message = "Off (the lab's default): no Event Hubs, no function, no ledger table, no lookups of their network."
  }
}

run "usage_pipeline_on" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  assert {
    condition = (
      length(module.usage_pipeline) == 1 &&
      data.azurerm_subnet.functions[0].name == "snet-func" &&
      data.azurerm_private_dns_zone.event_hubs[0].name == "privatelink.servicebus.windows.net" &&
      data.azurerm_application_security_group.event_hubs[0].name == "asg-aiplz-evh-pe-dev-eus2" &&
      output.usage_table_name == "AiplzUsage_CL"
    )
    error_message = "With the usage pipeline (ADR-051): its module, fed with the network stack's snet-pe, snet-func, Event Hubs zone and ASG, found by name."
  }
}

run "action_group_on_request" {
  command = plan

  variables {
    environment          = "prod"
    action_group_enabled = true
  }

  assert {
    condition     = local.action_group == { name = "ag-aiplz-prod-eus2", short_name = "aiplzprod" } && module.monitoring.application_insights_name == "appi-aiplz-prod-eus2"
    error_message = "action_group_enabled creates ag-aiplz-prod-eus2."
  }
}
