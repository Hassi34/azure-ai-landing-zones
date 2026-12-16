# modules/apim-gateway: the two-pass close (ADR-035), private endpoint, telemetry, named values, roles, rules.
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

mock_provider "azapi" {
  override_during = plan

  # Steady state: the service exists (pass 2 and every later run). Pass 1 is tested on its own below.
  mock_data "azapi_resource" {
    defaults = {
      exists = true
    }
  }
}

variables {
  name                = "apim-aiplz-dev-eus2-abc12"
  resource_group_name = "rg-aiplz-gw-dev-eus2"
  location            = "eastus2"
  subscription_id     = "00000000-0000-0000-0000-000000000002"
  publisher_name      = "AI platform team"
  publisher_email     = "ai-platform@example.com"
  outbound_subnet_id  = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-apim-out"
  private_endpoint = {
    name                          = "pe-apim-aiplz-dev"
    subnet_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
    private_dns_zone_id           = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.azure-api.net"
    application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-apim-pe-dev-eus2"
  }
  application_insights_id                = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/components/appi-aiplz-dev-eus2"
  application_insights_connection_string = "InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=https://eastus2-3.in.applicationinsights.azure.com/"
  log_analytics_workspace_id             = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
  foundry_account_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-aiplz-dev-eus2-abc12"
  gateway_config_principal_id            = "00000000-0000-0000-0000-00000000000a"
  named_values = {
    environment           = "dev"
    tenant_id             = "00000000-0000-0000-0000-000000000001"
    gateway_app_client_id = "00000000-0000-0000-0000-0000000000c1"
    gateway_audience      = "api://app-aigw-dev"
  }
}

# --- ADR-035: the two-pass close -------------------------------------------------------------

run "pass_1_creates_the_gateway_open" {
  command = plan

  override_data {
    target = data.azapi_resource.existing
    values = {
      exists = false
    }
  }

  # The check warns that a second apply is needed; in a test a failed check must be expected.
  expect_failures = [check.gateway_closed_after_this_apply]

  assert {
    condition     = azurerm_api_management.this.public_network_access_enabled == true && output.existed_before_apply == false
    error_message = "Pass 1: a new v2 service must be created with public access on (Azure refuses closed)."
  }

  assert {
    condition = (
      azurerm_api_management.this.sku_name == "StandardV2_1" &&
      azurerm_api_management.this.virtual_network_type == "External" &&
      azurerm_api_management.this.virtual_network_configuration[0].subnet_id == var.outbound_subnet_id &&
      azurerm_api_management.this.identity[0].type == "SystemAssigned"
    )
    error_message = "Standard v2, outbound VNet integration (External + snet-apim-out), system identity."
  }

  assert {
    condition     = azurerm_api_management.this.security[0].frontend_tls10_enabled == false && azurerm_api_management.this.security[0].backend_tls11_enabled == false
    error_message = "TLS 1.0/1.1 off."
  }
}

run "pass_2_closes_the_gateway" {
  command = plan

  assert {
    condition     = azurerm_api_management.this.public_network_access_enabled == false && output.existed_before_apply == true
    error_message = "Pass 2: an existing service gets the wanted value (closed)."
  }
}

run "an_existing_gateway_stays_open_only_on_request" {
  command = plan

  variables {
    public_network_access_enabled = true
  }

  assert {
    condition     = azurerm_api_management.this.public_network_access_enabled == true
    error_message = "public_network_access_enabled = true keeps it open (troubleshooting only)."
  }
}

# --- private endpoint, telemetry, named values, roles --------------------------------------

run "private_endpoint_in_snet_pe" {
  command = plan

  assert {
    condition = (
      azurerm_private_endpoint.gateway.name == "pe-apim-aiplz-dev" &&
      azurerm_private_endpoint.gateway.private_service_connection[0].subresource_names == tolist(["Gateway"]) &&
      azurerm_private_endpoint.gateway.private_dns_zone_group[0].private_dns_zone_ids == tolist([var.private_endpoint.private_dns_zone_id]) &&
      azurerm_private_endpoint_application_security_group_association.gateway.application_security_group_id == var.private_endpoint.application_security_group_id
    )
    error_message = "Inbound private endpoint: subresource Gateway (case-sensitive), zone privatelink.azure-api.net, joined to the APIM ASG."
  }
}

