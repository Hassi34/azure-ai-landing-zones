# Two subnets in the vended spoke (platform ADR-0082; portal ADR-0117), each with its own NSG and the vended
# route table (0.0.0.0/0 → hub firewall 10.100.0.4), through zava-platform/modules/subnet-baseline:
#   Container Apps     /24  first /24 of the /22, delegated to Microsoft.App/environments
#   private endpoints  /26  right after it (x.x.1.0/26)

locals {
  spoke_prefix = data.azurerm_virtual_network.spoke.address_space[0]

  subnet_prefixes = {
    container_apps    = coalesce(var.subnet_address_prefixes.container_apps, cidrsubnet(local.spoke_prefix, 2, 0))
    private_endpoints = coalesce(var.subnet_address_prefixes.private_endpoints, cidrsubnet(local.spoke_prefix, 4, 4))
  }
}

module "subnet_container_apps" {
  source = "../../zava-platform/modules/subnet-baseline"

  name               = local.names.subnet_container_apps
  virtual_network_id = data.azurerm_virtual_network.spoke.id
  address_prefix     = local.subnet_prefixes.container_apps
  location           = var.location
  route_table_id     = data.azurerm_route_table.spoke.id
  delegation         = "Microsoft.App/environments"

  # Microsoft's NSG allow list for an external workload profiles environment: clients reach the
  # environment's edge proxy on 443/31443. Static Web Apps' proxy has no fixed addresses, so the source is
  # Internet; access is restricted by the linked backend's identity provider (portal ADR-0101). Load
  # balancer probes are allowed by the default rules.
  network_security_group = {
    security_rules = {
      https_inbound = {
        name                       = "allow-https-inbound"
        priority                   = 100
        direction                  = "Inbound"
        access                     = "Allow"
        protocol                   = "Tcp"
        source_address_prefix      = "Internet"
        source_port_range          = "*"
        destination_address_prefix = local.subnet_prefixes.container_apps
        destination_port_ranges    = ["443", "31443"]
        description                = "Static Web Apps linked-backend proxy to the Container Apps edge (HTTPS)."
      }
    }
  }

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

module "subnet_private_endpoints" {
  source = "../../zava-platform/modules/subnet-baseline"

  name               = local.names.subnet_private_endpoints
  virtual_network_id = data.azurerm_virtual_network.spoke.id
  address_prefix     = local.subnet_prefixes.private_endpoints
  location           = var.location
  route_table_id     = data.azurerm_route_table.spoke.id

  # Only the backend reaches the private endpoints (Cosmos DB over HTTPS; the Python SDK uses gateway mode).
  network_security_group = {
    security_rules = {
      backend_https = {
        name                       = "allow-backend-https-inbound"
        priority                   = 100
        direction                  = "Inbound"
        access                     = "Allow"
        protocol                   = "Tcp"
        source_address_prefix      = local.subnet_prefixes.container_apps
        source_port_range          = "*"
        destination_address_prefix = local.subnet_prefixes.private_endpoints
        destination_port_range     = "443"
        description                = "Portal backend to Cosmos DB private endpoint."
      }
      deny_vnet = {
        name                       = "deny-vnet-inbound"
        priority                   = 4000
        direction                  = "Inbound"
        access                     = "Deny"
        protocol                   = "*"
        source_address_prefix      = "VirtualNetwork"
        source_port_range          = "*"
        destination_address_prefix = "*"
        destination_port_range     = "*"
        description                = "Nothing else in the hub-and-spoke network reaches the portal's data."
      }
    }
  }

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}
