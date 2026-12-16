# Same in every stack: the naming contract (modules/naming) lets each stack
# find what other stacks own by name, without reading their state.
# Zava: CAF names from the shared naming module and the healthcare tag set
# from the shared tags module (platform ADR-0020, ADR-0021; ai-platform ADR-0100).
module "naming" {
  source = "../../modules/naming"

  workload               = var.workload
  environment            = var.environment
  location               = var.location
  subscription_id        = var.subscription_id
  instance               = var.naming.instance
  unique_seed            = var.naming.unique_seed
  name_overrides         = var.naming.name_overrides
  foundry_instance_names = local.foundry_instance_names
}

module "tags" {
  source = "../../../../zava-platform/modules/tags"

  owner               = var.tagging.owner
  cost_center         = var.tagging.cost_center
  environment         = var.environment
  application         = var.tagging.application
  data_classification = var.tagging.data_classification
  criticality         = coalesce(var.tagging.criticality, var.environment == "prod" ? "Tier1" : "Tier2")
  compliance_scope    = var.tagging.compliance_scope
  managed_by          = "zava-ai-platform/gateway/stacks/${local.stack}"

  # Azure tag names are case-insensitive: extra tags can't repeat (or override) a mandatory one.
  additional_tags = {
    for k, v in var.tags : k => v if !contains(["owner", "costcenter", "environment", "application", "dataclassification", "criticality", "compliancescope", "managedby"], lower(k))
  }
}

locals {
  names = module.naming.names
  # tflint-ignore: terraform_unused_declarations # APIM-child-only stacks create no taggable resources
  tags = module.tags.tags
}
