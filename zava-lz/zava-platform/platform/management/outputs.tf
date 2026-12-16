output "log_analytics_workspace_id" {
  description = "Central workspace resource ID (consumers look it up by name: platform ADR-0080)."
  value       = module.management.resource_id
}

output "log_analytics_workspace_name" {
  description = "Central workspace name."
  value       = local.names.log_analytics_workspace_name
}

output "action_group_id" {
  description = "Platform action group."
  value       = azurerm_monitor_action_group.platform.id
}

output "data_collection_rule_ids" {
  description = "AMA data collection rules referenced by the ALZ policies."
  value       = module.management.data_collection_rule_ids
}

output "budget_id" {
  description = "sub-platform budget."
  value       = azurerm_consumption_budget_subscription.platform.id
}
