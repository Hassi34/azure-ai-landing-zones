# Workload resource group and the subnets inside the vended /22 (ai-platform ADR-0021, ADR-0152;
# platform ADR-0082). Subnets come from the shared subnet-baseline module: subnet + its own NSG (in the
# workload resource group, so the apply identity needs only Network Contributor on the VNet) + the vended
# route table. No DNS, peering or address space changes here.

resource "azurerm_resource_group" "this" {
  count = var.resource_group.create ? 1 : 0

  name     = local.names.resource_group
  location = var.location
  tags     = local.tags
}

data "azurerm_resource_group" "existing" {
  count = var.resource_group.create ? 0 : 1

  name = local.names.resource_group
}

locals {
  resource_group_name = local.names.resource_group
  resource_group_id   = var.resource_group.create ? azurerm_resource_group.this[0].id : data.azurerm_resource_group.existing[0].id

  vnet_prefix = data.azapi_resource.virtual_network.output.properties.addressSpace.addressPrefixes[0]
  vnet_is_22  = endswith(local.vnet_prefix, "/22")

  # Default layout of x.y.z.0/22 (platform ADR-0082).
  default_prefixes = {
    agent             = local.vnet_is_22 ? cidrsubnet(local.vnet_prefix, 2, 0) : null  # z.0/24
    container_apps    = local.vnet_is_22 ? cidrsubnet(local.vnet_prefix, 2, 1) : null  # z+1.0/24
    private_endpoints = local.vnet_is_22 ? cidrsubnet(local.vnet_prefix, 3, 4) : null  # z+2.0/25
    acr_tasks         = local.vnet_is_22 ? cidrsubnet(local.vnet_prefix, 5, 20) : null # z+2.128/27
  }

  subnet_definitions = {
    agent = {
      enabled    = true
      prefix_key = "agent"
      # Foundry Agent Service network injection needs a delegated subnet used by one account only.
      delegation  = "Microsoft.App/environments"
      pe_policies = "Disabled"
    }
    pe = {
      enabled     = true
      prefix_key  = "private_endpoints"
      delegation  = null
      pe_policies = "Enabled" # NSG and route table apply to private endpoint traffic
    }
    aca = {
      enabled     = var.enable_container_apps
      prefix_key  = "container_apps"
      delegation  = "Microsoft.App/environments"
      pe_policies = "Disabled"
    }
    acr = {
      enabled     = var.acr_tasks_agent_pool.enabled
      prefix_key  = "acr_tasks"
      delegation  = null
      pe_policies = "Disabled"
    }
  }

  subnets = {
    for key, s in local.subnet_definitions : key => merge(s, {
      name   = local.subnet_names[key]
      prefix = coalesce(var.subnet_address_prefixes[s.prefix_key], local.default_prefixes[s.prefix_key], "0.0.0.0/32")
    }) if s.enabled
  }
}

module "subnet" {
  source   = "../../zava-platform/modules/subnet-baseline"
  for_each = local.subnets

  name               = each.value.name
  virtual_network_id = var.virtual_network_id
  address_prefix     = each.value.prefix
  location           = var.location
  route_table_id     = var.route_table_id
  delegation         = each.value.delegation

  network_security_group = {
    resource_group_id = local.resource_group_id
    # Azure's default rules already deny inbound internet traffic; egress goes to the hub firewall via the
    # route table, where the landing zone's allow-list lives (platform ADR-0037, ADR-0038).
    security_rules = {}
  }

  private_endpoint_network_policies = each.value.pe_policies
  default_outbound_access_enabled   = false

  tags             = local.tags
  enable_telemetry = var.enable_telemetry
}

locals {
  subnet_ids = { for key, s in module.subnet : key => s.subnet_id }
}
