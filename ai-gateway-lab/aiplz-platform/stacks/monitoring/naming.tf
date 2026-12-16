# =============================================================================
# IDENTICAL in every environment-scoped stack: names from the naming contract (ADR-020, ADR-032) and the standard
# tags (brief §4). Stacks find each other's resources by these names, never through remote state.
# =============================================================================

module "naming" {
  source = "../../modules/naming"

  subscription_id = var.subscription_id
  environment     = var.environment
  location        = var.location
  suffix          = var.name_suffix
}

locals {
  names = module.naming.platform

  # extra_tags come first so the lab's required tags always win (the same rule in all three repositories).
  # tflint-ignore: terraform_unused_declarations # the identity stack creates nothing taggable in Azure
  tags = merge(var.extra_tags, {
    workload            = "aiplz"
    env                 = var.environment
    owner               = "grp-aiplz-platform-engineers"
    repo                = "aiplz-platform"
    managed_by          = "terraform"
    data_classification = "synthetic"
    cost_center         = "ai-gateway-lab"
  })
}
