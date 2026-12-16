# Same file in every root of this repository: the naming contract (aiplz-platform modules/naming, ADR-020) lets each
# root find what other stacks and repositories own by name, without reading their state (no terraform_remote_state).
# Offline checks redirect the git source to the sibling folder (make offline, git-ignored zz_offline_override.tf).
module "naming" {
  source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0"

  subscription_id = var.subscription_id
  environment     = var.environment
  location        = var.location
  suffix          = var.name_suffix
}

locals {
  names = module.naming.platform

  # tflint-ignore: terraform_unused_declarations # a root without taggable resources leaves it unused
  tags = merge(var.extra_tags, {
    workload            = "aiplz"
    env                 = var.environment
    owner               = "grp-aiplz-gateway-operators"
    repo                = "aiplz-gateway-config"
    managed_by          = "terraform"
    data_classification = "synthetic"
    cost_center         = "ai-gateway-lab"
  })
}
