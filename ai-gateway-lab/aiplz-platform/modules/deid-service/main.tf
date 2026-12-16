# =============================================================================
# deid-service: the optional Azure Health Data Services de-identification service (ADR-048), a second PII/PHI detector
# for the gateway's PII step. Private only: public network access off, one private endpoint in the hub's snet-pe,
# joined to its ASG (nsg-pe rule 120 admits snet-apim-out only), and its private DNS zone linked to the hub only.
# The gateway's role on it (DeID Realtime Data User) is created by the gateway stack, which owns that identity.
#
# Microsoft Learn (checked 2026-12-07):
#   - ARM type Microsoft.HealthDataAIServices/deidServices, api-version 2024-09-20; publicNetworkAccess Enabled |
#     Disabled; name ^[a-zA-Z0-9-]{3,24}$ (learn.microsoft.com/azure/templates/microsoft.healthdataaiservices/deidservices).
#   - The service URL is generated, for example abcdefghijk.api.eastus.deid.azure.com (reliability article of the
#     de-identification service), and read from properties.serviceUrl (REST: Deid Services - Get).
#   - Its private DNS zone is not in the private endpoint DNS table (learn.microsoft.com/azure/private-link/
#     private-endpoint-dns), so the zone name and the private endpoint's group ID come from the service itself:
#     privateLinkResources lists groupId and requiredZoneNames (REST: Private Links - List By Deid Service).
#     verify on the first deployment: the list holds one private link resource, and the gateway resolves the
#     service URL to the private endpoint (T11 with detector deid).
# =============================================================================

resource "azapi_resource" "this" {
  type      = "Microsoft.HealthDataAIServices/deidServices@2024-09-20"
  name      = var.name
  parent_id = var.resource_group_id
  location  = var.location
  tags      = var.tags

  body = {
    properties = {
      # A private endpoint does not close public access on its own (configure-private-endpoints article).
      publicNetworkAccess = "Disabled"
    }
  }

  response_export_values = ["properties.serviceUrl"]
}

# What the service says its private endpoint needs: the group ID and the zone name.
data "azapi_resource_list" "private_link_resources" {
  type                   = "Microsoft.HealthDataAIServices/deidServices/privateLinkResources@2024-09-20"
  parent_id              = azapi_resource.this.id
  response_export_values = ["value"]
}

locals {
  private_link = data.azapi_resource_list.private_link_resources.output.value[0].properties
}

resource "azurerm_private_dns_zone" "this" {
  name                = local.private_link.requiredZoneNames[0]
  resource_group_name = var.private_dns_zone_resource_group_name
  tags                = var.tags
}

# Linked to the hub only: apps never resolve the service privately; only the gateway calls it.
resource "azurerm_private_dns_zone_virtual_network_link" "hub" {
  name                 = var.hub_dns_link_name
  private_dns_zone_id  = azurerm_private_dns_zone.this.id
  virtual_network_id   = var.hub_virtual_network_id
  registration_enabled = false
  resolution_policy    = "Default"
  tags                 = var.tags
}

resource "azurerm_private_endpoint" "this" {
  name                          = var.private_endpoint.name
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = var.private_endpoint.subnet_id
  custom_network_interface_name = "${var.private_endpoint.name}-nic"
  tags                          = var.tags

  private_service_connection {
    name                           = "psc-${var.name}"
    private_connection_resource_id = azapi_resource.this.id
    subresource_names              = [local.private_link.groupId]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "deid-dns-group"
    private_dns_zone_ids = [azurerm_private_dns_zone.this.id]
  }
}

resource "azurerm_private_endpoint_application_security_group_association" "this" {
  private_endpoint_id           = azurerm_private_endpoint.this.id
  application_security_group_id = var.private_endpoint.application_security_group_id
}
