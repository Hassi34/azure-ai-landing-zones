# =============================================================================
# foundry_setup = "standard" (ADR-050): Foundry Agent Service keeps the projects' agent state in this landing zone,
# not in Microsoft-managed storage: conversations and agent definitions in Cosmos DB, files in Storage, vector stores
# in AI Search. One set of stores per landing zone, shared by its Foundry projects (the service keeps each project's
# state in its own containers); all three are Entra-only (keys off). Each project identity gets the roles the standard
# setup needs, then each project declares the three stores as its capability settings (documentStore, blobStore,
# vectorStore), the
# mechanism that replaces capability hosts (api-version 2026-07-15-preview; learn.microsoft.com/azure/foundry, "Configure
# agent capability settings"; capability hosts are kept there for reference only).
# Public networking, as Learn's "standard setup with public networking": the agent service reaches the stores from its
# managed plane through the trusted-service bypass; Storage and AI Search refuse every other address except
# allowed_ip_ranges. Production adds private networking (VNet injection, private endpoints; ADR-050).
# verify on the first deployment: the roles below are what capability settings need, the service creates its Cosmos DB
# containers (serverless covers the 3,000 RU/s minimum), and T12 passes with foundry_setup = "standard".
# =============================================================================

resource "azurerm_cosmosdb_account" "foundry" {
  #checkov:skip=CKV_AZURE_99:Standard setup with public networking (Learn): the agent service's managed plane needs it; Entra-only (local auth off), ADR-050.
  #checkov:skip=CKV_AZURE_100:Lab compromise "Secrets" (ADR-013): Microsoft-managed keys; production uses a customer-managed key.
  #checkov:skip=CKV_AZURE_101:Public networking for the managed agent plane (ADR-050); production uses private endpoints.
  #checkov:skip=CKV_AZURE_140:Local authentication is off (local_authentication_enabled = false).
  count = local.standard ? 1 : 0

  name                = local.names.foundry_cosmos
  location            = var.location
  resource_group_name = var.resource_group_name
  offer_type          = "Standard"
  kind                = "GlobalDocumentDB"
  tags                = local.tags

  local_authentication_enabled          = false
  access_key_metadata_writes_enabled    = false
  public_network_access_enabled         = true
  network_acl_bypass_for_azure_services = true
  minimal_tls_version                   = "Tls12"

  # Serverless: pay per request, and Learn accepts it for the 3,000 RU/s the agent containers need.
  capabilities {
    name = "EnableServerless"
  }

  consistency_policy {
    consistency_level = "Session"
  }

  geo_location {
    location          = var.location
    failover_priority = 0
  }
}

resource "azurerm_storage_account" "foundry" {
  #checkov:skip=CKV2_AZURE_1:Lab compromise "Secrets" (ADR-013): Microsoft-managed keys.
  #checkov:skip=CKV2_AZURE_33:Standard setup with public networking (ADR-050): no private endpoint in the lab.
  #checkov:skip=CKV_AZURE_33:Queues are not used; agent files are blobs.
  #checkov:skip=CKV_AZURE_59:Public endpoint closed by network rules (Deny; trusted services and allowed_ip_ranges only).
  #checkov:skip=CKV_AZURE_206:Locally redundant storage in the lab (cost); production chooses zone or geo redundancy.
  #checkov:skip=CKV2_AZURE_38:Soft delete is the service's choice for its agent containers; nothing in the lab needs recovery.
  #checkov:skip=CKV2_AZURE_40:Shared key access is off (shared_access_key_enabled = false).
  #checkov:skip=CKV2_AZURE_41:No SAS is ever issued: shared key access is off.
  #checkov:skip=CKV2_AZURE_47:No anonymous blob access (allow_nested_items_to_be_public = false).
  count = local.standard ? 1 : 0

  name                            = local.names.foundry_storage
  location                        = var.location
  resource_group_name             = var.resource_group_name
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  account_kind                    = "StorageV2"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  tags                            = local.tags

  network_rules {
    default_action = "Deny"
    bypass         = ["AzureServices"]
    ip_rules       = [for c in var.foundry.allowed_ip_ranges : trimsuffix(c, "/32")]
  }
}

