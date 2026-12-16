# =============================================================================
# How platform finds the network (review 7.5.3.1).
#   greenfield         subnets and private DNS zones of stacks/network, by name.
#   alz_spoke          Zava: the vended spoke's subnets by name (`network` = null), or the
#                      explicit `network` object.
#   byo                the explicit `network` object.
# Everything else reads local.network.
# =============================================================================

locals {
  greenfield_subnets = !local.greenfield ? {} : merge(
    { pe = local.names.subnet_pe },
    local.apim_cfg.vnet_mode != "none" ? { apim = local.names.subnet_apim } : {},
    var.usage_pipeline.logic_app.hosting == "workflow_standard" ? { logic_app = local.names.subnet_logic_app } : {},
    var.foundry.enabled && var.foundry.network_injection_enabled ? { agent = local.names.subnet_agent } : {},
  )
}

data "azurerm_virtual_network" "greenfield" {
  count               = local.greenfield ? 1 : 0
  name                = local.names.virtual_network
  resource_group_name = local.names.resource_group
}

data "azurerm_subnet" "greenfield" {
  for_each             = local.greenfield_subnets
  name                 = each.value
  virtual_network_name = local.names.virtual_network
  resource_group_name  = local.names.resource_group
}

data "azurerm_private_dns_zone" "greenfield" {
  # The Logic App zone exists only when stacks/network was told to create it
  # (private_dns.logic_app_zone = true), the oms / ods / agentsvc zones only with
  # private_dns.link_monitor_zone = true.
  for_each = !local.greenfield ? {} : merge(
    module.naming.private_dns_zones,
    local.usage_cfg.logic_app.private_endpoint ? module.naming.private_dns_optional_zones : {},
    var.monitoring.private_link_scope ? module.naming.private_dns_monitor_zones : {},
  )
  name                = each.value
  resource_group_name = local.names.resource_group
}

# alz_spoke without a `network` object (Zava, ai-platform ADR-0101): the subnets stacks/network
# added to the vended spoke, found by name; private endpoint DNS records come from Azure Policy
# (platform ADR-0039, ADR-0073), so no zone IDs are needed.
locals {
  spoke_lookup = var.network_mode == "alz_spoke" && var.network == null
  spoke_subnets = !local.spoke_lookup ? {} : merge(
    { pe = local.names.subnet_pe },
    local.apim_cfg.vnet_mode != "none" ? { apim = local.names.subnet_apim } : {},
    var.usage_pipeline.logic_app.hosting == "workflow_standard" ? { logic_app = local.names.subnet_logic_app } : {},
    var.foundry.enabled && var.foundry.network_injection_enabled ? { agent = local.names.subnet_agent } : {},
  )
}

data "azurerm_virtual_network" "spoke" {
  count               = local.spoke_lookup ? 1 : 0
  name                = local.names.virtual_network
  resource_group_name = local.names.network_resource_group
}

data "azurerm_subnet" "spoke" {
  for_each             = local.spoke_subnets
  name                 = each.value
  virtual_network_name = local.names.virtual_network
  resource_group_name  = local.names.network_resource_group
}

locals {
  network = local.greenfield ? {
    vnet_id = data.azurerm_virtual_network.greenfield[0].id
    subnet_ids = {
      pe        = data.azurerm_subnet.greenfield["pe"].id
      apim      = try(data.azurerm_subnet.greenfield["apim"].id, null)
      logic_app = try(data.azurerm_subnet.greenfield["logic_app"].id, null)
      agent     = try(data.azurerm_subnet.greenfield["agent"].id, null)
    }
    private_dns_zone_ids = { for k, z in data.azurerm_private_dns_zone.greenfield : k => z.id }
    # Greenfield has no DINE policy: Terraform binds every zone.
    dns_zone_groups_managed_by_policy = false
    } : local.spoke_lookup ? {
    vnet_id = data.azurerm_virtual_network.spoke[0].id
    subnet_ids = {
      pe        = data.azurerm_subnet.spoke["pe"].id
      apim      = try(data.azurerm_subnet.spoke["apim"].id, null)
      logic_app = try(data.azurerm_subnet.spoke["logic_app"].id, null)
      agent     = try(data.azurerm_subnet.spoke["agent"].id, null)
    }
    private_dns_zone_ids              = {}
    dns_zone_groups_managed_by_policy = true
  } : var.network

  zone_ids = local.network.private_dns_zone_ids
}
