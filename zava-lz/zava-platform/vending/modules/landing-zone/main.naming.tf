# Names (platform ADR-0020, ADR-0058, ADR-0081, ADR-0252). Shapes follow bootstrap/ so landing zones and
# platform layers look alike: rg-tfstate-<x>, sttf<x>…, id-<x>-<role>-<env>, sc-<x>-<env>-<role>.

module "naming_state" {
  source = "../../../modules/naming"

  workload    = "tfstate-${local.workload}"
  environment = local.subscription_naming_env
  location    = var.location
}

# Storage account names use the shorter "tf<workload>" to stay within 24 characters.
module "naming_state_account" {
  source = "../../../modules/naming"

  workload    = "tf${local.workload}"
  environment = local.subscription_naming_env
  location    = var.location
  unique_seed = local.subscription_id
}

# Workload resource group, spoke VNet and route table: rg-/vnet-/rt-<workload>-<env>-<region>-001.
module "naming_env" {
  source   = "../../../modules/naming"
  for_each = local.envs

  workload    = local.workload
  environment = each.key
  location    = var.location
}

# Spoke resource group: rg-<workload>-network-<env>-<region>-001.
module "naming_network" {
  source   = "../../../modules/naming"
  for_each = local.spokes

  workload    = "${local.workload}-network"
  environment = each.key
  location    = var.location
}

module "naming_identity" {
  source   = "../../../modules/naming"
  for_each = local.identities

  workload    = "${local.workload}-${each.value.role}"
  environment = each.value.environment
  location    = var.location
}

# Mandatory healthcare tags (platform ADR-0021). Subscription-level resources carry the subscription's
# environment ("shared" for the portal); per-environment resources carry their own.
module "tags_subscription" {
  source = "../../../modules/tags"

  owner               = local.lz.tags.owner
  cost_center         = local.lz.tags.cost_center
  environment         = local.subscription_tag_env
  application         = local.lz.tags.application
  data_classification = local.lz.tags.data_classification
  criticality         = local.lz.tags.criticality
  managed_by          = var.managed_by
}

module "tags_env" {
  source   = "../../../modules/tags"
  for_each = local.envs

  owner               = local.lz.tags.owner
  cost_center         = local.lz.tags.cost_center
  environment         = each.key
  application         = local.lz.tags.application
  data_classification = local.lz.tags.data_classification
  criticality         = coalesce(each.value.criticality, local.lz.tags.criticality)
  managed_by          = var.managed_by
}
