# =============================================================================
# The landing zone's VNet, shared by the workload's agents (ADR-052): snet-aca (Container Apps, delegated) and snet-pe
# (the workload's own private endpoints: its Key Vault, ADR-053). The landing zone's attachment in aiplz-gateway-config
# (onboarding/<env>/landing-zones/<workload>.yaml, one state per landing zone, ADR-037) adds the peerings to the hub,
# the links to privatelink.azure-api.net and privatelink.vaultcore.azure.net and the vault's record once, whatever the
# number of agents.
# =============================================================================

data "azurerm_client_config" "current" {}

resource "azurerm_virtual_network" "this" {
  name                = local.names.virtual_network
  location            = var.location
  resource_group_name = var.resource_group_name
  address_space       = [var.address_space]
  tags                = local.tags

  lifecycle {
    precondition {
      condition     = lower(data.azurerm_client_config.current.subscription_id) == lower(var.subscription_id)
      error_message = "The azurerm provider is configured for subscription ${data.azurerm_client_config.current.subscription_id}, but this landing zone is for ${var.subscription_id}."
    }
  }
}

resource "azurerm_subnet" "container_apps" {
  name                 = local.names.subnet_container_apps
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.this.name
  address_prefixes     = [var.subnet_container_apps_cidr]

  # Lab compromise "Egress control" (ADR-013): Container Apps needs outbound 443 to Microsoft service tags (MCR,
  # AzureFrontDoor.FirstParty, Entra ID, Azure Monitor, ACR) and the lab has no NAT gateway or firewall, so default
  # outbound access stays on; nsg-aca denies the rest of the Internet.
  # verify on the first deployment: whether an internal workload-profile environment brings its own egress IP, so
  # this could be false.
  default_outbound_access_enabled = true

  delegation {
    name = "Microsoft.App.environments"

    service_delegation {
      name    = "Microsoft.App/environments"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

resource "azurerm_subnet" "private_endpoints" {
  name                 = local.names.subnet_private_endpoints
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.this.name
  address_prefixes     = [var.subnet_private_endpoints_cidr]

  # Private endpoints need no egress, and network policies on make the subnet's NSG apply to them.
  default_outbound_access_enabled   = false
  private_endpoint_network_policies = "Enabled"
}

# -----------------------------------------------------------------------------
# nsg-aca: the data.py rules plus what Container Apps workload profiles require
# (learn.microsoft.com/azure/container-apps/firewall-integration). Service tags allow one tag per rule, hence one
# rule per tag. Standalone rule resources, so a rule change never rewrites the whole NSG.
# -----------------------------------------------------------------------------

resource "azurerm_network_security_group" "container_apps" {
  name                = local.names.network_security_group
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = local.tags
}

resource "azurerm_network_security_group" "private_endpoints" {
  name                = local.names.network_security_group_private_endpoints
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = local.tags
}

locals {
  aca = var.subnet_container_apps_cidr

  # name => rule. "nsg" picks the NSG; destination is an address prefix or a service tag.
  nsg_rules = {
    # --- nsg-aca, outbound ---
    AllowGatewayPrivateEndpointHttpsOutbound = { nsg = "container_apps", priority = 100, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = var.gateway_subnet_cidr, port = "443", description = "The model path: agent -> gateway private endpoint in the hub's snet-pe." }
    AllowWorkloadPrivateEndpointsOutbound    = { nsg = "container_apps", priority = 101, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = var.subnet_private_endpoints_cidr, port = "443", description = "The workload's own private endpoints in snet-pe: its Key Vault, where each agent reads its gateway key (ADR-053)." }
    AllowEntraIdHttpsOutbound                = { nsg = "container_apps", priority = 110, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = "AzureActiveDirectory", port = "443", description = "Managed identity tokens." }
    AllowContainerRegistryHttpsOutbound      = { nsg = "container_apps", priority = 111, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = "AzureContainerRegistry", port = "443", description = "Image pull from the shared registry (public endpoint, Entra-only: lab compromise)." }
    AllowStorageRegionHttpsOutbound          = { nsg = "container_apps", priority = 112, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = local.storage_service_tags[var.location], port = "443", description = "Image layers of a registry without a private endpoint." }
    AllowMicrosoftContainerRegistryOutbound  = { nsg = "container_apps", priority = 113, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = "MicrosoftContainerRegistry", port = "443", description = "Container Apps system containers." }
    AllowFrontDoorFirstPartyHttpsOutbound    = { nsg = "container_apps", priority = 114, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = "AzureFrontDoor.FirstParty", port = "443", description = "Dependency of the Microsoft Container Registry." }
    AllowAzureMonitorHttpsOutbound           = { nsg = "container_apps", priority = 115, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = "AzureMonitor", port = "443", description = "App Insights telemetry over public ingestion (lab compromise: no AMPLS)." }
    AllowAzureDnsOutbound                    = { nsg = "container_apps", priority = 120, direction = "Outbound", access = "Allow", protocol = "*", source = local.aca, destination = "168.63.129.16/32", port = "53", description = "Azure DNS (TCP and UDP); never deny it." }
    AllowIntraSubnetOutbound                 = { nsg = "container_apps", priority = 130, direction = "Outbound", access = "Allow", protocol = "*", source = local.aca, destination = local.aca, port = "*", description = "Container Apps infrastructure inside the subnet." }
    DenyInternetOutbound                     = { nsg = "container_apps", priority = 4000, direction = "Outbound", access = "Deny", protocol = "*", source = "*", destination = "Internet", port = "*", description = "No Internet beyond the service tags above." }
    # --- nsg-aca, inbound ---
    AllowAzureLoadBalancerInbound = { nsg = "container_apps", priority = 100, direction = "Inbound", access = "Allow", protocol = "Tcp", source = "AzureLoadBalancer", destination = local.aca, port = "30000-32767", description = "Health probes of the environment's internal load balancer." }
    # --- nsg-pe (reserved subnet), inbound ---
    AllowContainerAppsHttpsInbound = { nsg = "private_endpoints", priority = 100, direction = "Inbound", access = "Allow", protocol = "Tcp", source = local.aca, destination = var.subnet_private_endpoints_cidr, port = "443", description = "Only the workload's agents reach its own private endpoints." }
    DenyAllInbound                 = { nsg = "private_endpoints", priority = 4000, direction = "Inbound", access = "Deny", protocol = "*", source = "*", destination = "*", port = "*", description = "Nothing else reaches the private endpoints, even by IP." }
  }
}

resource "azurerm_network_security_rule" "this" {
  for_each = local.nsg_rules

  name                        = each.key
  description                 = each.value.description
  resource_group_name         = var.resource_group_name
  network_security_group_name = each.value.nsg == "container_apps" ? azurerm_network_security_group.container_apps.name : azurerm_network_security_group.private_endpoints.name
  priority                    = each.value.priority
  direction                   = each.value.direction
  access                      = each.value.access
  protocol                    = each.value.protocol
  source_port_range           = "*"
  destination_port_range      = each.value.port
  source_address_prefix       = each.value.source
  destination_address_prefix  = each.value.destination
}

resource "azurerm_subnet_network_security_group_association" "container_apps" {
  subnet_id                 = azurerm_subnet.container_apps.id
  network_security_group_id = azurerm_network_security_group.container_apps.id
}

resource "azurerm_subnet_network_security_group_association" "private_endpoints" {
  subnet_id                 = azurerm_subnet.private_endpoints.id
  network_security_group_id = azurerm_network_security_group.private_endpoints.id
}

# The landing zone's attachment (aiplz-gateway-config stacks/landing-zone) creates the landing zone -> hub peering
# and the DNS links on this VNet, once per landing zone. Its rights on the Key Vault come from aiplz-platform/bootstrap
# (ADR-053), never from this module: a workload team's delegation never includes them.
resource "azurerm_role_assignment" "gateway_config_network_contributor" {
  scope                = azurerm_virtual_network.this.id
  role_definition_name = "Network Contributor"
  principal_id         = var.gateway_config_principal_id
  principal_type       = "ServicePrincipal"
  description          = "aiplz-gateway-config landing-zone attachment: peering to the hub and the DNS links (ADR-015, ADR-052, ADR-053)."
}
