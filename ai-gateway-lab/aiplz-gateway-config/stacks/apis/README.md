# stacks/apis

The gateway's APIs for one environment. State `<env>/apis.tfstate` in container `tfstate-gateway-config`; var file
`environments/<env>/apis.tfvars`; the pipeline sets `TF_VAR_onboarding_dir` to the absolute path of `onboarding/<env>`.

Creates in `apim-aiplz-<env>-eus2-<sfx>` (found by name, owned by aiplz-platform):

- API `azure-openai` at `/openai`: chat completions and embeddings of the 2024-10-21 contract only (ADR-039), with a
  gateway key and an Entra token (ADR-053), from the platform's network only (the private endpoint or
  `private_source_ranges`; others 403 `private_access_only`).
- With `foundry_agents_enabled` (dev and prod): API `azure-openai-foundry` at `/foundry/openai`, the same contract,
  template and fragments for onboarding files of kind `foundry-project`, whose prompt agents call from Microsoft's
  managed agent inference plane (ADR-050). Output `foundry_connection_target` is the Foundry project connection's target.
- Backends `foundry-openai` (`<account endpoint>/openai`, circuit breaker) and `foundry-content-safety`, both called with
  APIM's system-assigned managed identity.
- Shared fragments `aiplz-validate-token`, `aiplz-pii-anonymize`, `aiplz-content-safety`, `aiplz-token-metrics`,
  `aiplz-pii-restore`, `aiplz-strip-headers`, `aiplz-errors`, created after the backends: APIM checks a fragment's
  backend references when it saves it (`aiplz-content-safety` names `foundry-content-safety`).
- Each API's policy with its **caller registry**: one `<include-fragment fragment-id="app-<app>"/>` per onboarding file
  of its kind (ADR-038), and each API's App Insights diagnostic (metrics on, verbosity `information`, no bodies, the
  key masked). The policy sets `aiplz-entrance` (private or foundry), which the app fragments match on and the traces
  and token metrics record, and `aiplz-subscription` and `aiplz-product` (the names of the key's subscription and
  product), which each app fragment checks against its own (403 `subscription_mismatch`, ADR-053). The policy removes
  the `api-key` header and query parameter before the backend call.
- **Gateway keys** (ADR-053): each onboarded agent's product `aiplz-<app>` (created by its onboarding state) linked to
  its kind's API, so its key opens that entrance only; APIM's built-in all-access subscription
  (`all_access_subscription_id`, default `master`; null leaves it alone) suspended by a PATCH of its state, so no key
  opens every API.
  `aiplz-errors` answers a missing or wrong key with 401 `subscription_key_missing` or `subscription_key_invalid`.
