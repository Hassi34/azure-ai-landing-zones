# modules/usage-pipeline: the optional per-request usage ledger (ADR-051), private and keyless (mocked, plan only).
#   terraform init -backend=false && terraform test

# Resource IDs the provider parses while planning the resources that reference them.
mock_provider "azurerm" {
  override_during = plan

  mock_resource "azurerm_eventhub_namespace" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde" }
  }
  mock_resource "azurerm_eventhub" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde/eventhubs/aiplz-usage" }
  }
  mock_resource "azurerm_private_endpoint" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Network/privateEndpoints/pe-evhns-aiplz-dev" }
  }
  mock_resource "azurerm_monitor_data_collection_endpoint" {
    defaults = {
      id                      = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/dataCollectionEndpoints/dce-aiplz-usage-dev-eus2"
      logs_ingestion_endpoint = "https://dce-aiplz-usage-dev-eus2-abcd.eastus2-1.ingest.monitor.azure.com"
    }
  }
  mock_resource "azurerm_monitor_data_collection_rule" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/dataCollectionRules/dcr-aiplz-usage-dev-eus2"
      immutable_id = "dcr-00000000000000000000000000000000"
    }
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
}

variables {
  names = {
    event_hubs_namespace     = "evhns-aiplz-dev-eus2-abcde"
    event_hub                = "aiplz-usage"
    consumer_group           = "usage-ledger"
    private_endpoint         = "pe-evhns-aiplz-dev"
    identity                 = "id-aiplz-usage-dev-eus2"
    storage_account          = "staiplzfndevabcde"
    deployment_container     = "usage-ledger-package"
    service_plan             = "asp-aiplz-usage-dev-eus2"
    function_app             = "func-aiplz-usage-dev-eus2-abcde"
    data_collection_endpoint = "dce-aiplz-usage-dev-eus2"
    data_collection_rule     = "dcr-aiplz-usage-dev-eus2"
    table                    = "AiplzUsage_CL"
    stream                   = "Custom-AiplzUsage"
  }
  resource_group_name        = "rg-aiplz-mon-dev-eus2"
  location                   = "eastus2"
  log_analytics_workspace_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
  application_insights = {
    id                = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/components/appi-aiplz-dev-eus2"
    connection_string = "InstrumentationKey=00000000-0000-0000-0000-000000000000"
  }
  private_endpoint = {
    subnet_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
    private_dns_zone_id           = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.servicebus.windows.net"
    application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-evh-pe-dev-eus2"
  }
  functions_subnet_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-func"
}

run "event_hub_is_private_and_keyless" {
  command = plan

  assert {
    condition = (
      azurerm_eventhub_namespace.this.sku == "Standard" && azurerm_eventhub_namespace.this.capacity == 1 &&
      azurerm_eventhub_namespace.this.local_authentication_enabled == false &&
      azurerm_eventhub_namespace.this.public_network_access_enabled == false &&
      azurerm_eventhub_namespace.this.minimum_tls_version == "1.2"
    )
    error_message = "Standard, one throughput unit, Entra only, no public network access (ADR-051)."
  }
  assert {
    condition = (
      azurerm_eventhub.usage.name == "aiplz-usage" && azurerm_eventhub.usage.partition_count == 2 &&
      azurerm_eventhub.usage.message_retention == 7 && azurerm_eventhub_consumer_group.ledger.name == "usage-ledger"
    )
    error_message = "Event hub aiplz-usage: 2 partitions, 7 days, the function's own consumer group."
  }
  assert {
    condition = (
      azurerm_private_endpoint.event_hubs.private_service_connection[0].subresource_names == tolist(["namespace"]) &&
      azurerm_private_endpoint.event_hubs.subnet_id == var.private_endpoint.subnet_id &&
      azurerm_private_endpoint_application_security_group_association.event_hubs.application_security_group_id == var.private_endpoint.application_security_group_id
    )
    error_message = "The namespace is reached through its private endpoint (group namespace) in snet-pe, joined to its ASG."
  }
}

