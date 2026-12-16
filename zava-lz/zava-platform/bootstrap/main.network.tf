# DevOps spoke (platform ADR-0066, ADR-0096). Created in phase 1 on a static range; peering, routing to
# the hub firewall, private endpoints and pool attachment come in phase 2 once connectivity exists.

module "nsg_devops" {
  source   = "Azure/avm-res-network-networksecuritygroup/azurerm"
  version  = "0.6.0"
  for_each = toset(["agents", "pe"])

  name      = "${module.naming_devops.names.network_security_group}-${each.key}"
  location  = var.location
  parent_id = azurerm_resource_group.devops.id

  tags             = module.tags_devops.tags
  enable_telemetry = var.enable_telemetry
}

module "vnet_devops" {
  source  = "Azure/avm-res-network-virtualnetwork/azurerm"
  version = "0.23.0"

  name          = module.naming_devops.names.virtual_network
  location      = var.location
  parent_id     = azurerm_resource_group.devops.id
  address_space = [var.devops_network.address_space]

  subnets = {
    agents = {
      name           = "${module.naming_devops.names.subnet}-agents"
      address_prefix = var.devops_network.agents_subnet_prefix
      network_security_group = {
        id = module.nsg_devops["agents"].resource_id
      }
      delegations = [{
        name = "managed-devops-pool"
        service_delegation = {
          name = "Microsoft.DevOpsInfrastructure/pools"
        }
      }]
    }
    pe = {
      name           = "${module.naming_devops.names.subnet}-pe"
      address_prefix = var.devops_network.pe_subnet_prefix
      network_security_group = {
        id = module.nsg_devops["pe"].resource_id
      }
    }
  }

  tags             = module.tags_devops.tags
  enable_telemetry = var.enable_telemetry
}
