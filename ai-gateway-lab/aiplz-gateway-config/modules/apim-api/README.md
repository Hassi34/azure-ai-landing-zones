# apim-api

One HTTP **API** imported from an OpenAPI 3.0 document, its **API-scope policy** and its **App Insights diagnostic**.

- Only the operations the document lists are published: keep it minimal (ADR-039).
- The import carries the API's `display_name` as the document's `info.title`. While it imports, APIM names the API
  after the title, and display names are unique in a service: two APIs imported at once from one document collided on
  the first deployment (400 "API with specified name ... already exists").
- Key and token (ADR-053): `subscription_required = true`, the key read from the `api-key` header or query parameter
  (`subscription_key_name`); the policy then authenticates every call with an Entra token and checks that the key
  belongs to the token's agent. Agents get their keys through products (`stacks/onboarding`), never per API.
- The diagnostic has `metrics_enabled = true` (without it `llm-emit-token-metric` samples are dropped) and logs no
  bodies (`body_bytes = 0` in all four directions) and never the `Authorization` header (ADR-040); the key header and
  query parameter are kept out (`data_masking`: Mask for the header, the only mode Azure accepts for headers; Hide for the
  query parameter), and a diagnostic that would log them is refused (ADR-053). Verbosity
  `information` (default) lets the trace policy's information traces through: the masked prompt and completion of
  ADR-048. W3C correlation joins them to the caller's trace. It uses the platform's logger by its contract name
  (`appi-logger`, brief 5.6).
- `policy_depends_on`: IDs of fragments and backends the policy references; APIM validates them when it saves the policy.

Tests: `tests/apim_api.tftest.hcl`.

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azurerm | ~> 5.15 |

## Resources

| Name | Type |
|------|------|
| [azurerm_api_management_api.this](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/api_management_api) | resource |
| [azurerm_api_management_api_diagnostic.app_insights](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/api_management_api_diagnostic) | resource |
| [azurerm_api_management_api_policy.this](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/api_management_api_policy) | resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| api | The API.<br/>  name          API ID (letters, digits, hyphens)<br/>  display_name  name shown in the portal<br/>  description   what the API is for<br/>  path          URL suffix after the gateway host (no leading or trailing slash)<br/>  openapi_json  OpenAPI 3.0 document (JSON) whose paths become the API's operations: only what it lists is published<br/>  policy_xml    API-scope policy (raw XML, <policies> root) | `object({ name = string display_name = string description = string path = string openapi_json = string policy_xml = string })` | n/a | yes |
| api_management | The API Management service (found by name in the calling stack). | `object({ id = string name = string resource_group_name = string })` | n/a | yes |
| app_insights_logger_name | Name of the App Insights logger on the service (created by aiplz-platform/stacks/gateway, brief 5.6). | `string` | `"appi-logger"` | no |
| diagnostic | The API's applicationinsights diagnostic. Bodies are never logged (body_bytes = 0 everywhere): prompts and<br/>completions may hold PHI in a hospital. metrics_enabled is always on, or llm-emit-token-metric samples are dropped.<br/>  sampling_percentage  share of requests traced (errors are always logged)<br/>  verbosity            verbose \| information \| error: the lowest trace policy severity sent to App Insights<br/>  request_headers      request headers recorded (never Authorization, never the gateway key)<br/>  response_headers     response headers recorded | `object({ sampling_percentage = optional(number, 100) verbosity = optional(string, "information") request_headers = optional(list(string), ["Content-Type", "User-Agent", "x-ms-client-request-id"]) response_headers = optional(list(string), ["Content-Type", "Retry-After"]) })` | `{}` | no |
| policy_depends_on | IDs of objects the policy references by name (fragments, backends). APIM validates those references when the policy is saved, so the policy waits for them. | `list(string)` | `[]` | no |
| subscription_key_name | Header and query parameter of the gateway key, the APIM subscription key (aiplz-platform modules/naming gateway_access.key_header, ADR-053): api-key, as AI Citadel's LLM APIs and the Azure OpenAI clients use. | `string` | `"api-key"` | no |

## Outputs

| Name | Description |
|------|-------------|
| id | Resource ID of the API. |
| name | API ID. |
| operations | Published operations (method, path, operation ID), as listed in the OpenAPI document. |
| path | URL suffix of the API on the gateway host. |
| policy_xml | The API-scope policy sent to API Management. |
<!-- END_TF_DOCS -->
