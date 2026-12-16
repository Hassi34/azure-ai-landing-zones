# Unit tests (mocked provider, plan only): terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

variables {
  api_management = {
    id                  = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde"
    name                = "apim-aiplz-dev-eus2-abcde"
    resource_group_name = "rg-aiplz-gw-dev-eus2"
  }
  api = {
    name         = "azure-openai"
    display_name = "Azure OpenAI (keyless)"
    description  = "Chat completions and embeddings."
    path         = "openai"
    openapi_json = "{\"openapi\":\"3.0.1\",\"info\":{\"title\":\"t\",\"version\":\"1\"},\"paths\":{\"/deployments/{deployment-id}/embeddings\":{\"post\":{\"operationId\":\"embeddings_create\",\"responses\":{\"200\":{\"description\":\"OK\"}}}}}}"
    policy_xml   = "<policies><inbound><base /></inbound><backend><base /></backend><outbound><base /></outbound><on-error><base /></on-error></policies>"
  }
}

run "https_api_with_a_gateway_key_from_the_document" {
  command = plan

  assert {
    condition     = azurerm_api_management_api.this.subscription_required == true && azurerm_api_management_api.this.protocols == toset(["https"])
    error_message = "The API requires a gateway key (an APIM subscription key, ADR-053) and is HTTPS only."
  }
  assert {
    condition     = one(azurerm_api_management_api.this.subscription_key_parameter_names).header == "api-key" && one(azurerm_api_management_api.this.subscription_key_parameter_names).query == "api-key"
    error_message = "The gateway key travels as api-key, the name AI Citadel's LLM APIs and the Azure OpenAI clients use."
  }
  assert {
    condition     = azurerm_api_management_api.this.import[0].content_format == "openapi+json" && jsondecode(azurerm_api_management_api.this.import[0].content_value).paths == jsondecode(var.api.openapi_json).paths
    error_message = "Operations come from the OpenAPI document."
  }
  assert {
    condition     = jsondecode(azurerm_api_management_api.this.import[0].content_value).info == { title = "Azure OpenAI (keyless)", version = "1" }
    error_message = "The imported document is titled with the API's display name (APIM names the API after the title while importing, so two APIs from one document would collide) and keeps the rest of info."
  }
  assert {
    condition     = output.operations == [{ path = "/deployments/{deployment-id}/embeddings", method = "POST", operation_id = "embeddings_create" }]
    error_message = "The module reports exactly the operations the document lists."
  }
}

run "diagnostic_has_metrics_and_no_bodies" {
  command = plan

  assert {
    condition     = azurerm_api_management_api_diagnostic.app_insights.metrics_enabled == true
    error_message = "metrics_enabled must be on, or token metrics are dropped."
  }
  assert {
    condition = alltrue([
      azurerm_api_management_api_diagnostic.app_insights.frontend_request[0].body_bytes == 0,
      azurerm_api_management_api_diagnostic.app_insights.frontend_response[0].body_bytes == 0,
      azurerm_api_management_api_diagnostic.app_insights.backend_request[0].body_bytes == 0,
      azurerm_api_management_api_diagnostic.app_insights.backend_response[0].body_bytes == 0,
    ])
    error_message = "No request or response body is ever logged."
  }
  assert {
    condition = (
      one(one(azurerm_api_management_api_diagnostic.app_insights.frontend_request[0].data_masking).headers).value == "api-key" &&
      one(one(azurerm_api_management_api_diagnostic.app_insights.frontend_request[0].data_masking).headers).mode == "Mask" &&
      one(one(azurerm_api_management_api_diagnostic.app_insights.frontend_request[0].data_masking).query_params).value == "api-key" &&
      one(one(azurerm_api_management_api_diagnostic.app_insights.frontend_request[0].data_masking).query_params).mode == "Hide"
    )
    error_message = "The gateway key never reaches the diagnostic: header masked (Azure allows only Mask for headers), query parameter hidden (ADR-053)."
  }
  assert {
    condition     = azurerm_api_management_api_diagnostic.app_insights.api_management_logger_id == "${var.api_management.id}/loggers/appi-logger"
    error_message = "The diagnostic uses the platform's App Insights logger by its contract name."
  }
  assert {
    condition     = azurerm_api_management_api_diagnostic.app_insights.verbosity == "information" && azurerm_api_management_api_diagnostic.app_insights.http_correlation_protocol == "W3C"
    error_message = "information verbosity lets information traces (the masked content traces, ADR-048) through; W3C joins them to the caller's trace."
  }
}

run "rejects_logging_the_authorization_header" {
  command = plan

  variables {
    diagnostic = { request_headers = ["Authorization"] }
  }

  expect_failures = [var.diagnostic]
}

run "rejects_logging_the_gateway_key_header" {
  command = plan

  variables {
    diagnostic = { request_headers = ["Content-Type", "API-Key"] }
  }

  expect_failures = [var.diagnostic]
}

run "rejects_openapi_31" {
  command = plan

  variables {
    api = {
      name         = "azure-openai"
      display_name = "Azure OpenAI (keyless)"
      description  = "x"
      path         = "openai"
      openapi_json = "{\"openapi\":\"3.1.0\",\"paths\":{}}"
      policy_xml   = "<policies></policies>"
    }
  }

  expect_failures = [var.api]
}
