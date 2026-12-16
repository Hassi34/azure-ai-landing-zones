# apim-backend

One API Management **backend** that APIM calls with its **managed identity**: APIM fetches a token for
`managed_identity.resource` and sends it instead of the caller's `Authorization` header, so no key exists anywhere
(ADR-008). TLS chain and name are always validated; an optional circuit breaker rule protects the backend (AI Citadel
`modules/llm-routing` defaults: trip for a minute after 3 failures, 429 or 500-503, in 5 minutes).

`azurerm_api_management_backend` cannot express managed identity credentials, so this is an azapi resource
(`Microsoft.ApiManagement/service/backends@2024-06-01-preview`, schema validation off as in Citadel).

The caller grants the APIM identity its data-plane role (here aiplz-platform grants Cognitive Services OpenAI User and
Cognitive Services User on the Foundry account).

Tests: `tests/apim_backend.tftest.hcl`.

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azapi | ~> 2.14 |

## Resources

| Name | Type |
|------|------|
| [azapi_resource.this](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource) | resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| api_management_id | Resource ID of the API Management service. | `string` | n/a | yes |
| description | Description shown in the portal. | `string` | n/a | yes |
| managed_identity | Managed identity credentials APIM uses to call the backend (keyless).<br/>  resource   token audience, for Foundry and Content Safety https://cognitiveservices.azure.com<br/>  client_id  client ID of a user-assigned identity of APIM; null = APIM's system-assigned identity | `object({ resource = string client_id = optional(string) })` | n/a | yes |
| name | Backend ID, the name policies use in set-backend-service and llm-content-safety backend-id. | `string` | n/a | yes |
| url | Backend runtime URL. HTTPS only (for example https://<account>.cognitiveservices.azure.com/openai). | `string` | n/a | yes |
| circuit_breaker | One circuit breaker rule (APIM allows one per backend). Null = no breaker. Defaults follow AI Citadel's<br/>Foundry backends: trip for one minute after 3 failures (429, 500-503) in 5 minutes, honouring Retry-After. | `object({ failure_count = optional(number, 3) failure_interval = optional(string, "PT5M") trip_duration = optional(string, "PT1M") accept_retry_after = optional(bool, true) error_reasons = optional(list(string), ["Server errors"]) status_code_ranges = optional(list(object({ min = number, max = number })), [{ min = 429, max = 429 }, { min = 500, max = 503 }]) })` | `null` | no |

## Outputs

| Name | Description |
|------|-------------|
| id | Resource ID of the backend. |
| name | Backend ID (what set-backend-service and llm-content-safety use). |
<!-- END_TF_DOCS -->
