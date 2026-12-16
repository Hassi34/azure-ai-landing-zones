# =============================================================================
# landing-zone-attachment: the network attachment of one agent landing zone to the gateway of one environment
# (ADR-037, aiplz-platform ADR-052): hub VNet <-> landing zone VNet peering (both sides) and the landing zone VNet's
# link to privatelink.azure-api.net, so the gateway name resolves to its private endpoint.
#
# The landing zone's Key Vault (ADR-053), which holds its agents' gateway keys, has a private endpoint in the landing
# zone's own snet-pe but no DNS zone group: the privatelink.vaultcore.azure.net zone is the hub's, and a workload team
# writes nothing in the hub. So this module links that zone to the landing zone VNet too and writes the vault's record
# (the private endpoint's IP), as the platform's DNS zone group would.
#
# Once per landing zone, however many agents run in it: the agents are admitted by their own fragments
# (modules/app-onboarding), never by a network of their own, so two agents on one VNet never create two peerings.
# Peerings never forward traffic or share gateways: a landing zone reaches the hub's private endpoints and nothing
# else, and landing zones never see each other (peering is not transitive, ADR-015).
# =============================================================================

locals {
  # try(): a malformed ID is reported by the variable's validation, not as a regex error here.
  vnet_parts = try(regex("^/subscriptions/([^/]+)/resourceGroups/([^/]+)/providers/Microsoft\\.Network/virtualNetworks/([^/]+)$", var.landing_zone_virtual_network.id), ["", "", ""])
  vnet = {
    resource_group_name = local.vnet_parts[1]
    name                = local.vnet_parts[2]
  }

  # From the workload code, as the landing zone's own names are (vnet-agent-<code>-<env>-<region>).
  names = {
    hub_to_landing_zone = "peer-hub-to-agent-${var.landing_zone}"
    landing_zone_to_hub = "peer-agent-${var.landing_zone}-to-hub"
    dns_link            = "link-agent-${var.landing_zone}"
  }
}

resource "azurerm_virtual_network_peering" "hub_to_landing_zone" {
  name                      = local.names.hub_to_landing_zone
  resource_group_name       = var.hub_virtual_network.resource_group_name
  virtual_network_name      = var.hub_virtual_network.name
  remote_virtual_network_id = var.landing_zone_virtual_network.id

  allow_virtual_network_access = true
  allow_forwarded_traffic      = false
  allow_gateway_transit        = false
  use_remote_gateways          = false

  # Re-syncs the peering when the landing zone VNet's address space changes.
  triggers = {
    remote_address_space = join(",", sort(var.landing_zone_virtual_network.address_space))
  }
}

resource "azurerm_virtual_network_peering" "landing_zone_to_hub" {
  name                      = local.names.landing_zone_to_hub
  resource_group_name       = local.vnet.resource_group_name
  virtual_network_name      = local.vnet.name
  remote_virtual_network_id = var.hub_virtual_network.id

  allow_virtual_network_access = true
  allow_forwarded_traffic      = false
  allow_gateway_transit        = false
  use_remote_gateways          = false

  triggers = {
    remote_address_space = join(",", sort(var.hub_virtual_network.address_space))
  }
}

resource "azurerm_private_dns_zone_virtual_network_link" "landing_zone" {
  name                 = local.names.dns_link
  private_dns_zone_id  = var.private_dns_zone_id
  virtual_network_id   = var.landing_zone_virtual_network.id
  registration_enabled = false
  tags                 = var.tags
}

# The same link name on another zone: link names are unique per zone.
resource "azurerm_private_dns_zone_virtual_network_link" "key_vault" {
  name                 = local.names.dns_link
  private_dns_zone_id  = var.key_vault.private_dns_zone_id
  virtual_network_id   = var.landing_zone_virtual_network.id
  registration_enabled = false
  tags                 = var.tags
}

# <vault>.privatelink.vaultcore.azure.net -> the private endpoint's IP: what a DNS zone group would write (TTL 10).
resource "azurerm_private_dns_a_record" "key_vault" {
  name                = var.key_vault.name
  private_dns_zone_id = var.key_vault.private_dns_zone_id
  ttl                 = 10
  records             = [var.key_vault.private_ip_address]
  tags                = var.tags
}
