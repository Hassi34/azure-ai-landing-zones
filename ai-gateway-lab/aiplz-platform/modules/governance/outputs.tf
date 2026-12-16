output "policy_assignment_ids" {
  description = "Assignment name => resource ID."
  value       = { for k, a in azurerm_subscription_policy_assignment.this : k => a.id }
}

output "budget_id" {
  description = "Resource ID of the subscription budget."
  value       = azurerm_consumption_budget_subscription.this.id
}

output "custom_policy_definition_ids" {
  description = "Custom policy definitions (where no built-in fits exactly): name => resource ID."
  value       = { (azurerm_policy_definition.foundry_only_outside_platform.name) = azurerm_policy_definition.foundry_only_outside_platform.id }
}
