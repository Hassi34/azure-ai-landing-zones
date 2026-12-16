# =============================================================================
# stacks/ai-services: the environment's Foundry account, its model deployments and its private endpoint
# (guide pages 03-05), and with deid_enabled the optional de-identification service (ADR-048). Kept by lab-down: the
# account costs nothing idle and the gateway reaches it again at lab-up.
# =============================================================================

data "azurerm_resource_group" "ai_services" {
  name = local.names.resource_groups.ai_services
}

# --- what stacks/network and stacks/monitoring created, found by name ---------------------------------------

data "azurerm_subnet" "private_endpoints" {
  name                 = local.names.subnets.private_endpoints
  virtual_network_name = local.names.hub_virtual_network
  resource_group_name  = local.names.resource_groups.network
}

data "azurerm_private_dns_zone" "foundry" {
  for_each = toset(["cognitive_services", "openai", "ai_services"])

  name                = module.naming.private_dns_zones[each.key]
  resource_group_name = local.names.resource_groups.network
}

data "azurerm_application_security_group" "foundry_private_endpoint" {
  name                = local.names.application_security_groups.foundry_private_endpoint
  resource_group_name = local.names.resource_groups.network
}

# azapi, not azurerm: the azurerm workspace data source reads the shared keys, which the read-only plan identity
# (Reader) may not; a plain GET needs nothing more than Reader.
data "azapi_resource" "log_analytics_workspace" {
  type        = "Microsoft.OperationalInsights/workspaces@2023-09-01"
  resource_id = "/subscriptions/${var.subscription_id}/resourceGroups/${local.names.resource_groups.monitoring}/providers/Microsoft.OperationalInsights/workspaces/${local.names.log_analytics_workspace}"
}

module "foundry" {
  source = "../../modules/foundry"

  name                = local.names.foundry_account
  resource_group_name = data.azurerm_resource_group.ai_services.name
  location            = var.location
  deployments         = var.model_deployments

  private_endpoint = {
    name                          = local.names.foundry_private_endpoint
    subnet_id                     = data.azurerm_subnet.private_endpoints.id
    private_dns_zone_ids          = [for k in ["cognitive_services", "openai", "ai_services"] : data.azurerm_private_dns_zone.foundry[k].id]
    application_security_group_id = data.azurerm_application_security_group.foundry_private_endpoint.id
  }

  log_analytics_workspace_id = data.azapi_resource.log_analytics_workspace.id
  tags                       = local.tags
}

# --- the optional de-identification service (ADR-048): off in the lab ------------------------------------------

data "azurerm_virtual_network" "hub" {
  count = var.deid_enabled ? 1 : 0

  name                = local.names.hub_virtual_network
  resource_group_name = local.names.resource_groups.network
}

data "azurerm_application_security_group" "deid_private_endpoint" {
  count = var.deid_enabled ? 1 : 0

  name                = local.names.application_security_groups.deid_private_endpoint
  resource_group_name = local.names.resource_groups.network
}

module "deid" {
  source = "../../modules/deid-service"
  count  = var.deid_enabled ? 1 : 0

  name                = local.names.deid_service
  resource_group_name = data.azurerm_resource_group.ai_services.name
  resource_group_id   = data.azurerm_resource_group.ai_services.id
  location            = var.location

  private_endpoint = {
    name                          = local.names.deid_private_endpoint
    subnet_id                     = data.azurerm_subnet.private_endpoints.id
    application_security_group_id = data.azurerm_application_security_group.deid_private_endpoint[0].id
  }

  private_dns_zone_resource_group_name = local.names.resource_groups.network
  hub_virtual_network_id               = data.azurerm_virtual_network.hub[0].id
  hub_dns_link_name                    = local.names.hub_dns_link
  tags                                 = local.tags
}
