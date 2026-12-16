output "budget_id" {
  description = "Resource ID of the budget."
  value       = azapi_resource.budget.id
}

output "anomaly_alert_id" {
  description = "Resource ID of the cost anomaly alert, or null when it is disabled."
  value       = try(azapi_resource.anomaly_alert[0].id, null)
}

output "notification_keys" {
  description = "Budget notification keys, e.g. actual_GreaterThanOrEqualTo_80_Percent."
  value       = keys(local.notifications)
}
