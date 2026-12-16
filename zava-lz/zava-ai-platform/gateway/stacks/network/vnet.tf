# The workload resource group is created by subscription vending (zava-platform/vending, platform ADR-0085).
data "azurerm_resource_group" "workload" {
  name = local.names.resource_group

  lifecycle {
    postcondition {
      condition     = var.network_mode != "byo"
      error_message = "network_mode = \"byo\": the network stack doesn't run (delete network.tfvars); platform.tfvars carries the network IDs."
    }
  }
}

# alz_spoke (Zava, ai-platform ADR-0101): the spoke VNet and route table subscription vending
# created, found by their deterministic names (platform ADR-0080).
data "azurerm_virtual_network" "vended" {
  count               = local.alz_spoke ? 1 : 0
  name                = var.alz_spoke.vended_vnet_id == null ? local.names.virtual_network : split("/", var.alz_spoke.vended_vnet_id)[8]
  resource_group_name = var.alz_spoke.vended_vnet_id == null ? local.names.network_resource_group : split("/", var.alz_spoke.vended_vnet_id)[4]
}

data "azurerm_route_table" "vended" {
  count               = local.alz_spoke && (var.alz_spoke.use_vended_route_table || var.alz_spoke.hub_firewall_ip == null) ? 1 : 0
  name                = local.names.route_table
  resource_group_name = local.names.network_resource_group
}

locals {
  vended_vnet_id          = local.alz_spoke ? data.azurerm_virtual_network.vended[0].id : null
  vended_route_table_id   = local.alz_spoke && var.alz_spoke.use_vended_route_table ? data.azurerm_route_table.vended[0].id : null
  vended_default_next_hop = try(one([for r in data.azurerm_route_table.vended[0].route : r.next_hop_in_ip_address if r.address_prefix == "0.0.0.0/0"]), null)
  # Only a route table the gateway owns needs it (modules/networking checks that it is set).
  hub_firewall_ip = local.alz_spoke ? try(coalesce(var.alz_spoke.hub_firewall_ip, local.vended_default_next_hop), null) : null
}

# greenfield: VNet + subnets + NSGs (+ APIM route table for classic injection).
# alz_spoke:  subnets + NSGs + UDR (0.0.0.0/0 -> hub firewall) in the vended VNet.
# Subnet names and NSG rules are the same in both modes.
module "networking" {
  source = "../../modules/networking"

  resource_group_name = data.azurerm_resource_group.workload.name
  subscription_id     = var.subscription_id
  location            = var.location
  tags                = local.tags
  enable_telemetry    = var.enable_telemetry

  default_outbound_access_enabled = coalesce(var.default_outbound_access, local.greenfield)
  existing_vnet_id                = local.vended_vnet_id
  existing_route_table_id         = local.vended_route_table_id
  hub_firewall_ip                 = local.hub_firewall_ip
  apim_route_table_name           = local.names.route_table_apim

  vnet_name           = local.names.virtual_network
  vnet_address_prefix = local.address_space
  apim_vnet_mode      = var.apim_vnet_mode

  apim_subnet_name        = local.names.subnet_apim
  apim_subnet_prefix      = local.prefixes.apim
  pe_subnet_name          = local.names.subnet_pe
  pe_subnet_prefix        = local.prefixes.pe
  enable_logic_app_subnet = var.subnets_enabled.logic_app
  logic_app_subnet_name   = local.names.subnet_logic_app
  logic_app_subnet_prefix = local.prefixes.logic_app
  enable_agent_subnet     = var.subnets_enabled.agent
  agent_subnet_name       = local.names.subnet_agent
  agent_subnet_prefix     = local.prefixes.agent
  enable_ase_subnet       = var.subnets_enabled.ase
  ase_subnet_name         = local.names.subnet_ase
  ase_subnet_prefix       = local.prefixes.ase
  enable_cicd_subnet      = var.subnets_enabled.cicd
  cicd_subnet_name        = local.names.subnet_cicd
  cicd_subnet_prefix      = local.prefixes.cicd
  cicd_subnet_delegation  = var.cicd_subnet_delegation
}

check "ase_subnet_is_24" {
  assert {
    condition     = !var.subnets_enabled.ase || endswith(local.prefixes.ase, "/24")
    error_message = "The ASE v3 subnet should be a /24 (it can't be resized later)."
  }
}