run "telemetry_logs_no_bodies" {
  command = plan

  assert {
    condition = (
      azurerm_api_management_logger.app_insights.name == "appi-logger" &&
      azurerm_api_management_logger.app_insights.application_insights[0].identity_client_id == "SystemAssigned"
    )
    error_message = "Logger appi-logger authenticates with the system identity (App Insights local auth is off)."
  }

  assert {
    condition = (
      azurerm_api_management_diagnostic.app_insights.identifier == "applicationinsights" &&
      azurerm_api_management_diagnostic.app_insights.metrics_enabled == true &&
      azurerm_api_management_diagnostic.app_insights.frontend_request[0].body_bytes == 0 &&
      azurerm_api_management_diagnostic.app_insights.frontend_response[0].body_bytes == 0 &&
      azurerm_api_management_diagnostic.app_insights.backend_request[0].body_bytes == 0 &&
      azurerm_api_management_diagnostic.app_insights.backend_response[0].body_bytes == 0 &&
      !contains(azurerm_api_management_diagnostic.app_insights.frontend_request[0].headers_to_log, "Authorization")
    )
    error_message = "Global diagnostic: metrics on (llm-emit-token-metric), no bodies, no Authorization header."
  }
  assert {
    condition = (
      [for m in azurerm_api_management_diagnostic.app_insights.frontend_request[0].data_masking[0].headers : "${m.mode}:${m.value}"] == ["Mask:api-key"] &&
      [for m in azurerm_api_management_diagnostic.app_insights.frontend_request[0].data_masking[0].query_params : "${m.mode}:${m.value}"] == ["Hide:api-key"] &&
      !contains(azurerm_api_management_diagnostic.app_insights.frontend_request[0].headers_to_log, "api-key")
    )
    error_message = "The gateway key never reaches the global diagnostic: header api-key masked (Azure allows only Mask for headers), not logged; query parameter hidden (ADR-053)."
  }

  assert {
    condition     = azurerm_monitor_diagnostic_setting.apim.log_analytics_workspace_id == var.log_analytics_workspace_id && azurerm_monitor_diagnostic_setting.apim.log_analytics_destination_type == "Dedicated"
    error_message = "Gateway logs go to the platform workspace, resource-specific tables."
  }

  assert {
    condition     = [for l in azurerm_monitor_diagnostic_setting.apim.enabled_log : l.category] == ["GatewayLogs"] && alltrue([for l in azurerm_monitor_diagnostic_setting.apim.enabled_log : l.category_group == null])
    error_message = "GatewayLogs only: GatewayLlmLogs (LLM message logging, possibly unmasked bodies) is never collected (ADR-040, ADR-049)."
  }

  assert {
    condition     = azurerm_api_management_diagnostic.app_insights.verbosity == "information" && azurerm_api_management_diagnostic.app_insights.http_correlation_protocol == "W3C"
    error_message = "information verbosity lets the masked content traces through; W3C joins them to the app's trace."
  }
}

run "a_leftover_diagnostic_setting_is_deleted_first" {
  command = plan

  override_resource {
    target          = azurerm_api_management.this
    override_during = plan
    values = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abc12"
      identity = {
        principal_id = "00000000-0000-0000-0000-0000000000a1"
        tenant_id    = "00000000-0000-0000-0000-000000000001"
      }
    }
  }

  assert {
    condition = (
      azapi_resource_action.clear_leftover_diagnostic_setting.method == "DELETE" &&
      azapi_resource_action.clear_leftover_diagnostic_setting.resource_id == "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abc12/providers/Microsoft.Insights/diagnosticSettings/diag-apim-aiplz-dev-eus2-abc12" &&
      azurerm_monitor_diagnostic_setting.apim.name == "diag-apim-aiplz-dev-eus2-abc12"
    )
    error_message = "A setting left over from a gateway deleted outside Terraform is deleted first, and only the one with our name."
  }
}

run "named_values_are_the_contract" {
  command = plan

  assert {
    condition = { for k, v in azurerm_api_management_named_value.contract : k => v.value } == {
      "aiplz-env"                   = "dev"
      "aiplz-tenant-id"             = "00000000-0000-0000-0000-000000000001"
      "aiplz-gateway-app-client-id" = "00000000-0000-0000-0000-0000000000c1"
      "aiplz-gateway-audience"      = "api://app-aigw-dev"
    }
    error_message = "Exactly the four aiplz-* named values of brief §5.6."
  }

  assert {
    condition     = alltrue([for v in azurerm_api_management_named_value.contract : !v.secret])
    error_message = "The contract values are not secrets."
  }
}

run "gateway_identity_roles" {
  command = plan

  assert {
    condition = {
      for k, r in azurerm_role_assignment.gateway : r.role_definition_name => r.scope
      } == {
      "Cognitive Services OpenAI User" = var.foundry_account_id
      "Cognitive Services User"        = var.foundry_account_id
      "Monitoring Metrics Publisher"   = var.application_insights_id
    }
    error_message = "The gateway identity: OpenAI User + Cognitive Services User on Foundry, Monitoring Metrics Publisher on App Insights."
  }

  assert {
    condition     = azurerm_role_assignment.gateway_config[0].role_definition_name == "API Management Service Contributor" && azurerm_role_assignment.gateway_config[0].principal_id == var.gateway_config_principal_id
    error_message = "gateway-config's apply identity manages the service's children."
  }
}