run "the_ledger_table_and_its_stream_follow_the_schema" {
  command = plan

  assert {
    condition = (
      azurerm_log_analytics_workspace_table_custom_log.usage.name == "AiplzUsage_CL" &&
      azurerm_log_analytics_workspace_table_custom_log.usage.retention_in_days == 365 &&
      azurerm_log_analytics_workspace_table_custom_log.usage.total_retention_in_days == 365 &&
      azurerm_log_analytics_workspace_table_custom_log.usage.plan == "Analytics"
    )
    error_message = "AiplzUsage_CL in the central workspace, 365 days interactive."
  }
  assert {
    condition = (
      [for c in azurerm_log_analytics_workspace_table_custom_log.usage.column : c.name] == [for c in jsondecode(file("${path.module}/../../functions/usage-ledger/usage_schema.json")).columns : c.name] &&
      [for c in one(azurerm_monitor_data_collection_rule.usage.stream_declaration).column : c.name] == [for c in azurerm_log_analytics_workspace_table_custom_log.usage.column : c.name] &&
      contains([for c in azurerm_log_analytics_workspace_table_custom_log.usage.column : c.name], "TimeGenerated")
    )
    error_message = "Table and DCR stream carry exactly the schema's columns (functions/usage-ledger/usage_schema.json)."
  }
  assert {
    condition = alltrue([for c in azurerm_log_analytics_workspace_table_custom_log.usage.column :
      !can(regex("(?i)(content|message|prompt$|completion$|text|body|value)", c.name))
    ])
    error_message = "No column can hold message text or a personal data value."
  }
  assert {
    condition = (
      azurerm_monitor_data_collection_rule.usage.data_flow[0].output_stream == "Custom-AiplzUsage_CL" &&
      azurerm_monitor_data_collection_rule.usage.data_flow[0].streams == tolist(["Custom-AiplzUsage"]) &&
      azurerm_monitor_data_collection_rule.usage.destinations[0].log_analytics[0].workspace_resource_id == var.log_analytics_workspace_id
    )
    error_message = "The DCR sends Custom-AiplzUsage to AiplzUsage_CL in the central workspace."
  }
}

run "the_function_is_keyless_and_private" {
  command = plan

  assert {
    condition = (
      azurerm_function_app_flex_consumption.ledger.runtime_name == "python" &&
      azurerm_function_app_flex_consumption.ledger.virtual_network_subnet_id == var.functions_subnet_id &&
      azurerm_function_app_flex_consumption.ledger.storage_authentication_type == "UserAssignedIdentity" &&
      azurerm_function_app_flex_consumption.ledger.webdeploy_publish_basic_authentication_enabled == false &&
      azurerm_function_app_flex_consumption.ledger.site_config[0].ip_restriction_default_action == "Deny" &&
      azurerm_service_plan.ledger.sku_name == "FC1"
    )
    error_message = "Flex Consumption, VNet-integrated through snet-func, keyless storage, no basic publishing credentials, the site admits nobody."
  }
  assert {
    condition = (
      azurerm_function_app_flex_consumption.ledger.app_settings["UsageEventHub__fullyQualifiedNamespace"] == "evhns-aiplz-dev-eus2-abcde.servicebus.windows.net" &&
      azurerm_function_app_flex_consumption.ledger.app_settings["UsageEventHub__credential"] == "managedidentity" &&
      azurerm_function_app_flex_consumption.ledger.app_settings["AzureWebJobsStorage__credential"] == "managedidentity" &&
      azurerm_function_app_flex_consumption.ledger.app_settings["USAGE_STREAM"] == "Custom-AiplzUsage" &&
      !anytrue([for k, v in azurerm_function_app_flex_consumption.ledger.app_settings : can(regex("(?i)(connectionstring|accountkey|sharedaccess)", "${k}=${v}"))])
    )
    error_message = "Every connection is identity-based: no connection string or key in the settings."
  }
  assert {
    condition = (
      azurerm_storage_account.ledger.shared_access_key_enabled == false &&
      azurerm_storage_account.ledger.network_rules[0].default_action == "Deny" &&
      azurerm_storage_account.ledger.network_rules[0].virtual_network_subnet_ids == toset([var.functions_subnet_id])
    )
    error_message = "The function's storage is keyless and admits snet-func only (plus trusted services)."
  }
  assert {
    condition = (
      azurerm_role_assignment.ledger["event_hubs_receiver"].role_definition_name == "Azure Event Hubs Data Receiver" &&
      azurerm_role_assignment.ledger["storage_owner"].role_definition_name == "Storage Blob Data Owner" &&
      azurerm_role_assignment.ledger["dcr_publisher"].role_definition_name == "Monitoring Metrics Publisher" &&
      azurerm_role_assignment.ledger["appi_publisher"].scope == var.application_insights.id
    )
    error_message = "The function's identity: Data Receiver on the event hub, Blob Data Owner on its storage, Monitoring Metrics Publisher on the DCR and App Insights."
  }
}

run "retention_beyond_standard" {
  command = plan

  variables {
    event_retention_days = 30
  }

  expect_failures = [var.event_retention_days]
}

run "zone_must_be_service_bus" {
  command = plan

  variables {
    private_endpoint = {
      subnet_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
      private_dns_zone_id           = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.azure-api.net"
      application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-evh-pe-dev-eus2"
    }
  }

  expect_failures = [var.private_endpoint]
}
