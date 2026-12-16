module "names" {
  source   = "../names"
  for_each = local.hubs

  location = each.value.location
  subscription_ids = {
    management   = var.subscription_ids.platform
    connectivity = var.subscription_ids.platform
  }
}

module "tags" {
  source = "../../modules/tags"

  owner               = "Network-Ops"
  cost_center         = "platform"
  environment         = "shared"
  application         = "connectivity"
  data_classification = "Internal"
  criticality         = "Tier0"
  managed_by          = "zava-platform/platform/connectivity"
}

locals {
  hubs    = { for k, h in var.hubs : k => h if h.enabled }
  primary = module.names["primary"].connectivity
  mgmt    = module.names["primary"].management

  # Hub /22 layout (platform ADR-0084): firewall, firewall management and Bastion /26, GatewaySubnet /27
  # (reserved, not created), resolver inbound and outbound /28, jumpbox /28, hub private endpoints /27.
  layout = {
    for k, h in local.hubs : k => {
      firewall            = cidrsubnet(h.address_space, 4, 0)  # x.0/26 — firewall IP x.4
      firewall_management = cidrsubnet(h.address_space, 4, 1)  # x.64/26
      bastion             = cidrsubnet(h.address_space, 4, 2)  # x.128/26
      gateway             = cidrsubnet(h.address_space, 5, 6)  # x.192/27 reserved
      dns_inbound         = cidrsubnet(h.address_space, 6, 14) # x.224/28 — resolver IP x.228
      dns_outbound        = cidrsubnet(h.address_space, 6, 15) # x.240/28 reserved, no endpoint
      jumpbox             = cidrsubnet(h.address_space, 6, 16) # x+1.0/28
      private_endpoints   = cidrsubnet(h.address_space, 5, 9)  # x+1.32/27
    }
  }

  hub_vnet_ids = { for k in keys(local.hubs) : k => module.hub.virtual_network_resource_ids[k] }

  # Subnet IDs aren't module outputs; they are deterministic (platform ADR-0080).
  primary_subnet_ids = {
    jumpbox           = "${local.hub_vnet_ids.primary}/subnets/${local.primary.subnet_names.jumpbox}"
    private_endpoints = "${local.hub_vnet_ids.primary}/subnets/${local.primary.subnet_names.private_endpoints}"
  }
}

resource "azurerm_resource_group" "hub" {
  for_each = local.hubs

  name     = module.names[each.key].connectivity.resource_group_name
  location = each.value.location
  tags     = module.tags.tags
}

resource "azurerm_resource_group" "dns" {
  name     = local.primary.dns_resource_group_name
  location = local.hubs.primary.location
  tags     = module.tags.tags
}

# Jumpbox subnet: RDP only from Bastion.
resource "azurerm_network_security_group" "jumpbox" {
  for_each = local.hubs

  name                = module.names[each.key].connectivity.jumpbox_nsg_name
  location            = each.value.location
  resource_group_name = azurerm_resource_group.hub[each.key].name
  tags                = module.tags.tags

  security_rule {
    name                       = "allow-rdp-from-bastion"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "3389"
    source_address_prefix      = local.layout[each.key].bastion
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "deny-other-inbound"
    priority                   = 4096
    direction                  = "Inbound"
    access                     = "Deny"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }
}

resource "azurerm_network_security_group" "private_endpoints" {
  for_each = local.hubs

  name                = module.names[each.key].connectivity.private_endpoint_nsg_name
  location            = each.value.location
  resource_group_name = azurerm_resource_group.hub[each.key].name
  tags                = module.tags.tags
}

# Hub network, Azure Firewall Basic + policy, Bastion Basic, DNS Private Resolver and the central
# privatelink zones (platform ADR-0034, ADR-0036, ADR-0039, ADR-0070, ADR-0201). No VPN/ExpressRoute
# gateway, no DDoS plan (ADR-0042), no NAT gateway, no DNS security policy.
module "hub" {
  source  = "Azure/avm-ptn-alz-connectivity-hub-and-spoke-vnet/azurerm"
  version = "0.18.1"

  hub_and_spoke_networks_settings = {
    enabled_resources = {
      ddos_protection_plan = false
    }
  }

