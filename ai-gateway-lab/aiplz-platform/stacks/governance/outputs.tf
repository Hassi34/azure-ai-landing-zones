output "policy_assignment_ids" {
  description = "Assignment name => resource ID."
  value       = module.governance.policy_assignment_ids
}

output "budget_id" {
  description = "Resource ID of the subscription budget."
  value       = module.governance.budget_id
}
