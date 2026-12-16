# Agent Service BYO stores and the retrieval stack (ai-platform ADR-0018, ADR-0033, ADR-0156, ADR-0160).
# All: public network access off, local/key auth off, Microsoft-managed keys (platform ADR-0033), private
# endpoint without DNS zone group, diagnostic settings left to policy (platform ADR-0047).

# --- Storage for Agent Service files (BYO storage of the capability host) ---------------------------------

module "agent_storage" {
  source  = "Azure/avm-res-storage-storageaccount/azurerm"
  version = "0.11.0"

  name      = local.names.agent_storage
  location  = var.location
  parent_id = local.resource_group_id

  account_kind                      = "StorageV2"
  account_sku_name                  = "Standard_LRS"
  access_tier                       = "Hot"
  shared_access_key_enabled         = false
  default_to_oauth_authentication   = true
  public_network_access_enabled     = false
  allow_nested_items_to_be_public   = false
  cross_tenant_replication_enabled  = false
  https_traffic_only_enabled        = true
  min_tls_version                   = "TLS1_2"
  infrastructure_encryption_enabled = false

  network_rules = {
    default_action = "Deny"
    bypass         = ["AzureServices"]
  }

  private_endpoints = {
    blob = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.agent_storage}-blob"
      network_interface_name          = "nic-pep-${local.names.agent_storage}-blob"
      private_service_connection_name = "psc-${local.names.agent_storage}-blob"
      subresource_name                = "blob"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

# --- Storage for knowledge documents (indexed by AI Search / Foundry IQ) -----------------------------------

module "documents_storage" {
  source  = "Azure/avm-res-storage-storageaccount/azurerm"
  version = "0.11.0"

  name      = local.names.documents_storage
  location  = var.location
  parent_id = local.resource_group_id

  account_kind                      = "StorageV2"
  account_sku_name                  = "Standard_LRS"
  access_tier                       = "Hot"
  shared_access_key_enabled         = false
  default_to_oauth_authentication   = true
  public_network_access_enabled     = false
  allow_nested_items_to_be_public   = false
  cross_tenant_replication_enabled  = false
  https_traffic_only_enabled        = true
  min_tls_version                   = "TLS1_2"
  infrastructure_encryption_enabled = false

  # AI Search indexers reach the account through a resource instance rule (its managed identity, trusted
  # service) instead of a billed shared private link (ai-platform ADR-0160).
  network_rules = {
    default_action = "Deny"
    bypass         = ["AzureServices"]
    private_link_access = [{
      endpoint_resource_id = module.search.resource_id
      endpoint_tenant_id   = local.tenant_id
    }]
  }

  containers = { for c in var.documents_containers : c => { name = c } }

  private_endpoints = {
    blob = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.documents_storage}-blob"
      network_interface_name          = "nic-pep-${local.names.documents_storage}-blob"
      private_service_connection_name = "psc-${local.names.documents_storage}-blob"
      subresource_name                = "blob"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

# --- Cosmos DB for NoSQL, serverless: Agent Service threads (ai-platform ADR-0033) -------------------------

module "cosmos" {
  source  = "Azure/avm-res-documentdb-databaseaccount/azurerm"
  version = "0.12.0"

  name                = local.names.cosmos
  location            = var.location
  resource_group_name = local.resource_group_name

  capabilities = [{ name = "EnableServerless" }]
  geo_locations = [{
    location          = var.location
    failover_priority = 0
    zone_redundant    = false
  }]
  consistency_policy = { consistency_level = "Session" }
  # Continuous 7-day point-in-time restore is free; covers the Tier1/Tier2 RPO of platform ADR-0063.
  backup = {
    type = "Continuous"
    tier = "Continuous7Days"
  }

  local_authentication_disabled         = true
  access_key_metadata_writes_enabled    = false
  public_network_access_enabled         = false
  network_acl_bypass_for_azure_services = false
  automatic_failover_enabled            = false
  multiple_write_locations_enabled      = false
  minimal_tls_version                   = "Tls12"

  private_endpoints = {
    sql = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.cosmos}-sql"
      network_interface_name          = "nic-pep-${local.names.cosmos}-sql"
      private_service_connection_name = "psc-${local.names.cosmos}-sql"
      subresource_name                = "Sql"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

# --- Azure AI Search: Agent Service vector stores and Foundry IQ knowledge bases --------------------------

module "search" {
  source  = "Azure/avm-res-search-searchservice/azurerm"
  version = "0.4.0"

  name                = local.names.search
  location            = var.location
  resource_group_name = local.resource_group_name

  sku                           = var.search.sku
  replica_count                 = var.search.replica_count
  partition_count               = var.search.partition_count
  semantic_search_sku           = var.search.semantic_search_sku
  local_authentication_enabled  = false
  public_network_access_enabled = false
  network_rule_bypass_option    = "AzureServices"
  managed_identities            = { system_assigned = true }

  private_endpoints = {
    search = merge(local.avm_private_endpoint, {
      name                            = "pep-${local.names.search}-searchService"
      network_interface_name          = "nic-pep-${local.names.search}-searchService"
      private_service_connection_name = "psc-${local.names.search}-searchService"
      subresource_name                = "searchService"
    })
  }
  private_endpoints_manage_dns_zone_group = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

locals {
  # Principal IDs are not secret; the AVM module only exposes the identity through its sensitive `resource`.
  search_principal_id = nonsensitive(module.search.resource.identity[0].principal_id)
}
