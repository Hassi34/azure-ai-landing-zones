# =============================================================================
# stacks/network: the environment's AI hub network and private DNS (guide page 04). Kept by lab-down: the VNet,
# zones and ASGs outlive the gateway.
# =============================================================================

# Created by bootstrap, which also owns its lab-state tag (ADR-029): this stack only reads it.
data "azurerm_resource_group" "network" {
  name = local.names.resource_groups.network
}

module "network_hub" {
  source = "../../modules/network-hub"

  name                = local.names.hub_virtual_network
  resource_group_name = data.azurerm_resource_group.network.name
  location            = var.location
  address_space       = var.address_space
  app_address_range   = var.environment_address_block
  subnets = {
    apim_outbound     = { name = local.names.subnets.apim_outbound, address_prefix = var.subnet_apim_outbound_cidr }
    private_endpoints = { name = local.names.subnets.private_endpoints, address_prefix = var.subnet_private_endpoints_cidr }
    # The usage ledger function's VNet integration, only with the usage pipeline (ADR-051).
    functions = var.usage_pipeline_enabled ? { name = local.names.subnets.functions, address_prefix = var.subnet_functions_cidr } : null
  }
  network_security_group_names = local.names.network_security_groups
  # The de-identification service's ASG and nsg-pe rule exist only when it is on (ADR-048), the Event Hubs private
  # endpoint's ASG and rules only with the usage pipeline (ADR-051).
  application_security_group_names = {
    for k, name in local.names.application_security_groups : k => name
    if(k != "deid_private_endpoint" || var.deid_enabled) && (k != "eventhub_private_endpoint" || var.usage_pipeline_enabled)
  }
  tags = local.tags
}

# The five zones, each linked to the hub, and the Event Hubs zone with the usage pipeline (ADR-051), hub only: only
# the gateway and the usage ledger function, both in the hub, reach the namespace. A landing zone's attachment
# (aiplz-gateway-config) links its VNet to the gateway zone and the Key Vault zone only (its own vault's record,
# ADR-053), so agents can never resolve Foundry privately (ADR-014, T8).
module "private_dns" {
  source = "../../modules/private-dns"

  resource_group_name = data.azurerm_resource_group.network.name
  zones = merge(module.naming.private_dns_zones, var.usage_pipeline_enabled ? {
    event_hubs = module.naming.optional_private_dns_zones.event_hubs
  } : {})
  virtual_network_links = {
    hub = {
      name               = local.names.hub_dns_link
      virtual_network_id = module.network_hub.vnet_id
    }
  }
  tags = local.tags
}

# -----------------------------------------------------------------------------
# Rights of aiplz-gateway-config's apply identity on the hub (data.py PIPELINE_IDS): hub -> landing zone peerings,
# landing zone VNet links to the gateway zone and, for each landing zone's Key Vault (ADR-053), the link to the Key
# Vault zone and the vault's record, created once per landing zone by its attachment.
# -----------------------------------------------------------------------------

resource "azurerm_role_assignment" "gateway_config_network_contributor" {
  scope                = module.network_hub.vnet_id
  role_definition_name = "Network Contributor"
  principal_id         = var.gateway_config_principal_id
  principal_type       = "ServicePrincipal"
  description          = "aiplz-gateway-config onboarding: hub-to-app peerings (ADR-015)."
}

resource "azurerm_role_assignment" "gateway_config_dns_zone_contributor" {
  scope                = module.private_dns.zone_ids["apim_gateway"]
  role_definition_name = "Private DNS Zone Contributor"
  principal_id         = var.gateway_config_principal_id
  principal_type       = "ServicePrincipal"
  description          = "aiplz-gateway-config onboarding: app VNet links to privatelink.azure-api.net (ADR-014)."
}

resource "azurerm_role_assignment" "gateway_config_key_vault_zone_contributor" {
  scope                = module.private_dns.zone_ids["key_vault"]
  role_definition_name = "Private DNS Zone Contributor"
  principal_id         = var.gateway_config_principal_id
  principal_type       = "ServicePrincipal"
  description          = "aiplz-gateway-config landing-zone attachment: landing zone VNet links to privatelink.vaultcore.azure.net and each workload Key Vault's record (ADR-053)."
}
