# =============================================================================
# apim-api: one HTTP API imported from an OpenAPI document, its API-scope policy and its App Insights diagnostic.
#
# Only the operations the document lists are published; the caller keeps that document minimal (ADR-039).
# Two credentials (ADR-053): APIM requires a subscription key of a product linked to the API (the gateway key, header
# or query parameter subscription_key_name) before any policy runs, and the policy validates the caller's Entra token
# and checks both belong to the same onboarded app. The key is hidden in the diagnostic and never reaches the backend.
# =============================================================================

locals {
  logger_id        = "${var.api_management.id}/loggers/${var.app_insights_logger_name}"
  openapi_document = jsondecode(var.api.openapi_json)
  operations = flatten([
    for path, methods in local.openapi_document.paths : [
      for method, op in methods : { path = path, method = upper(method), operation_id = op.operationId }
    ]
  ])

  # While it imports a document, APIM names the API after the document's info.title (azurerm sets display_name in a
  # second call), and display names are unique in a service: two APIs imported at once from one document collide
  # (400 "API with specified name ... already exists"; on the first deployment azure-openai lost to
  # azure-openai-foundry). So each import carries the API's own display name as the title; the rest is unchanged.
  import_json = jsonencode(merge(local.openapi_document, {
    info = merge(try(local.openapi_document.info, {}), { title = var.api.display_name })
  }))
}

resource "azurerm_api_management_api" "this" {
  name                  = var.api.name
  display_name          = var.api.display_name
  description           = var.api.description
  resource_group_name   = var.api_management.resource_group_name
  api_management_name   = var.api_management.name
  revision              = "1"
  path                  = var.api.path
  protocols             = ["https"]
  api_type              = "http"
  subscription_required = true

  subscription_key_parameter_names {
    header = var.subscription_key_name
    query  = var.subscription_key_name
  }

  import {
    content_format = "openapi+json"
    content_value  = local.import_json
  }
}

resource "azurerm_api_management_api_policy" "this" {
  api_name            = azurerm_api_management_api.this.name
  api_management_name = var.api_management.name
  resource_group_name = var.api_management.resource_group_name
  xml_content         = var.api.policy_xml

  depends_on = [var.policy_depends_on]
}

resource "azurerm_api_management_api_diagnostic" "app_insights" {
  identifier               = "applicationinsights"
  api_name                 = azurerm_api_management_api.this.name
  api_management_name      = var.api_management.name
  resource_group_name      = var.api_management.resource_group_name
  api_management_logger_id = local.logger_id

  # Without metrics, llm-emit-token-metric runs but APIM drops its samples (AI Citadel gotcha; azurerm >= 5.11).
  # verify on the first deployment: customMetrics shows Total Tokens with the app, model and env dimensions (test T7).
  metrics_enabled     = true
  sampling_percentage = var.diagnostic.sampling_percentage
  always_log_errors   = true
  log_client_ip       = true
  # Trace policies at or above this severity reach App Insights (information: the masked prompt and completion
  # traces of ADR-048). Bodies are never logged: body_bytes = 0 below, in all four directions.
  verbosity                 = var.diagnostic.verbosity
  http_correlation_protocol = "W3C"

  frontend_request {
    body_bytes     = 0
    headers_to_log = var.diagnostic.request_headers

    # The gateway key, wherever a caller puts it: the header masked (Azure accepts only Mask for headers, Hide fails with
    # 400 ValidationError), the query parameter hidden.
    data_masking {
      headers {
        mode  = "Mask"
        value = var.subscription_key_name
      }
      query_params {
        mode  = "Hide"
        value = var.subscription_key_name
      }
    }
  }
  frontend_response {
    body_bytes     = 0
    headers_to_log = var.diagnostic.response_headers
  }
  backend_request {
    body_bytes     = 0
    headers_to_log = var.diagnostic.request_headers
  }
  backend_response {
    body_bytes     = 0
    headers_to_log = var.diagnostic.response_headers
  }
}
