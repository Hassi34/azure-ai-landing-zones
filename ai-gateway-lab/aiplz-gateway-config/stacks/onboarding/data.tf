# Owned by aiplz-platform and found by deterministic name (modules/naming). No VNet here: the landing zone the agent
# runs in is attached by stacks/landing-zone (ADR-052).

data "azurerm_api_management" "this" {
  name                = local.names.apim
  resource_group_name = local.names.resource_groups.gateway
}
