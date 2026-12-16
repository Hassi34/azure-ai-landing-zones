# =============================================================================
# network-hub: the AI hub VNet of one environment (guide page 04). Two subnets, two NSGs with standalone rules,
# two application security groups (a third for the optional de-identification service, ADR-048). The optional usage
# pipeline (ADR-051) adds snet-func, its NSG and the Event Hubs private endpoint's ASG. ASGs keep nsg-pe valid
# although the gateway's private endpoint gets a new IP at every lab-up (the gateway stack joins it again).
# =============================================================================

resource "azurerm_virtual_network" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  address_space       = [var.address_space]
  tags                = var.tags
}

resource "azurerm_subnet" "apim_outbound" {
  name                 = var.subnets.apim_outbound.name
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.this.name
  address_prefixes     = [var.subnets.apim_outbound.address_prefix]

  # Lab compromise "Egress control" (ADR-013): Microsoft requires outbound 443 to AzureKeyVault for v2 VNet
  # integration and the lab has no NAT gateway or firewall, so default outbound access stays on; nsg-apim-out denies
  # the rest of the Internet.
  # verify on the first deployment: whether APIM v2 integration brings its own egress, so this could be false.
  default_outbound_access_enabled = true

  delegation {
    name = "Microsoft.Web.serverFarms"

    service_delegation {
      name    = "Microsoft.Web/serverFarms"
      actions = ["Microsoft.Network/virtualNetworks/subnets/action"]
    }
  }
}

resource "azurerm_subnet" "private_endpoints" {
  name                 = var.subnets.private_endpoints.name
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.this.name
  address_prefixes     = [var.subnets.private_endpoints.address_prefix]

  # Private endpoints need no egress. Network policies on: without them nsg-pe would not apply to the endpoints.
  default_outbound_access_enabled   = false
  private_endpoint_network_policies = "Enabled"
}

