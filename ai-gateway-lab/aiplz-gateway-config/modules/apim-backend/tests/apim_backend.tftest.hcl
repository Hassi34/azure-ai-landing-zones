# Unit tests (mocked provider, plan only): terraform init -backend=false && terraform test

mock_provider "azapi" {
  override_during = plan
}

variables {
  api_management_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-gw-dev-eus2/providers/Microsoft.ApiManagement/service/apim-aiplz-dev-eus2-abcde"
  name              = "foundry-openai"
  description       = "Foundry account aif-aiplz-dev-eus2-abcde, Azure OpenAI deployments"
  url               = "https://aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com/openai"
  managed_identity  = { resource = "https://cognitiveservices.azure.com" }
}

run "system_identity_without_breaker" {
  command = plan

  assert {
    condition     = jsonencode(azapi_resource.this.body.properties.credentials.managedIdentity) == jsonencode({ resource = "https://cognitiveservices.azure.com" })
    error_message = "No client ID: APIM's system-assigned identity calls the backend."
  }
  assert {
    condition     = azapi_resource.this.body.properties.circuitBreaker == null
    error_message = "No circuit breaker unless asked for."
  }
  assert {
    condition     = azapi_resource.this.body.properties.tls.validateCertificateChain && azapi_resource.this.body.properties.tls.validateCertificateName
    error_message = "TLS chain and name are validated."
  }
}

run "default_breaker_rule" {
  command = plan

  variables {
    circuit_breaker = {}
  }

  assert {
    condition = jsonencode(azapi_resource.this.body.properties.circuitBreaker.rules[0]) == jsonencode({
      name             = "foundry-openai-breaker"
      tripDuration     = "PT1M"
      acceptRetryAfter = true
      failureCondition = {
        count            = 3
        interval         = "PT5M"
        errorReasons     = ["Server errors"]
        statusCodeRanges = [{ min = 429, max = 429 }, { min = 500, max = 503 }]
      }
    })
    error_message = "The default rule trips for a minute after 3 failures (429, 500-503) in 5 minutes."
  }
}

run "user_assigned_identity" {
  command = plan

  variables {
    managed_identity = { resource = "https://cognitiveservices.azure.com", client_id = "00000000-0000-0000-0000-0000000000c1" }
  }

  assert {
    condition     = azapi_resource.this.body.properties.credentials.managedIdentity.clientId == "00000000-0000-0000-0000-0000000000c1"
    error_message = "A user-assigned identity is named by its client ID."
  }
}

run "rejects_plain_http" {
  command = plan

  variables {
    url = "http://aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com/openai"
  }

  expect_failures = [var.url]
}

run "rejects_bad_breaker_duration" {
  command = plan

  variables {
    circuit_breaker = { trip_duration = "1 minute" }
  }

  expect_failures = [var.circuit_breaker]
}
