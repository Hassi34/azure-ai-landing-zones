# =============================================================================
# stacks/landing-zone (one state per landing zone per environment, <env>/landing-zones/<landing_zone>.tfstate): the
# network attachment of one agent workload's landing zone, read from onboarding/<env>/landing-zones/<landing_zone>.yaml
# (ADR-037, aiplz-platform ADR-052): hub <-> landing zone peerings, the landing zone VNet's links to
# privatelink.azure-api.net and privatelink.vaultcore.azure.net, and the record of the landing zone's Key Vault, which
# holds its agents' gateway keys (ADR-053). Once per landing zone, however many agents it hosts: each agent is admitted by its own
# file and state (stacks/onboarding, fragment only), so two agents on one VNet never create two peerings.
# Pipelines apply every landing-zone state before the agents' states, and destroy a removed landing zone's state
# last, after its agents' states.
# =============================================================================

resource "terraform_data" "landing_zone_contract" {
  count = local.file_present ? 1 : 0

  input = {
    landing_zone = local.name_from_file
    file         = basename(var.landing_zone_file)
  }

  lifecycle {
    precondition {
      condition     = local.contract.mapping && local.contract.known_keys
      error_message = "${var.landing_zone_file}: must be a YAML mapping with only the keys of onboarding/landing-zone.schema.json (landing_zone, env, owner_group, data_boundary, network.vnet_id)."
    }
    precondition {
      condition     = local.contract.name
      error_message = "${var.landing_zone_file}: the file name must be <landing_zone>.yaml, the landing zone's workload code (2-6 lowercase letters or digits, starting with a letter), and the landing_zone field must equal it."
    }
    precondition {
      condition     = local.contract.env_is_folder
      error_message = "${var.landing_zone_file}: the env field and the folder above landing-zones/ must both be ${var.environment}."
    }
    precondition {
      condition     = local.contract.owner_group
      error_message = "${var.landing_zone_file}: owner_group must be an Entra group name (grp-...): the workload's one owner (ADR-052)."
    }
    precondition {
      condition     = local.contract.data_boundary
      error_message = "${var.landing_zone_file}: data_boundary must be phi (its agents handle highly_confidential data) or non-phi (public, general or confidential data only); PHI and non-PHI agents never share a landing zone (ADR-052)."
    }
    precondition {
      condition     = local.contract.vnet_id
      error_message = "${var.landing_zone_file}: network.vnet_id must be the ARM ID of a virtual network in subscription ${var.subscription_id}."
    }
    precondition {
      condition     = local.contract.unique_vnet
      error_message = "${var.landing_zone_file}: landing-zone file(s) ${join(", ", local.same_vnet)} name the same VNet; one VNet is attached once, by one landing-zone file (ADR-052)."
    }
  }
}

module "attachment" {
  source = "../../modules/landing-zone-attachment"
  count  = local.attach ? 1 : 0

  landing_zone = local.doc.landing_zone
  hub_virtual_network = {
    id                  = data.azurerm_virtual_network.hub.id
    name                = data.azurerm_virtual_network.hub.name
    resource_group_name = local.names.resource_groups.network
    address_space       = data.azurerm_virtual_network.hub.address_space
  }
  landing_zone_virtual_network = {
    id            = local.doc.vnet_id
    address_space = data.azurerm_virtual_network.landing_zone[0].address_space
  }
  private_dns_zone_id = data.azurerm_private_dns_zone.apim.id
  key_vault = {
    name                = local.landing_zone_names.key_vault
    private_ip_address  = data.azurerm_private_endpoint_connection.key_vault[0].private_service_connection[0].private_ip_address
    private_dns_zone_id = data.azurerm_private_dns_zone.key_vault.id
  }
  tags = local.tags
}
