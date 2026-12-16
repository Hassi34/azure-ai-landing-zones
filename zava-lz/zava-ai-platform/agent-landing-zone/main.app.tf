# Application runtime: private ACR (+ ACR Tasks agent pool), App Configuration, Key Vault
# (ai-platform ADR-0018, ADR-0025, ADR-0156, ADR-0161).

module "key_vault" {
  source  = "Azure/avm-res-keyvault-vault/azurerm"
  version = "0.13.1"

  name      = local.names.key_vault
  location  = var.location
  parent_id = local.resource_group_id
  tenant_id = local.tenant_id

  sku_name                       = "standard"
  legacy_access_policies_enabled = false # Azure RBAC only
  public_network_access_enabled  = false
  purge_protection_enabled       = var.key_vault.purge_protection_enabled
  soft_delete_retention_days     = var.key_vault.soft_delete_retention_days

  network_acls = {
    bypass         = "AzureServices"
    default_action = "Deny"
  }

  private_endpoints = {
    vault = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.key_vault}-vault"
      network_interface_name          = "nic-pep-${local.names.key_vault}-vault"
      private_service_connection_name = "psc-${local.names.key_vault}-vault"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

module "container_registry" {
  source  = "Azure/avm-res-containerregistry-registry/azurerm"
  version = "0.9.0"

  name                = local.names.container_registry
  location            = var.location
  resource_group_name = local.resource_group_name

  sku                           = "Premium" # cheapest tier with private endpoints and agent pools
  admin_enabled                 = false
  anonymous_pull_enabled        = false
  public_network_access_enabled = false
  network_rule_bypass_option    = "AzureServices"
  export_policy_enabled         = false
  data_endpoint_enabled         = false
  zone_redundancy_enabled       = false
  retention_policy_in_days      = 7

  private_endpoints = {
    registry = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.container_registry}-registry"
      network_interface_name          = "nic-pep-${local.names.container_registry}-registry"
      private_service_connection_name = "psc-${local.names.container_registry}-registry"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

# Dedicated ACR Tasks pool inside the spoke: images are built without public build agents. Created at
# `instance_count` (default 0, no cost); the build pipeline scales it, Terraform ignores the count afterwards.
resource "azapi_resource" "acr_agent_pool" {
  count = var.acr_tasks_agent_pool.enabled ? 1 : 0

  type      = "Microsoft.ContainerRegistry/registries/agentPools@2025-03-01-preview"
  name      = local.names.acr_agent_pool
  parent_id = module.container_registry.resource_id
  location  = var.location
  tags      = local.tags

  body = {
    properties = {
      count                          = var.acr_tasks_agent_pool.instance_count
      tier                           = var.acr_tasks_agent_pool.tier
      os                             = "Linux"
      virtualNetworkSubnetResourceId = local.subnet_ids["acr"]
    }
  }

  lifecycle {
    ignore_changes = [body.properties.count]
  }
}

module "app_configuration" {
  source  = "Azure/avm-res-appconfiguration-configurationstore/azure"
  version = "0.5.1"

  name                       = local.names.app_configuration
  location                   = var.location
  resource_group_resource_id = local.resource_group_id

  sku                           = var.app_configuration_sku
  local_auth_enabled            = false
  public_network_access_enabled = false
  # Purge protection needs Standard or Premium.
  purge_protection_enabled   = var.app_configuration_sku != "developer"
  soft_delete_retention_days = 7

  private_endpoints = {
    configurationStores = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.app_configuration}-configurationStores"
      network_interface_name          = "nic-pep-${local.names.app_configuration}-configurationStores"
      private_service_connection_name = "psc-${local.names.app_configuration}-configurationStores"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}