# The usage ledger function's outbound VNet integration (ADR-051), only with the usage pipeline. Flex Consumption
# needs a subnet of its own delegated to Microsoft.App/environments (learn.microsoft.com/azure/azure-functions/
# flex-consumption-how-to). Its storage account admits this subnet through the Microsoft.Storage service endpoint.
# Lab compromise "Egress control" (ADR-013), as snet-apim-out: the Logs Ingestion API and Entra are public endpoints
# and the lab has no NAT gateway or firewall, so default outbound access stays on; nsg-func denies the rest.
resource "azurerm_subnet" "functions" {
  count = var.subnets.functions == null ? 0 : 1

  name                            = var.subnets.functions.name
  resource_group_name             = var.resource_group_name
  virtual_network_name            = azurerm_virtual_network.this.name
  address_prefixes                = [var.subnets.functions.address_prefix]
  default_outbound_access_enabled = true

  service_endpoint {
    service = "Microsoft.Storage"
  }

  delegation {
    name = "Microsoft.App.environments"

    service_delegation {
      name    = "Microsoft.App/environments"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

resource "azurerm_application_security_group" "this" {
  for_each = local.application_security_group_names

  name                = each.value
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

resource "azurerm_network_security_group" "this" {
  for_each = { for k, name in var.network_security_group_names : k => name if name != null && (k != "functions" || var.subnets.functions != null) }

  name                = each.value
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

locals {
  apim_out = var.subnets.apim_outbound.address_prefix
  pe       = var.subnets.private_endpoints.address_prefix

  application_security_group_names = { for k, name in var.application_security_group_names : k => name if name != null }

  # name => rule (data.py NSG + Microsoft's requirements, brief §5.10). destination_asg names an ASG key instead of
  # a prefix.
  nsg_rules = {
    # --- nsg-apim-out (outbound; inbound rules do not apply to VNet integration) ---
    AllowFoundryPrivateEndpointHttpsOutbound = { nsg = "apim_outbound", priority = 100, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = local.pe, destination_asg = null, ports = ["443"], description = "APIM -> Foundry private endpoint (models and Content Safety on the same account)." }
    AllowAzureKeyVaultHttpsOutbound          = { nsg = "apim_outbound", priority = 110, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = "AzureKeyVault", destination_asg = null, ports = ["443"], description = "Required by Microsoft for APIM v2 VNet integration." }
    # verify on the first deployment: whether the gateway sends token-validation metadata and managed identity calls
    # through the integration subnet.
    AllowEntraIdHttpsOutbound = { nsg = "apim_outbound", priority = 120, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = "AzureActiveDirectory", destination_asg = null, ports = ["443"], description = "validate-azure-ad-token metadata and managed identity tokens." }
    # verify on the first deployment: whether App Insights ingestion from the gateway uses the integration subnet.
    AllowAzureMonitorHttpsOutbound = { nsg = "apim_outbound", priority = 130, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = "AzureMonitor", destination_asg = null, ports = ["443"], description = "App Insights telemetry (lab compromise: public ingestion, no AMPLS)." }
    DenyInternetOutbound           = { nsg = "apim_outbound", priority = 4000, direction = "Outbound", access = "Deny", protocol = "*", source = "*", destination = "Internet", destination_asg = null, ports = ["*"], description = "Nothing else leaves through the integration subnet." }
    # --- nsg-pe (inbound) ---
    AllowAppsToApimPrivateEndpointHttpsInbound    = { nsg = "private_endpoints", priority = 100, direction = "Inbound", access = "Allow", protocol = "Tcp", source = var.app_address_range, destination = null, destination_asg = "apim_private_endpoint", ports = ["443"], description = "Apps of this environment call the gateway." }
    AllowApimToFoundryPrivateEndpointHttpsInbound = { nsg = "private_endpoints", priority = 110, direction = "Inbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = null, destination_asg = "foundry_private_endpoint", ports = ["443"], description = "Only the gateway reaches the models." }
    DenyAllInbound                                = { nsg = "private_endpoints", priority = 4000, direction = "Inbound", access = "Deny", protocol = "*", source = "*", destination = "*", destination_asg = null, ports = ["*"], description = "Nothing else reaches the private endpoints, even by IP." }
  }
  # The optional de-identification service (ADR-048): only the gateway calls it, as it calls the models.
  deid_rules = contains(keys(local.application_security_group_names), "deid_private_endpoint") ? {
    AllowApimToDeidPrivateEndpointHttpsInbound = { nsg = "private_endpoints", priority = 120, direction = "Inbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = null, destination_asg = "deid_private_endpoint", ports = ["443"], description = "Only the gateway reaches the de-identification service (PII step, detector deid)." }
  } : {}

  # The optional usage pipeline (ADR-051): the gateway sends usage events to the Event Hubs private endpoint and the
  # usage ledger function (snet-func) reads them; nobody else reaches it. Event Hubs speaks AMQP on 5671-5672 and
  # HTTPS on 443 (443 is also needed for tokens when AMQP is used: event-hubs troubleshooting-guide); Microsoft does
  # not document which one APIM's logger uses, so both are open.
  # verify on the first deployment: which ports the logger and the function use (NSG flow logs), then narrow.
  usage_rules = contains(keys(local.application_security_group_names), "eventhub_private_endpoint") && var.subnets.functions != null ? {
    AllowEventHubsPrivateEndpointOutbound           = { nsg = "apim_outbound", priority = 140, direction = "Outbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = null, destination_asg = "eventhub_private_endpoint", ports = ["443", "5671-5672"], description = "APIM -> Event Hubs private endpoint (usage events, log-to-eventhub)." }
    AllowApimToEventHubsPrivateEndpointInbound      = { nsg = "private_endpoints", priority = 130, direction = "Inbound", access = "Allow", protocol = "Tcp", source = local.apim_out, destination = null, destination_asg = "eventhub_private_endpoint", ports = ["443", "5671-5672"], description = "Only the gateway sends usage events." }
    AllowFunctionsToEventHubsPrivateEndpointInbound = { nsg = "private_endpoints", priority = 140, direction = "Inbound", access = "Allow", protocol = "Tcp", source = var.subnets.functions.address_prefix, destination = null, destination_asg = "eventhub_private_endpoint", ports = ["443", "5671-5672"], description = "Only the usage ledger function reads them." }
    # --- nsg-func (outbound; Flex Consumption routes all of the function's outbound traffic through snet-func)
    AllowFunctionsEventHubsOutbound    = { nsg = "functions", priority = 100, direction = "Outbound", access = "Allow", protocol = "Tcp", source = var.subnets.functions.address_prefix, destination = null, destination_asg = "eventhub_private_endpoint", ports = ["443", "5671-5672"], description = "Function -> Event Hubs private endpoint (the trigger)." }
    AllowFunctionsStorageOutbound      = { nsg = "functions", priority = 110, direction = "Outbound", access = "Allow", protocol = "Tcp", source = var.subnets.functions.address_prefix, destination = "Storage", destination_asg = null, ports = ["443"], description = "Function -> its storage account (service endpoint): host state, checkpoints, deployment package." }
    AllowFunctionsAzureMonitorOutbound = { nsg = "functions", priority = 120, direction = "Outbound", access = "Allow", protocol = "Tcp", source = var.subnets.functions.address_prefix, destination = "AzureMonitor", destination_asg = null, ports = ["443"], description = "Logs Ingestion API (AiplzUsage_CL) and App Insights (lab compromise: public ingestion, no AMPLS)." }
    AllowFunctionsEntraIdOutbound      = { nsg = "functions", priority = 130, direction = "Outbound", access = "Allow", protocol = "Tcp", source = var.subnets.functions.address_prefix, destination = "AzureActiveDirectory", destination_asg = null, ports = ["443"], description = "Managed identity tokens." }
    DenyFunctionsInternetOutbound      = { nsg = "functions", priority = 4000, direction = "Outbound", access = "Deny", protocol = "*", source = "*", destination = "Internet", destination_asg = null, ports = ["*"], description = "Nothing else leaves snet-func." }
    DenyFunctionsAllInbound            = { nsg = "functions", priority = 4000, direction = "Inbound", access = "Deny", protocol = "*", source = "*", destination = "*", destination_asg = null, ports = ["*"], description = "The function has no inbound traffic through its integration subnet." }
  } : {}
}

resource "azurerm_network_security_rule" "this" {
  for_each = merge(local.nsg_rules, local.deid_rules, local.usage_rules)

  name                                       = each.key
  description                                = each.value.description
  resource_group_name                        = var.resource_group_name
  network_security_group_name                = azurerm_network_security_group.this[each.value.nsg].name
  priority                                   = each.value.priority
  direction                                  = each.value.direction
  access                                     = each.value.access
  protocol                                   = each.value.protocol
  source_port_range                          = "*"
  destination_port_range                     = length(each.value.ports) == 1 ? each.value.ports[0] : null
  destination_port_ranges                    = length(each.value.ports) > 1 ? each.value.ports : null
  source_address_prefix                      = each.value.source
  destination_address_prefix                 = each.value.destination
  destination_application_security_group_ids = each.value.destination_asg == null ? null : [azurerm_application_security_group.this[each.value.destination_asg].id]
}

resource "azurerm_subnet_network_security_group_association" "apim_outbound" {
  subnet_id                 = azurerm_subnet.apim_outbound.id
  network_security_group_id = azurerm_network_security_group.this["apim_outbound"].id
}

resource "azurerm_subnet_network_security_group_association" "private_endpoints" {
  subnet_id                 = azurerm_subnet.private_endpoints.id
  network_security_group_id = azurerm_network_security_group.this["private_endpoints"].id
}

resource "azurerm_subnet_network_security_group_association" "functions" {
  count = var.subnets.functions == null ? 0 : 1

  subnet_id                 = azurerm_subnet.functions[0].id
  network_security_group_id = azurerm_network_security_group.this["functions"].id
}