- The **PII step** (ADR-048): `aiplz-pii-anonymize` masks personal and health data with Azure AI Language PII on the
  Foundry account (`<account endpoint>/language/:analyze-text`, APIM's managed identity, no backend object) and a
  record-number pattern, before content safety and the model, in every message (tool results included) and in the
  string values of tool-call arguments; `aiplz-pii-restore` restores the answer's content and tool-call arguments. Both write the
  masked prompt and completion to App Insights with the `trace` policy (source `aiplz-content`). Defaults (categories,
  threshold 0.8, 5 documents of 5,000 characters, 30,000 logged characters) are in `locals.tf`; each app's
  classification decides its mode. With `deid_enabled` (false in the lab) the step also calls the optional Health
  Data Services de-identification service for apps with `detector: deid` (one `Tag` call, up to 48,000 characters,
  its categories mapped to the same labels); its URL is read from the service by name.

- With `usage_pipeline_enabled` (false in the lab, aiplz-platform ADR-051): the fragment `aiplz-usage-event` (one
  usage event per authenticated request to the platform's logger `usage-eventhub-logger`), included at the end of
  outbound and on-error and before `caller_not_onboarded`; the PII step carries the same event inline before its
  refusals; `aiplz-backend-start` and `-end` time the backend call. Golden files `aiplz-usage-event.xml`,
  `api-policy-usage.xml`, `api-policy-foundry-usage.xml`, `aiplz-pii-anonymize-usage.xml`.

Reads by name: APIM, the Foundry account, and with `deid_enabled` the de-identification service; warns (check blocks) when the platform's named values, an app's fragment or product (ADR-053)
or (with `usage_pipeline_enabled`) the platform's usage logger are missing, or when no app is onboarded. Fails the plan when an onboarding file is for another environment, names a
model that is not deployed, shares an object ID with another file, has an unknown `kind`, or is a `foundry-project`
where `foundry_agents_enabled` is false.

Run after every `stacks/onboarding` state of the environment; destroy before them (lab-down). Identity: `id-aiplz-gwcfg-plan-<env>`
plans, `id-aiplz-gwcfg-apply-<env>` applies (API Management Service Contributor on the APIM).

Tests: `tests/apis.tftest.hcl` (golden files `tests/fixtures/*.xml` for both entrances, the policy order and the PII
step's order and contract, the private source rule, the registries per kind, onboarding fixtures
`tests/fixtures/<case>/dev`).

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azurerm | ~> 5.15 |
| azapi | ~> 2.14 |
| time | ~> 0.14 |

## Modules

| Name | Source |
|------|--------|
| api | ../../modules/apim-api |
| backend | ../../modules/apim-backend |
| naming | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0 |
| shared_fragment | ../../modules/policy-fragment |

## Resources

| Name | Type |
|------|------|
| [azapi_resource_action.all_access_subscription](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource_action) | resource |
| [azurerm_api_management_product_api.gateway_access](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/api_management_product_api) | resource |
| terraform_data.onboarding_contract | resource |
| [azapi_resource.deid](https://registry.terraform.io/providers/Azure/azapi/latest/docs/data-sources/resource) | data source |
| [azurerm_api_management.this](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/api_management) | data source |
| [azurerm_cognitive_account.foundry](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/cognitive_account) | data source |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| deid_enabled | Whether the environment runs the optional Azure Health Data Services de-identification service (aiplz-platform deid_enabled; the same value as environments/<env>/onboarding.tfvars). Then the PII step can call it for apps with detector deid (ADR-048). | `bool` | n/a | yes |
| environment | dev or prod. | `string` | n/a | yes |
| foundry_agents_enabled | Whether the environment has Foundry prompt agents (aiplz-platform foundry_agents_enabled, which opens the gateway's public access; the same value as environments/<env>/onboarding.tfvars). Then the azure-openai-foundry API exists at /foundry/openai for onboarding files of kind foundry-project (ADR-050). | `bool` | n/a | yes |
| model_deployments | Model deployments of this environment's Foundry account (created by aiplz-platform/stacks/ai-services). Onboarding files may list only these; scripts/check_onboarding.py reads this list from environments/<env>/apis.tfvars. | `list(string)` | n/a | yes |
| onboarding_dir | Path to onboarding/<env> (the pipelines pass the absolute path as TF_VAR_onboarding_dir). The caller registry includes exactly the <app>.yaml files found there. | `string` | n/a | yes |
| private_source_ranges | The platform's private address ranges (aiplz-platform environment_address_block: the hub and every landing zone VNet of the environment). The private API answers 403 private_access_only to any other source that did not come through the private endpoint (ADR-050). | `list(string)` | n/a | yes |
| subscription_id | Subscription of the lab (sub-platform). Also seeds the naming suffix. | `string` | n/a | yes |
| tenant_id | Entra tenant of the lab. | `string` | n/a | yes |
| usage_pipeline_enabled | Whether the environment runs the per-request usage pipeline (aiplz-platform usage_pipeline_enabled, ADR-051; the same value as environments/<env>/onboarding.tfvars). Then both APIs send one usage event per request (fragment aiplz-usage-event) to the platform's Event Hubs logger usage-eventhub-logger. | `bool` | n/a | yes |
| all_access_subscription_id | ID of APIM's built-in all-access subscription, which this stack suspends (ADR-053; master, confirmed on the first deployment). null leaves it alone; the app fragments refuse its key either way (403 subscription_mismatch). | `string` | `"master"` | no |
| content_safety | llm-content-safety settings (policy 4). Prompt Shields always run when an app's file asks for content safety.<br/>  output_type        FourSeverityLevels (thresholds 0, 2, 4, 6) or EightSeverityLevels (0-7)<br/>  categories         harm category => threshold at which a prompt is blocked<br/>  check_completions  also check completions (enforce-on-completions; adds a Content Safety call per answer) | `object({ output_type = optional(string, "FourSeverityLevels") categories = optional(map(number), { Hate = 4, SelfHarm = 4, Sexual = 4, Violence = 4 }) check_completions = optional(bool, false) })` | `{}` | no |
| diagnostic_sampling_percentage | Share of gateway requests traced to App Insights (errors are always logged; bodies never). | `number` | `100` | no |
| extra_tags | Tags added to every taggable resource. The lab's required tags (workload, env, owner, repo, managed_by, data_classification, cost_center) cannot be overridden. | `map(string)` | `{}` | no |
| location | Azure region (programmatic name). | `string` | `"eastus2"` | no |
| name_suffix | Override of the naming suffix of globally unique names. Null = derived from subscription_id (naming module). | `string` | `null` | no |
| openai_circuit_breaker | Circuit breaker of the Foundry OpenAI backend (modules/apim-backend circuit_breaker; null = none). | `object({ failure_count = optional(number, 3) failure_interval = optional(string, "PT5M") trip_duration = optional(string, "PT1M") accept_retry_after = optional(bool, true) error_reasons = optional(list(string), ["Server errors"]) status_code_ranges = optional(list(object({ min = number, max = number })), [{ min = 429, max = 429 }, { min = 500, max = 503 }]) })` | `{}` | no |

## Outputs

| Name | Description |
|------|-------------|
| api_id | Resource ID of the azure-openai API (the private entrance). |
| api_policy_xml | The rendered policy of the private API (golden-file tested). |
| backends | Backend IDs owned by this stack. |
| foundry_api_id | Resource ID of the azure-openai-foundry API (the Foundry entrance, ADR-050); null where foundry_agents_enabled is false. |
| foundry_api_policy_xml | The rendered policy of the Foundry entrance (golden-file tested); null where it is off. |
| foundry_connection_target | Target of a Foundry project's ApiManagement connection: the gateway URL plus /foundry/openai (the connection is created by stacks/onboarding, ADR-053); null where the Foundry entrance is off. |
| gateway_access | Product of each onboarded agent and the API it opens (ADR-053); the built-in all-access subscription this stack suspends (null: left alone). |
| gateway_url | Base URL apps use as azure_endpoint (the gateway host); the API lives under /openai. |
| operations | Published operations, the same on both entrances: chat completions and embeddings only (ADR-039). |
| registered_apps | Apps in the caller registries: exactly the onboarding/<env>/*.yaml files present (each in the registry of its kind's entrance). |
| shared_fragments | Shared policy fragment IDs owned by this stack. |
<!-- END_TF_DOCS -->
