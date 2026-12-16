# The landing zone itself comes from the platform's template, pinned to a release tag (brief 5.7): ONE landing zone for
# the workload's agents (aiplz-platform ADR-052): VNet, snet-aca and snet-pe, nsg-aca, the probe identity, Network
# Contributor for the gateway-config apply identity, the landing zone's Log Analytics workspace, the internal Container
# Apps environment while the runtime is on, the telemetry contract (telemetry_env, aiplz-platform ADR-049) and, with a
# Foundry agent, the landing zone's Foundry resource (aiplz-platform ADR-050). Per agent it creates the gateway caller:
# a container agent's user-assigned identity (AcrPull on the registry, Monitoring Metrics Publisher on the platform App
# Insights), a Foundry agent's project with its connection to the gateway. This repository adds each container agent's
# Container App and smoke-test job (container-agents.tf).
module "landing_zone" {
  source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/agent-landing-zone?ref=v1.0.0"

  workload_code       = local.workload_code
  agents              = { for name, a in local.agents : name => { kind = a.kind, code = a.code, models = a.kind == "foundry" ? a.models : [] } }
  environment         = var.environment
  location            = var.location
  subscription_id     = var.subscription_id
  resource_group_name = local.names.resource_group

  address_space                 = var.address_space
  subnet_container_apps_cidr    = var.subnet_container_apps_cidr
  subnet_private_endpoints_cidr = var.subnet_private_endpoints_cidr
  gateway_subnet_cidr           = var.gateway_subnet_cidr

  registry_id                  = data.azurerm_container_registry.shared.id
  gateway_config_principal_id  = var.gateway_config_principal_id
  runtime_enabled              = var.runtime_enabled
  log_analytics_retention_days = var.log_analytics_retention_days
  application_insights = {
    id                = data.azurerm_application_insights.platform.id
    connection_string = data.azurerm_application_insights.platform.connection_string
  }

  # The landing zone's Foundry resource, only with a Foundry agent: its projects' prompt agents call the gateway's
  # /foundry/openai entrance with each project's managed identity and the project's gateway key, for the models each
  # agent's onboarding file allows. The project's connection to the gateway (target, audience, key) is created by the
  # project's onboarding state in aiplz-gateway-config, not here (aiplz-platform ADR-053).
  name_suffix   = var.name_suffix
  foundry_setup = var.foundry_setup
  foundry = length(local.foundry_agents) > 0 ? {
    allowed_ip_ranges = var.foundry_allowed_ip_ranges
  } : null

  tags = local.tags
}
