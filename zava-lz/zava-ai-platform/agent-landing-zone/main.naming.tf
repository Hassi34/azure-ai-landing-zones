# Names and tags (platform ADR-0020, ADR-0021, ADR-0058). The shared modules are referenced by relative
# path while all repositories live side by side; once zava-platform is a git repository this becomes
# git::https://dev.azure.com/<org>/zava/_git/zava-platform//modules/<name>?ref=modules/<name>/vX.Y.Z
# (platform ADR-0089, ADR-0090; ai-platform ADR-0150).

data "azapi_client_config" "current" {}

module "naming" {
  source = "../../zava-platform/modules/naming"

  workload    = var.workload
  environment = var.environment
  location    = var.location
  unique_seed = data.azapi_client_config.current.subscription_id
}

# Storage account names are compacted (no hyphens), so the two accounts get their own workload codes.
module "naming_agent_storage" {
  source = "../../zava-platform/modules/naming"

  workload    = "${var.workload}agent"
  environment = var.environment
  location    = var.location
  unique_seed = data.azapi_client_config.current.subscription_id
}

module "naming_documents_storage" {
  source = "../../zava-platform/modules/naming"

  workload    = "${var.workload}docs"
  environment = var.environment
  location    = var.location
  unique_seed = data.azapi_client_config.current.subscription_id
}

module "tags" {
  source = "../../zava-platform/modules/tags"

  owner               = var.tags.owner
  cost_center         = var.tags.cost_center
  environment         = var.environment
  application         = coalesce(var.tags.application, var.workload)
  data_classification = var.tags.data_classification
  criticality         = var.tags.criticality
  compliance_scope    = var.tags.compliance_scope
  managed_by          = coalesce(var.tags.managed_by, "zava-${var.workload}/infra")
  additional_tags     = var.tags.additional_tags
}

locals {
  subscription_id = data.azapi_client_config.current.subscription_id
  tenant_id       = data.azapi_client_config.current.tenant_id
  tags            = module.tags.tags

  region = module.naming.region_code
  suffix = module.naming.suffix

  # <workload>-<env>-<region>-001, e.g. ska-dev-eus2-001
  base = trimprefix(module.naming.names.resource_group, "rg-")
  # <workload>-<env>-<region>-<suffix> for globally unique names, e.g. ska-dev-eus2-1a2b
  unique = "${var.workload}-${var.environment}-${local.region}-${local.suffix}"
  # lower-case alphanumerics only (container registry)
  compact = "${var.workload}${var.environment}${local.region}"

  # CAF abbreviations; where CAF has none, the Zava abbreviation is marked (candidates for the shared
  # naming module — listed in the README).
  names = {
    resource_group             = coalesce(var.resource_group.name, module.naming.names.resource_group)
    foundry_account            = "aif-${local.unique}"
    search                     = "srch-${local.unique}"
    cosmos                     = "cosmos-${local.unique}"
    agent_storage              = module.naming_agent_storage.storage_account
    documents_storage          = module.naming_documents_storage.storage_account
    key_vault                  = module.naming.key_vault
    container_registry         = "cr${local.compact}${local.suffix}"
    acr_agent_pool             = "pool-${var.environment}-${local.region}" # max 20 characters
    app_configuration          = "appcs-${local.unique}"
    application_insights       = "appi-${local.base}"
    container_apps_environment = "cae-${local.base}"
    durable_task_scheduler     = "dts-${local.unique}" # Zava abbreviation
    postgresql                 = "psql-${local.unique}"
    bing                       = "bing-${local.base}" # Zava abbreviation
    workload_identity          = module.naming.names.user_assigned_identity
    capability_host            = "caph-agents" # Zava abbreviation
  }

  # proj-<workload>-<project>-<env>-<region>-001, e.g. proj-ska-main-dev-eus2-001
  project_names = {
    for key, _ in var.foundry_projects : key => "proj-${var.workload}-${key}-${var.environment}-${local.region}-001"
  }

  # snet-<workload>-<env>-<region>-001-<purpose>; the subnet-baseline module derives nsg-… from it.
  subnet_names = {
    for purpose in ["agent", "pe", "aca", "acr"] : purpose => "${module.naming.names.subnet}-${purpose}"
  }
}