resource "azurerm_search_service" "foundry" {
  #checkov:skip=CKV_AZURE_124:Public endpoint restricted to allowed_ip_ranges and trusted services (Azure Policy 037eea7a needs the IP rules, ADR-050).
  #checkov:skip=CKV_AZURE_207:One replica in the lab (cost); production runs three for the read-write SLA.
  #checkov:skip=CKV_AZURE_208:One replica in the lab (cost).
  #checkov:skip=CKV_AZURE_209:One partition in the lab (cost).
  count = local.standard ? 1 : 0

  name                          = local.names.foundry_search
  location                      = var.location
  resource_group_name           = var.resource_group_name
  sku                           = "basic"
  replica_count                 = 1
  partition_count               = 1
  local_authentication_enabled  = false
  public_network_access_enabled = true
  allowed_ips                   = var.foundry.allowed_ip_ranges
  network_rule_bypass_option    = "AzureServices"
  tags                          = local.tags

  identity {
    type = "SystemAssigned"
  }
}

# The roles the standard setup gives each project identity on the stores (Learn, environment-setup and the standard
# setup templates): before the capability settings refer to them. Key: <agent>/<role>.
locals {
  foundry_store_role_kinds = local.standard ? {
    cosmos_operator   = { scope = azurerm_cosmosdb_account.foundry[0].id, role = "Cosmos DB Operator" }
    blob_contributor  = { scope = azurerm_storage_account.foundry[0].id, role = "Storage Blob Data Contributor" }
    search_index_data = { scope = azurerm_search_service.foundry[0].id, role = "Search Index Data Contributor" }
    search_service    = { scope = azurerm_search_service.foundry[0].id, role = "Search Service Contributor" }
  } : {}
  foundry_store_roles = {
    for pair in setproduct(keys(local.foundry_agents), keys(local.foundry_store_role_kinds)) : "${pair[0]}/${pair[1]}" => {
      agent = pair[0]
      scope = local.foundry_store_role_kinds[pair[1]].scope
      role  = local.foundry_store_role_kinds[pair[1]].role
    }
  }
}

resource "azurerm_role_assignment" "foundry_store" {
  for_each = local.foundry_store_roles

  scope                            = each.value.scope
  role_definition_name             = each.value.role
  principal_id                     = local.foundry_principal_ids[each.value.agent]
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
  description                      = "${local.agent_names[each.value.agent].foundry_project}: Foundry Agent Service standard setup, agent state in this landing zone (ADR-050)."
}

# Cosmos DB's own data-plane role (not Azure RBAC): Built-in Data Contributor on the account, which exists for the
# landing zone's agent state only, one per project.
resource "azurerm_cosmosdb_sql_role_assignment" "foundry" {
  for_each = local.standard ? local.foundry_agents : {}

  resource_group_name = var.resource_group_name
  account_name        = azurerm_cosmosdb_account.foundry[0].name
  role_definition_id  = "${azurerm_cosmosdb_account.foundry[0].id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002"
  principal_id        = local.foundry_principal_ids[each.key]
  scope               = azurerm_cosmosdb_account.foundry[0].id
}

# Each project's capability settings: the three stores by resource ID, set once its identity holds its roles.
resource "azapi_update_resource" "foundry_capability_settings" {
  for_each = local.standard ? local.foundry_agents : {}

  type        = "Microsoft.CognitiveServices/accounts/projects@2026-07-15-preview"
  resource_id = azapi_resource.foundry_project[each.key].id

  body = {
    properties = {
      capabilitySettings = {
        documentStore = azurerm_cosmosdb_account.foundry[0].id
        blobStore     = azurerm_storage_account.foundry[0].id
        vectorStore   = azurerm_search_service.foundry[0].id
      }
    }
  }

  depends_on = [azurerm_role_assignment.foundry_store, azurerm_cosmosdb_sql_role_assignment.foundry]
}
