output "management_groups" {
  description = "Management group IDs of this environment's tree by logical key."
  value       = local.management_groups
}

output "architecture_management_group_ids" {
  description = "IDs in the architecture file the alz provider reads (must equal management_groups)."
  value       = local.architecture_ids
}

output "subscription_placement" {
  description = "Platform subscriptions placed by this root."
  value       = local.subscription_placement
}

output "policy_assignments_to_modify" {
  description = "Enforcement, parameter and override changes applied to library assignments."
  value       = local.policy_assignments_to_modify
}

output "policy_default_values" {
  description = "ALZ default values (JSON-encoded) pointing at the management and connectivity resources."
  value       = local.policy_default_values
}

output "landing_zone_owner_role_definition_id" {
  description = "Role definition granted to vending's apply identity."
  value       = azurerm_role_definition.landing_zone_owner.role_definition_resource_id
}

output "policy_assignment_identity_ids" {
  description = "Principal IDs of policy assignment identities, keyed <management group>/<assignment>."
  value       = module.alz.policy_assignment_identity_ids
}

output "policy_parameter_mods" {
  description = "Zava parameter changes per management group and assignment (JSON-encoded values)."
  value       = local.policy_parameter_mods
}

output "policy_override_mods" {
  description = "Zava policy assignment overrides per management group and assignment."
  value       = local.policy_override_mods
}
