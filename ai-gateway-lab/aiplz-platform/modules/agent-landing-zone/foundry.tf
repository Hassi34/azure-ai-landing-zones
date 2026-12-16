# =============================================================================
# Foundry agents (ADR-050, ADR-052): Foundry Agent Service v2 prompt agents that use the platform's models through the
# gateway. New Microsoft Foundry only: one Foundry resource per landing zone (Microsoft.CognitiveServices/accounts, kind
# AIServices, project management on), created with the workload's first Foundry agent, and one Foundry project per
# Foundry agent as its child (Foundry's planning guidance: one Foundry resource per workload, typically one project per
# use case); no Azure ML hub or workspace anywhere. Each project's connection to the gateway belongs to the project's
# onboarding state in aiplz-gateway-config (ADR-053).
#   learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway (connected models, Agents v2 prompt agents)
#   learn.microsoft.com/azure/foundry/agents/environment-setup (basic and standard setup, roles)
#
# No model deployments: every model call goes to the gateway's /foundry/openai entrance, from Microsoft's managed agent
# inference plane, with each project's managed identity; the gateway's caller registry, model allow-list, token limit,
# PII step and masked traces apply per project (aiplz-gateway-config, onboarding kind foundry-project).
# No App Insights connection either (PHI-safe default): with one, Foundry's server-side tracing records user input,
# model input and output and tool arguments and results in clear text, with no content switch. The gateway's masked
# traces are the record. To trace the agents anyway, connect App Insights to a project and keep the content table
# (AppGenAIContent) protected: Privileged Monitoring Data Reader only (README).
# =============================================================================

locals {
  foundry  = length(local.foundry_agents) > 0
  standard = local.foundry && var.foundry_setup == "standard"
}

# The Foundry resource. Its own endpoint (portal, SDK, test T12) is public but closed by networkAcls: only
# allowed_ip_ranges and trusted Azure services get in, which keeps Azure Policy 037eea7a (deny unless public access is
# disabled or the default action is Deny, ADR-036) satisfied. The basic setup has no private networking, and the agents'
# model traffic never touches this endpoint: it goes from the managed inference plane to the gateway. One resource for
# every Foundry agent of the landing zone: when injected into a VNet, each Foundry resource needs its own agent subnet,
# so one per workload keeps that to one subnet.
# verify on the first deployment: the agent service works behind these network rules (T12).
resource "azurerm_cognitive_account" "foundry" {
  #checkov:skip=CKV2_AZURE_22:Lab compromise "Secrets" (ADR-013): no Key Vault, so Microsoft-managed keys; the standard setup keeps agent state in our own stores.
  #checkov:skip=CKV_AZURE_134:Public endpoint closed by networkAcls (Deny, allowed_ip_ranges only, ADR-050): the basic setup has no private networking.
  count = local.foundry ? 1 : 0

  name                       = local.names.foundry_account
  location                   = var.location
  resource_group_name        = var.resource_group_name
  kind                       = "AIServices"
  sku_name                   = "S0"
  custom_subdomain_name      = local.names.foundry_account
  project_management_enabled = true
  local_auth_enabled         = false # Azure Policy 71ef260a (ADR-036): Entra ID only
  tags                       = local.tags

  public_network_access_enabled = true
  network_acls {
    default_action = "Deny"
    bypass         = "AzureServices"
    ip_rules       = var.foundry.allowed_ip_ranges
  }

  identity {
    type = "SystemAssigned"
  }
}

# One Foundry project per Foundry agent: the unit of agents, identity and access. Its system-assigned identity is the
# caller the gateway admits (onboarding kind foundry-project), so each agent keeps its own limits and model allow-list.
# api-version 2026-07-15-preview carries capabilitySettings (standard setup).
resource "azapi_resource" "foundry_project" {
  for_each = local.foundry_agents

  type      = "Microsoft.CognitiveServices/accounts/projects@2026-07-15-preview"
  parent_id = azurerm_cognitive_account.foundry[0].id
  name      = local.agent_names[each.key].foundry_project
  location  = var.location
  tags      = local.agent_tags[each.key]

  identity {
    type = "SystemAssigned"
  }

  body = {
    properties = {
      displayName = local.agent_names[each.key].foundry_project
      description = "Foundry Agent Service prompt agents of ${each.key} in ${local.base} (${var.environment}); models through the AI gateway (ADR-050)."
    }
  }

  response_export_values = ["properties.endpoints"]
}

# Each project's connection to the gateway (category ApiManagement, authType ProjectManagedIdentity with the gateway
# app's audience, its static model list) is NOT here: it carries the project's gateway key (ADR-053), so the state that
# reads the key writes the connection, as AI Citadel's access contract does. aiplz-gateway-config's onboarding state
# (kind foundry-project) creates it on each project above, named local.names.foundry_gateway_connection (aiplz-gateway),
# with the key in a write-only body; agents name a model <connection>/<deployment>, for example aiplz-gateway/gpt-5-mini.
# One resource, one owner: a PUT from this module would drop the key the onboarding state wrote.

locals {
  foundry_principal_ids = { for name, p in azapi_resource.foundry_project : name => p.identity[0].principal_id }
}