run "deid_role_only_when_the_service_exists" {
  command = plan

  assert {
    condition     = length(azurerm_role_assignment.deid) == 0
    error_message = "Without the de-identification service there is no role for it."
  }
}

run "deid_realtime_data_user_on_the_service" {
  command = plan

  variables {
    deid_service_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.HealthDataAIServices/deidServices/deid-aiplz-dev-eus2"
  }

  assert {
    condition = (
      azurerm_role_assignment.deid[0].scope == var.deid_service_id &&
      endswith(azurerm_role_assignment.deid[0].role_definition_id, "/roleDefinitions/bb6577c4-ea0a-40b2-8962-ea18cb8ecd4e") &&
      azurerm_role_assignment.deid[0].principal_type == "ServicePrincipal"
    )
    error_message = "The gateway identity gets DeID Realtime Data User (by ID) on the service (ADR-048)."
  }
}

run "no_usage_logger_without_the_pipeline" {
  command = plan

  assert {
    condition     = length(azurerm_api_management_logger.usage) == 0 && length(azurerm_role_assignment.usage_sender) == 0 && output.usage_logger_id == null
    error_message = "Off (the lab's default): no Event Hubs logger and no sender role (ADR-051)."
  }
}

run "usage_logger_is_keyless" {
  command = plan

  variables {
    usage_event_hub = {
      id             = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde/eventhubs/aiplz-usage"
      name           = "aiplz-usage"
      namespace_host = "evhns-aiplz-dev-eus2-abcde.servicebus.windows.net"
    }
  }

  assert {
    condition = (
      azurerm_api_management_logger.usage[0].name == "usage-eventhub-logger" &&
      azurerm_api_management_logger.usage[0].eventhub[0].name == "aiplz-usage" &&
      azurerm_api_management_logger.usage[0].eventhub[0].endpoint_uri == "evhns-aiplz-dev-eus2-abcde.servicebus.windows.net" &&
      azurerm_api_management_logger.usage[0].eventhub[0].connection_string == null &&
      azurerm_api_management_logger.usage[0].eventhub[0].user_assigned_identity_client_id == null
    )
    error_message = "The usage logger writes to aiplz-usage with the gateway's system identity: endpoint only, no connection string (ADR-051)."
  }
  assert {
    condition = (
      azurerm_role_assignment.usage_sender[0].role_definition_name == "Azure Event Hubs Data Sender" &&
      azurerm_role_assignment.usage_sender[0].scope == var.usage_event_hub.id
    )
    error_message = "The gateway identity may send to the usage event hub only."
  }
}

run "usage_endpoint_without_scheme" {
  command = plan

  variables {
    usage_event_hub = {
      id             = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde/eventhubs/aiplz-usage"
      name           = "aiplz-usage"
      namespace_host = "https://evhns-aiplz-dev-eus2-abcde.servicebus.windows.net"
    }
  }

  expect_failures = [var.usage_event_hub]
}

run "no_gateway_config_principal_no_assignment" {
  command = plan

  variables {
    gateway_config_principal_id = null
  }

  assert {
    condition     = length(azurerm_role_assignment.gateway_config) == 0
    error_message = "No principal, no assignment."
  }
}

# --- plan-time rules -----------------------------------------------------------------------

run "integration_subnet_in_another_subscription" {
  command = plan

  variables {
    outbound_subnet_id = "/subscriptions/00000000-0000-0000-0000-0000000000ff/resourceGroups/rg/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-apim-out"
  }

  expect_failures = [azurerm_api_management.this]
}

run "integration_and_endpoint_subnets_must_differ" {
  command = plan

  variables {
    outbound_subnet_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
  }

  expect_failures = [azurerm_api_management.this]
}

run "subnets_must_share_the_hub_vnet" {
  command = plan

  variables {
    outbound_subnet_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-other/subnets/snet-apim-out"
  }

  expect_failures = [azurerm_api_management.this]
}

run "wrong_dns_zone_is_rejected" {
  command = plan

  variables {
    private_endpoint = {
      name                          = "pe-apim-aiplz-dev"
      subnet_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
      private_dns_zone_id           = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/azure-api.net"
      application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-apim-pe-dev-eus2"
    }
  }

  expect_failures = [var.private_endpoint]
}

run "only_standard_v2" {
  command = plan

  variables {
    sku_name = "Developer_1"
  }

  expect_failures = [var.sku_name]
}

run "audience_must_be_an_api_uri" {
  command = plan

  variables {
    named_values = {
      environment           = "dev"
      tenant_id             = "00000000-0000-0000-0000-000000000001"
      gateway_app_client_id = "00000000-0000-0000-0000-0000000000c1"
      gateway_audience      = "app-aigw-dev"
    }
  }

  expect_failures = [var.named_values]
}
