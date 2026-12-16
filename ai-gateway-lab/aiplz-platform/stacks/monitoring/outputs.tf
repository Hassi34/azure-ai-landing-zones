output "log_analytics_workspace_id" {
  description = "Resource ID of log-aiplz-<env>-eus2."
  value       = module.monitoring.log_analytics_workspace_id
}

output "application_insights_id" {
  description = "Resource ID of appi-aiplz-<env>-eus2."
  value       = module.monitoring.application_insights_id
}

output "application_insights_name" {
  description = "Name of App Insights (gateway-config and the agent look it up by this name)."
  value       = module.monitoring.application_insights_name
}

output "showback_workbook_id" {
  description = "Resource ID of the showback workbook, or null."
  value       = module.monitoring.showback_workbook_id
}

output "usage_event_hub_id" {
  description = "Resource ID of the aiplz-usage event hub (null when usage_pipeline_enabled is false); the gateway stack finds it by name."
  value       = one(module.usage_pipeline[*].event_hub_id)
}

output "usage_function_app_name" {
  description = "Name of the usage ledger function (null when usage_pipeline_enabled is false); the platform CD deploys its code."
  value       = one(module.usage_pipeline[*].function_app_name)
}

output "usage_table_name" {
  description = "The ledger table in the workspace (null when usage_pipeline_enabled is false)."
  value       = one(module.usage_pipeline[*].table_name)
}
