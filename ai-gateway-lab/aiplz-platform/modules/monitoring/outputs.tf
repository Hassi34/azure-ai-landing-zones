output "log_analytics_workspace_id" {
  description = "Resource ID of the Log Analytics workspace."
  value       = azurerm_log_analytics_workspace.this.id
}

output "log_analytics_workspace_name" {
  description = "Name of the Log Analytics workspace."
  value       = azurerm_log_analytics_workspace.this.name
}

output "application_insights_id" {
  description = "Resource ID of App Insights (the gateway's logger target)."
  value       = azurerm_application_insights.this.id
}

output "application_insights_name" {
  description = "Name of App Insights."
  value       = azurerm_application_insights.this.name
}

output "application_insights_connection_string" {
  description = "Connection string of App Insights: an identifier, not a credential (local auth is off), but kept sensitive as azurerm marks it."
  value       = azurerm_application_insights.this.connection_string
  sensitive   = true
}

output "action_group_id" {
  description = "Resource ID of the action group, or null."
  value       = one(azurerm_monitor_action_group.this[*].id)
}

output "showback_workbook_id" {
  description = "Resource ID of the showback workbook, or null."
  value       = one(azurerm_application_insights_workbook.showback[*].id)
}
