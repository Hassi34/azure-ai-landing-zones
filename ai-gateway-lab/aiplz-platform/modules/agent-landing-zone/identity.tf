# Each container agent has its own user-assigned identity (ADR-052): the gateway caller (its object ID goes into the
# agent's onboarding file), which also pulls the agent's image. Several agents share the landing zone, never an
# identity, so the gateway's caller registry, model allow-list and token limit stay per agent.
# The probe identity is the landing zone's and is never onboarded: test T4 uses it to prove a non-onboarded caller
# gets 403.
resource "azurerm_user_assigned_identity" "agent" {
  for_each = local.container_agents

  name                = local.agent_names[each.key].identity
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = local.agent_tags[each.key]
}

resource "azurerm_user_assigned_identity" "probe" {
  name                = local.names.probe_identity
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = local.tags
}

resource "azurerm_role_assignment" "agent_acr_pull" {
  for_each = local.container_agents

  scope                = var.registry_id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.agent[each.key].principal_id
  principal_type       = "ServicePrincipal"
  description          = "${local.agent_names[each.key].identity} pulls the image of ${each.key} (ADR-012)."
}
