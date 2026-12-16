# Management groups, ALZ policy (definitions, initiatives, assignments, DINE role assignments), ALZ
# custom roles and subscription placement — avm-ptn-alz with the ALZ Library and ./lib overrides
# (platform ADR-0027, ADR-0028, ADR-0029, ADR-0201).
module "alz" {
  source  = "Azure/avm-ptn-alz/azurerm"
  version = "0.22.0"

  architecture_name                   = local.architecture_name
  parent_resource_id                  = local.tenant_id
  location                            = var.location
  policy_default_values               = local.policy_default_values
  policy_assignments_to_modify        = local.policy_assignments_to_modify
  subscription_placement              = local.subscription_placement
  management_group_hierarchy_settings = local.hierarchy_settings

  # Unique role assignment names per scope (recommended by the module for new deployments).
  role_assignment_name_use_random_uuid = true

  enable_telemetry = var.enable_telemetry
}
