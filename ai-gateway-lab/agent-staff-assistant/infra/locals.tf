# The naming contract (aiplz-platform modules/naming, ADR-020): every name this root uses or looks up is computed,
# never read from another stack's state (no terraform_remote_state). Offline checks redirect the git source to the
# sibling folder (make offline writes the git-ignored zz_offline_override.tf).
module "naming" {
  source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0"

  subscription_id = var.subscription_id
  environment     = var.environment
  location        = var.location
  suffix          = var.name_suffix
  workload_code   = local.workload_code
  agent_codes     = [for a in values(local.agents) : a.code]
}

locals {
  names       = module.naming.landing_zone
  agent_names = module.naming.agents # by agent code
  platform    = module.naming.platform

  gateway_url      = "https://${local.platform.apim_host}"
  gateway_audience = local.platform.gateway_audience
  # The Foundry account's custom subdomain is its name (aiplz-platform modules/foundry: custom_subdomain_name).
  foundry_host = "${local.platform.foundry_account}.cognitiveservices.azure.com"

  tags = merge(var.extra_tags, {
    workload            = local.names.workload
    env                 = var.environment
    owner               = local.owner_group
    repo                = "agent-staff-assistant"
    managed_by          = "terraform"
    data_classification = "synthetic"
    cost_center         = "ai-gateway-lab"
  })
}
