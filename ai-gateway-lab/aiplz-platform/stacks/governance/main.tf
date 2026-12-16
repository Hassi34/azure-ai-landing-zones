# =============================================================================
# stacks/governance (shared, state shared/governance.tfstate): subscription guardrails (ADR-036) and the budget
# (ADR-021). Runs before the environment stacks; lab-down never touches it.
# =============================================================================

module "naming" {
  source = "../../modules/naming"

  subscription_id = var.subscription_id
  location        = var.location
  suffix          = var.name_suffix
}

# The AI services resource group of each environment: the only place for model deployments (ADR-036, ADR-050).
module "naming_environment" {
  source   = "../../modules/naming"
  for_each = toset(["dev", "prod"])

  subscription_id = var.subscription_id
  environment     = each.key
  location        = var.location
  suffix          = var.name_suffix
}

locals {
  allowed_locations              = length(var.allowed_locations) > 0 ? var.allowed_locations : [var.location]
  platform_ai_resource_group_ids = [for env in ["dev", "prod"] : "/subscriptions/${var.subscription_id}/resourceGroups/${module.naming_environment[env].platform.resource_groups.ai_services}"]
}

module "governance" {
  source = "../../modules/governance"

  subscription_id                = var.subscription_id
  allowed_locations              = local.allowed_locations
  policy_enforcement             = var.policy_enforcement
  platform_ai_resource_group_ids = local.platform_ai_resource_group_ids

  budget = {
    name                = module.naming.shared.governance_budget
    amount              = var.budget_amount
    actual_thresholds   = var.budget_actual_thresholds
    forecast_thresholds = var.budget_forecast_thresholds
    contact_roles       = ["Owner"]
  }
}
