# Subnet + its own network security group + route table association (platform ADR-0082, ADR-0088,
# ADR-0257). Built from Azure Verified Modules (AzAPI, explicit parent IDs).

locals {
  vnet_resource_group_id = regex("(?i)^(/subscriptions/[^/]+/resourceGroups/[^/]+)/", var.virtual_network_id)[0]

  nsg_name = coalesce(
    var.network_security_group.name,
    startswith(var.name, "snet-") ? "nsg-${trimprefix(var.name, "snet-")}" : "nsg-${var.name}",
  )

  nsg_parent_id = coalesce(var.network_security_group.resource_group_id, local.vnet_resource_group_id)

  delegations = var.delegation == null ? null : [{
    name = replace(var.delegation, "/", "-")
    service_delegation = {
      name = var.delegation
    }
  }]
}

module "network_security_group" {
  source  = "Azure/avm-res-network-networksecuritygroup/azurerm"
  version = "0.6.0"

  name           = local.nsg_name
  location       = var.location
  parent_id      = local.nsg_parent_id
  security_rules = var.network_security_group.security_rules

  tags             = var.tags
  enable_telemetry = var.enable_telemetry
}

module "subnet" {
  source  = "Azure/avm-res-network-virtualnetwork/azurerm//modules/subnet"
  version = "0.23.0"

  name           = var.name
  parent_id      = var.virtual_network_id
  address_prefix = var.address_prefix

  network_security_group = {
    id = module.network_security_group.resource_id
  }
  route_table = var.route_table_id == null ? null : {
    id = var.route_table_id
  }

  delegations                       = local.delegations
  service_endpoints                 = var.service_endpoints
  private_endpoint_network_policies = var.private_endpoint_network_policies
  default_outbound_access_enabled   = var.default_outbound_access_enabled

  enable_telemetry = var.enable_telemetry
}
