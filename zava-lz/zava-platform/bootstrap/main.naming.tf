module "naming_state" {
  source   = "../modules/naming"
  for_each = local.state_layers

  workload    = "tfstate-${each.key}"
  location    = var.location
  unique_seed = var.subscription_ids.platform
}

# Storage account names use a shorter workload code to stay within 24 characters (sttf<layer><region><sfx>).
module "naming_state_account" {
  source   = "../modules/naming"
  for_each = local.state_layers

  workload    = "tf${each.key}"
  location    = var.location
  unique_seed = var.subscription_ids.platform
}

module "naming_identity" {
  source   = "../modules/naming"
  for_each = local.identities

  workload    = "${each.value.layer}-${each.value.role}"
  environment = each.value.environment
  location    = var.location
}

module "naming_devops" {
  source = "../modules/naming"

  workload = "devops"
  location = var.location
}

# The pool's own resource group (platform ADR-0126): rg-devops-pool-eus2-001.
module "naming_devops_pool" {
  source = "../modules/naming"

  workload = "devops-pool"
  location = var.location
}

module "tags_state" {
  source = "../modules/tags"

  owner               = "Platform-Owners"
  cost_center         = "platform"
  environment         = "shared"
  application         = "bootstrap"
  data_classification = "Confidential" # Terraform state can contain sensitive values
  criticality         = "Tier0"
  managed_by          = "zava-platform/bootstrap"
}

module "tags_devops" {
  source = "../modules/tags"

  owner               = "Platform-Owners"
  cost_center         = "platform"
  environment         = "shared"
  application         = "devops"
  data_classification = "Internal"
  criticality         = "Tier0"
  managed_by          = "zava-platform/bootstrap"
}
