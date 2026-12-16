# Conversation index (portal ADR-0009, ADR-0106, ADR-0107): Cosmos DB for NoSQL, serverless, Entra only, no
# public network, private endpoint in the spoke. The private DNS zone group is written by Azure Policy
# (DeployIfNotExists), so the endpoint has none here (zava-platform/modules/private-endpoint).

resource "azurerm_cosmosdb_account" "this" {
  name                = local.names.cosmos
  location            = var.location
  resource_group_name = data.azurerm_resource_group.workload.name
  offer_type          = "Standard"
  kind                = "GlobalDocumentDB"

  local_authentication_enabled          = false # data plane: Entra RBAC only
  access_key_metadata_writes_enabled    = false # no control-plane changes through keys
  public_network_access_enabled         = false
  network_acl_bypass_for_azure_services = false
  minimal_tls_version                   = "Tls12"
  automatic_failover_enabled            = false

  capabilities {
    name = "EnableServerless"
  }

  consistency_policy {
    consistency_level = "Session"
  }

  geo_location {
    location          = var.location
    failover_priority = 0
    zone_redundant    = false
  }

  # Periodic backup: two copies are free; local redundancy is the cheapest (the index can be rebuilt by
  # users starting new conversations).
  backup {
    type                = "Periodic"
    interval_in_minutes = 240
    retention_in_hours  = 8
    storage_redundancy  = "Local"
  }

  tags = local.tags
}

resource "azurerm_cosmosdb_sql_database" "portal" {
  name                = local.cosmos.database
  resource_group_name = azurerm_cosmosdb_account.this.resource_group_name
  account_name        = azurerm_cosmosdb_account.this.name
}

resource "azurerm_cosmosdb_sql_container" "conversations" {
  name                  = local.cosmos.container
  resource_group_name   = azurerm_cosmosdb_account.this.resource_group_name
  account_name          = azurerm_cosmosdb_account.this.name
  database_name         = azurerm_cosmosdb_sql_database.portal.name
  partition_key_paths   = ["/userId"]
  partition_key_version = 2

  # Only the fields the backend filters and sorts on are indexed: cheaper writes.
  indexing_policy {
    indexing_mode = "consistent"

    included_path {
      path = "/userId/?"
    }
    included_path {
      path = "/updatedAt/?"
    }
    excluded_path {
      path = "/*"
    }
  }
}

# Cosmos DB Built-in Data Contributor on the portal database only.
resource "azurerm_cosmosdb_sql_role_assignment" "backend" {
  resource_group_name = azurerm_cosmosdb_account.this.resource_group_name
  account_name        = azurerm_cosmosdb_account.this.name
  role_definition_id  = "${azurerm_cosmosdb_account.this.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002"
  principal_id        = azurerm_user_assigned_identity.backend.principal_id
  scope               = "${azurerm_cosmosdb_account.this.id}/dbs/${azurerm_cosmosdb_sql_database.portal.name}"
}

module "cosmos_private_endpoint" {
  source = "../../zava-platform/modules/private-endpoint"

  name                           = local.names.cosmos_private_endpoint
  location                       = var.location
  resource_group_name            = data.azurerm_resource_group.workload.name
  subnet_id                      = module.subnet_private_endpoints.subnet_id
  private_connection_resource_id = azurerm_cosmosdb_account.this.id
  subresource_names              = ["Sql"]
  tags                           = local.tags
}
