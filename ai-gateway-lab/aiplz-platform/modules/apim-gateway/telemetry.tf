# =============================================================================
# Telemetry (brief §5.6, guide page 10). The logger authenticates with the system identity ("SystemAssigned"), the
# global App Insights diagnostic has metrics on (azurerm >= 5.11; Citadel needed an azapi patch) so
# llm-emit-token-metric samples are kept, and no request or response body is ever logged (PHI-safe logging). Its
# verbosity information lets the gateway's information traces through (the masked content traces, ADR-049).
# =============================================================================

resource "azurerm_api_management_logger" "app_insights" {
  name                = var.logger_name
  api_management_name = azurerm_api_management.this.name
  resource_group_name = var.resource_group_name
  resource_id         = var.application_insights_id
  description         = "App Insights (Entra ID ingestion with the gateway's system identity)."

  application_insights {
    connection_string  = var.application_insights_connection_string
    identity_client_id = "SystemAssigned"
  }

  # Telemetry is accepted only once the identity may publish.
  depends_on = [azurerm_role_assignment.gateway["metrics_publisher"]]
}

# The usage pipeline's logger (ADR-051), next to appi-logger: aiplz-gateway-config's usage event fragment names it in
# log-to-eventhub. Keyless: endpoint_uri without a connection string makes the provider send identityClientId
# "SystemAssigned" (the logger's REST credentials, api-management-howto-log-event-hubs). The namespace has no public
# access, so the events travel through snet-apim-out to its private endpoint (no trusted-services path for gateways
# created after December 2025, trusted-service-connectivity-retirement-march-2026).
# verify on the first deployment: Standard v2 sends logger traffic through the integrated subnet and resolves the
# namespace through privatelink.servicebus.windows.net (T13 finds the event in AiplzUsage_CL).
resource "azurerm_api_management_logger" "usage" {
  count = var.usage_event_hub == null ? 0 : 1

  name                = var.usage_logger_name
  api_management_name = azurerm_api_management.this.name
  resource_group_name = var.resource_group_name
  resource_id         = var.usage_event_hub.id
  description         = "Usage events to Event Hubs (Entra ID with the gateway's system identity, ADR-051)."

  eventhub {
    name         = var.usage_event_hub.name
    endpoint_uri = var.usage_event_hub.namespace_host
  }

  # Events are accepted only once the identity may send.
  depends_on = [azurerm_role_assignment.usage_sender]
}

resource "azurerm_api_management_diagnostic" "app_insights" {
  identifier               = "applicationinsights"
  api_management_name      = azurerm_api_management.this.name
  resource_group_name      = var.resource_group_name
  api_management_logger_id = azurerm_api_management_logger.app_insights.id

  metrics_enabled           = true
  sampling_percentage       = 100
  always_log_errors         = true
  log_client_ip             = true
  verbosity                 = "information"
  http_correlation_protocol = "W3C"
  operation_name_format     = "Name"

  # body_bytes = 0 everywhere: prompts and completions never reach the logs. The gateway key (APIM subscription key,
  # header or query parameter api-key, ADR-053) never appears wherever a caller may put it: the header is masked (Azure
  # accepts only Mask for headers, Hide fails with 400 ValidationError) and is not in headers_to_log anyway; the query
  # parameter is hidden.
  frontend_request {
    body_bytes     = 0
    headers_to_log = ["Content-Type", "User-Agent", "x-ms-client-request-id"]

    data_masking {
      headers {
        mode  = "Mask"
        value = "api-key"
      }
      query_params {
        mode  = "Hide"
        value = "api-key"
      }
    }
  }

  frontend_response {
    body_bytes     = 0
    headers_to_log = ["Content-Type", "x-ms-request-id", "Retry-After"]
  }

  backend_request {
    body_bytes = 0
  }

  backend_response {
    body_bytes     = 0
    headers_to_log = ["x-ms-region", "x-ratelimit-remaining-tokens", "x-ratelimit-remaining-requests"]
  }
}

# Gateway logs to Log Analytics (resource-specific tables): GatewayLogs only. GatewayLlmLogs (APIM's LLM message
# logging) stays off: Microsoft does not document whether it records the body before or after the policies run, so it
# could hold the personal data the PII step removes. Masked prompts and completions arrive through the trace policy
# instead (aiplz-gateway-config ADR-040, ADR-048).
# Azure keeps a resource's diagnostic settings when the resource is deleted outside Terraform (a resource group deleted
# by hand, an interrupted teardown) and attaches them again to a new resource with the same name, so creating ours
# fails with "already exists" (the first lab rebuild did). Once per created gateway, any setting with our name is
# deleted first; with none left over, Azure answers 204 and nothing changes. The contributor right of the apply
# identity on the resource group covers it.
resource "azapi_resource_action" "clear_leftover_diagnostic_setting" {
  type        = "Microsoft.Insights/diagnosticSettings@2021-05-01-preview"
  resource_id = "${azurerm_api_management.this.id}/providers/Microsoft.Insights/diagnosticSettings/diag-${var.name}"
  method      = "DELETE"
}

resource "azurerm_monitor_diagnostic_setting" "apim" {
  name                           = "diag-${var.name}"
  target_resource_id             = azurerm_api_management.this.id
  log_analytics_workspace_id     = var.log_analytics_workspace_id
  log_analytics_destination_type = "Dedicated"

  enabled_log {
    category = "GatewayLogs"
  }

  enabled_metric {
    category = "AllMetrics"
  }

  depends_on = [azapi_resource_action.clear_leftover_diagnostic_setting]

  # If the clean-up ever runs again (a new gateway, a changed API version), it deletes this setting too: make it again.
  lifecycle {
    replace_triggered_by = [azapi_resource_action.clear_leftover_diagnostic_setting]
  }
}

# -----------------------------------------------------------------------------
# Named values: the platform -> gateway-config contract (brief §5.6). Not secrets.
# -----------------------------------------------------------------------------

locals {
  named_values = {
    "aiplz-env"                   = var.named_values.environment
    "aiplz-tenant-id"             = var.named_values.tenant_id
    "aiplz-gateway-app-client-id" = var.named_values.gateway_app_client_id
    "aiplz-gateway-audience"      = var.named_values.gateway_audience
  }
}

resource "azurerm_api_management_named_value" "contract" {
  for_each = local.named_values

  name                = each.key
  display_name        = each.key
  api_management_name = azurerm_api_management.this.name
  resource_group_name = var.resource_group_name
  value               = each.value
  secret              = false
  tags                = ["aiplz-platform"]
}
