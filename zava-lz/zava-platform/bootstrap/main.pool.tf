# Shared Managed DevOps Pool (platform ADR-0011, ADR-0066, ADR-0094, ADR-0095).
# Phase 1: Microsoft-provided networking (no subnet). Phase 2 sets subnet_id to the DevOps spoke.
#
# Where (platform ADR-0126): the DevOps spoke (main.network.tf) stays in rg-devops-eus2-001 in sub-platform; the pool,
# its Dev Center and project live in rg-devops-pool-eus2-001 in the subscription var.managed_devops_pool.subscription
# names (sub-canary while sub-platform is a free trial without Managed DevOps Pools quota).

resource "azurerm_resource_group" "devops" {
  name     = module.naming_devops.names.resource_group
  location = var.location
  tags     = module.tags_devops.tags
}

resource "azurerm_resource_group" "devops_pool" {
  provider = azurerm.pool

  name     = module.naming_devops_pool.names.resource_group
  location = var.location
  tags     = module.tags_devops.tags
}

resource "azapi_resource_action" "register_provider" {
  provider = azapi.pool
  for_each = toset(["Microsoft.DevCenter", "Microsoft.DevOpsInfrastructure"])

  type        = "Microsoft.Resources/providers@2021-04-01"
  resource_id = "/subscriptions/${local.pool_subscription_id}/providers/${each.key}"
  action      = "register"
  method      = "POST"
}

resource "azurerm_dev_center" "this" {
  provider = azurerm.pool

  name                = module.naming_devops.names.dev_center
  resource_group_name = azurerm_resource_group.devops_pool.name
  location            = var.location
  tags                = module.tags_devops.tags

  depends_on = [azapi_resource_action.register_provider]
}

resource "azurerm_dev_center_project" "this" {
  provider = azurerm.pool

  name                = module.naming_devops.names.dev_center_project
  resource_group_name = azurerm_resource_group.devops_pool.name
  location            = var.location
  dev_center_id       = azurerm_dev_center.this.id
  tags                = module.tags_devops.tags
}

module "managed_devops_pool" {
  source  = "Azure/avm-res-devopsinfrastructure-pool/azurerm"
  version = "0.3.2"

  # A module with a providers map inherits nothing implicitly: every provider it needs is listed.
  providers = {
    azapi   = azapi.pool
    azurerm = azurerm.pool
    modtm   = modtm
    random  = random
  }

  name                           = module.naming_devops.names.managed_devops_pool
  location                       = var.location
  resource_group_name            = azurerm_resource_group.devops_pool.name
  dev_center_project_resource_id = azurerm_dev_center_project.this.id

  version_control_system_organization_name = var.azure_devops_organization_name
  version_control_system_project_names     = [azuredevops_project.this.name]

  fabric_profile_sku_name = var.managed_devops_pool.sku_name
  fabric_profile_images = [{
    well_known_image_name = var.managed_devops_pool.image
    aliases               = [var.managed_devops_pool.image]
  }]
  maximum_concurrency                       = var.managed_devops_pool.maximum_concurrency
  agent_profile_resource_prediction_profile = "Off" # no standby agents

  subnet_id = null # phase 1

  tags             = module.tags_devops.tags
  enable_telemetry = var.enable_telemetry

  depends_on = [azapi_resource_action.register_provider]
}
