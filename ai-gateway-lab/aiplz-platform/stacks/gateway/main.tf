# =============================================================================
# stacks/gateway: the environment's AI gateway (APIM Standard v2) with its private endpoint, telemetry, identity
# roles and the named values gateway-config reads (guide page 05). This whole state is the gateway's on/off switch:
# lab-up applies it (pass 1 opens, pass 2 closes, ADR-035), lab-down destroys it (ADR-025).
# foundry_agents_enabled (ADR-050) keeps public access on after pass 2: Foundry prompt agents call the gateway from
# Microsoft's managed agent inference plane, which no private endpoint reaches. The private endpoint stays, and
# aiplz-gateway-config's /openai answers only the platform's network; /foundry/openai needs a token and a gateway key.
# usage_pipeline_enabled (ADR-051) adds the Event Hubs logger usage-eventhub-logger and the identity's sender role on
# the monitoring stack's event hub; aiplz-gateway-config's usage event fragment writes through it.
# =============================================================================

module "apim_gateway" {
  source = "../../modules/apim-gateway"

  name                = local.names.apim
  resource_group_name = data.azurerm_resource_group.gateway.name
  location            = var.location
  subscription_id     = var.subscription_id
  sku_name            = var.apim_sku_name
  publisher_name      = var.apim_publisher_name
  publisher_email     = var.apim_publisher_email

  outbound_subnet_id = data.azurerm_subnet.apim_outbound.id
  private_endpoint = {
    name                          = local.names.apim_private_endpoint
    subnet_id                     = data.azurerm_subnet.private_endpoints.id
    private_dns_zone_id           = data.azurerm_private_dns_zone.apim_gateway.id
    application_security_group_id = data.azurerm_application_security_group.apim_private_endpoint.id
  }
  public_network_access_enabled = var.apim_public_network_access_enabled || var.foundry_agents_enabled

  application_insights_id                = data.azurerm_application_insights.this.id
  application_insights_connection_string = data.azurerm_application_insights.this.connection_string
  log_analytics_workspace_id             = data.azapi_resource.log_analytics_workspace.id
  logger_name                            = local.names.apim_logger

  named_values = {
    environment           = var.environment
    tenant_id             = var.tenant_id
    gateway_app_client_id = data.azuread_application.gateway.client_id
    gateway_audience      = local.names.gateway_audience
  }

  foundry_account_id = data.azapi_resource.foundry_account.id
  deid_service_id    = one(data.azapi_resource.deid[*].id)
  usage_event_hub = var.usage_pipeline_enabled ? {
    id             = data.azapi_resource.usage_event_hub[0].id
    name           = local.names.usage_pipeline.event_hub
    namespace_host = "${local.names.usage_pipeline.event_hubs_namespace}.servicebus.windows.net"
  } : null
  usage_logger_name           = local.names.usage_pipeline.apim_logger
  gateway_config_principal_id = var.gateway_config_principal_id
  tags                        = local.tags
}