  hub_virtual_networks = {
    for k, h in local.hubs : k => {
      location                  = h.location
      is_primary                = k == "primary"
      default_parent_id         = azurerm_resource_group.hub[k].id
      default_hub_address_space = h.region_address_space

      enabled_resources = {
        firewall                              = var.enable_firewall
        firewall_policy                       = var.enable_firewall
        bastion                               = var.enable_bastion
        virtual_network_gateway_express_route = false
        virtual_network_gateway_vpn           = false
        private_dns_zones                     = true
        private_dns_resolver                  = var.enable_dns_resolver
        dns_resolver_policy                   = false
        nat_gateway                           = false
      }

      hub_virtual_network = {
        name                          = module.names[k].connectivity.virtual_network_name
        address_space                 = [h.address_space]
        routing_address_space         = [h.region_address_space]
        route_table_name_firewall     = module.names[k].connectivity.route_table_firewall_name
        route_table_name_user_subnets = module.names[k].connectivity.route_table_subnets_name
        tags                          = module.tags.tags

        subnets = {
          jumpbox = {
            name                   = module.names[k].connectivity.subnet_names.jumpbox
            address_prefixes       = [local.layout[k].jumpbox]
            network_security_group = { id = azurerm_network_security_group.jumpbox[k].id }
          }
          private_endpoints = {
            name                   = module.names[k].connectivity.subnet_names.private_endpoints
            address_prefixes       = [local.layout[k].private_endpoints]
            network_security_group = { id = azurerm_network_security_group.private_endpoints[k].id }
          }
          # Reserved for a forwarding ruleset; no outbound endpoint (saves its hourly charge — ADR-0215).
          dns_outbound = {
            name             = module.names[k].connectivity.subnet_names.dns_outbound
            address_prefixes = [local.layout[k].dns_outbound]
            route_table      = { assign_generated_route_table = false }
            delegations = [{
              name               = "Microsoft.Network.dnsResolvers"
              service_delegation = { name = "Microsoft.Network/dnsResolvers" }
            }]
          }
        }
      }

      firewall = {
        name                             = module.names[k].connectivity.firewall_name
        sku_name                         = "AZFW_VNet"
        sku_tier                         = "Basic"
        subnet_address_prefix            = local.layout[k].firewall
        management_subnet_address_prefix = local.layout[k].firewall_management
        management_ip_enabled            = true # required by Basic
        tags                             = module.tags.tags
        default_ip_configuration = {
          public_ip_config = { name = module.names[k].connectivity.firewall_public_ip_name }
        }
        management_ip_configuration = {
          public_ip_config = { name = module.names[k].connectivity.firewall_mgmt_public_ip_name }
        }
      }

      firewall_policy = {
        name                     = module.names[k].connectivity.firewall_policy_name
        sku                      = "Basic"
        threat_intelligence_mode = "Alert" # Basic supports alert only (ADR-0074)
      }

      bastion = {
        name                  = module.names[k].connectivity.bastion_name
        sku                   = "Basic"
        scale_units           = 2
        subnet_address_prefix = local.layout[k].bastion
        zones                 = []
        tags                  = module.tags.tags
        bastion_public_ip = {
          name  = module.names[k].connectivity.bastion_public_ip_name
          zones = []
        }
      }

      private_dns_zones = {
        parent_id                      = azurerm_resource_group.dns.id
        auto_registration_zone_enabled = false
        tags                           = module.tags.tags
        # The ALZ/AVM list lacks Durable Task Scheduler (platform ADR-0073).
        private_link_private_dns_zones_additional = {
          azure_durable_task = { zone_name = "privatelink.durabletask.io" }
        }
      }

      # Inbound endpoint at the static x.228 address vending configures as spoke DNS (ADR-0039).
      private_dns_resolver = {
        name                  = module.names[k].connectivity.dns_resolver_name
        subnet_address_prefix = local.layout[k].dns_inbound
        subnet_name           = module.names[k].connectivity.subnet_names.dns_inbound
        ip_address            = cidrhost(local.layout[k].dns_inbound, 4)
        tags                  = module.tags.tags
      }
    }
  }

  tags             = module.tags.tags
  enable_telemetry = var.enable_telemetry
}
