output "event_hub_id" {
  description = "Resource ID of the aiplz-usage event hub (scope of the gateway identity's Azure Event Hubs Data Sender role)."
  value       = azurerm_eventhub.usage.id
}

output "event_hub_name" {
  description = "Name of the event hub the gateway's logger writes to."
  value       = azurerm_eventhub.usage.name
}

output "namespace_name" {
  description = "Name of the Event Hubs namespace."
  value       = azurerm_eventhub_namespace.this.name
}

output "namespace_host" {
  description = "<namespace>.servicebus.windows.net: the logger's endpoint and the function's fullyQualifiedNamespace (resolves to the private endpoint inside the hub)."
  value       = local.namespace_host
}

output "function_app_name" {
  description = "Name of the usage ledger function app (scripts/deploy_usage_ledger.py deploys its code)."
  value       = azurerm_function_app_flex_consumption.ledger.name
}

output "identity_principal_id" {
  description = "Object ID of the function's user-assigned identity."
  value       = azurerm_user_assigned_identity.ledger.principal_id
}

output "table_name" {
  description = "The ledger table in the central workspace."
  value       = azurerm_log_analytics_workspace_table_custom_log.usage.name
}

output "data_collection_rule_immutable_id" {
  description = "Immutable ID of the DCR the function writes through."
  value       = azurerm_monitor_data_collection_rule.usage.immutable_id
}

output "logs_ingestion_endpoint" {
  description = "The DCE's Logs Ingestion API endpoint."
  value       = azurerm_monitor_data_collection_endpoint.usage.logs_ingestion_endpoint
}

output "columns" {
  description = "The ledger's columns (name and type), from functions/usage-ledger/usage_schema.json."
  value       = [for c in local.columns : { name = c.name, type = c.type }]
}
