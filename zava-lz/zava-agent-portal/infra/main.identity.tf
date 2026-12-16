# The backend's one identity (portal ADR-0104): pulls its image, reads Cosmos DB, writes telemetry, reads
# API Center and the contract key (granted by the gateway), and signs app-portal-<env>'s token requests as a
# federated credential (granted by zava-platform/identity). Kept across image deployments.

resource "azurerm_user_assigned_identity" "backend" {
  name                = local.names.backend_identity
  location            = var.location
  resource_group_name = data.azurerm_resource_group.workload.name
  tags                = local.tags
}
