# stacks/onboarding

One agent in one environment, from `onboarding/<env>/<app>.yaml`. State `<env>/onboarding/<app>.tfstate`; var file
`environments/<env>/onboarding.tfvars`; the pipeline sets `TF_VAR_onboarding_file` to the file's absolute path.
Calls `modules/app-onboarding`: the `app-<app>` fragment and the agent's gateway key (product and subscription
`aiplz-<app>`, ADR-053), for every kind (ADR-037). No network: every agent names its `landing_zone`, whose own file
(`onboarding/<env>/landing-zones/<landing_zone>.yaml`) and state (`stacks/landing-zone`) attach the VNet once for all
the workload's agents (aiplz-platform ADR-052). The key goes to the landing zone's Key Vault for kind `app` (secret
`aiplz-gateway-key-<app>`, read by the agent at run time) and to the Foundry project's gateway connection for a
`foundry-project` (ADR-050), whose fragment admits the project identity on the Foundry entrance only. Both are found
by name through the naming module (`landing_zone`), never through remote state.

- **Validates the file** (preconditions, same rules as `onboarding/schema.json`): mapping with known keys only,
  file name = `app`, folder = `env` = the environment, `kind` app (default) or foundry-project (only with
  `foundry_agents_enabled`; exactly one caller, its project `proj-agent-<landing_zone>-<code>-<env>`), `data_origin`
  synthetic only, `key_generation` a positive integer (unquoted) when present, 1-10 callers with distinct lowercase object IDs (no
  placeholder), no `network` block for any kind, models among `model_deployments`, integer
  limits with the monthly quota at least the per-minute limit, a boolean `prompt_shields`, and a `data_protection` block
  (ADR-048): a `data_classification` (public, general, confidential, highly_confidential), a `pii_mode` that
  classification allows (left out: the module derives its default; `detect` in dev, in prod for highly_confidential
  only), a `detector` (`language` or `deid`; `deid` only with `deid_enabled`), `extra_categories` from Age, Date,
  Hospital, Organization, Profession (the last three with `deid` only), a boolean `log_content`. An unquoted
  `pii_mode: off`, which yamldecode reads as false, counts as `off`, as the schema and CI read it.
- **Holds the workload's boundaries** (ADR-052), reading the landing zone's file next to the agent's: every agent names a
  `landing_zone` (a workload code), whose file must exist; the agent's `owner_group`
  is the landing zone's (one owner per workload); and the agent is on the landing zone's side of the PHI boundary:
  `highly_confidential` only in a `phi` landing zone, every other classification only in a `non-phi` one.
- **Warns** (check `phi_on_global_deployment`): a highly_confidential app that calls one of `global_model_deployments`,
  which may process prompts in any Azure region (lab compromise "PHI apps on Global deployments", ADR-048); and (check
  `phi_masked_with_language`) a highly_confidential app that masks with the language detector where the environment
  has de-identification.
- **Usage events** (`usage_pipeline_enabled`, false in the lab, aiplz-platform ADR-051): the app fragment sends the
  usage event (`policies/usage-event.xml.tftpl`, rendered as `stacks/apis` renders it) before its
  `subscription_mismatch` and `model_not_allowed` refusals, and its token limit keeps a streamed answer's count in `aiplz-tokens-consumed`.
- **Rolls the key** (ADR-053): every 60 days on its own (`time_rotating`), and at once when the file raises
  `key_generation`; each roll regenerates the key in APIM and re-delivers it, and the agent reads the new value on its
  next 401 `subscription_key_invalid`.
- **Offboarding**: if the file has been deleted, the plan removes everything this state owns (with a warning), so the
  pipeline may run `apply` or `destroy` for orphan states. The key stops working with its subscription; the Key Vault
  secret is not deleted (a write through the management plane has no delete here) and expires on its own.

Needs: the agent's identity and its landing zone's Key Vault, or for a `foundry-project` its project (the workload's
first apply), its landing zone's file, APIM (platform gateway stack). Identity: `id-aiplz-gwcfg-apply-<env>` (API
Management Service Contributor on APIM; aiplz Gateway Key Writer on the workload's resource group and the right to grant
Key Vault Secrets User there, aiplz-platform `bootstrap`).

Tests: `tests/onboarding.tftest.hcl`, one fixture per rule under `tests/fixtures/<case>/<env>` (each with the landing
zone it names under `landing-zones/`), and two agents naming one landing zone (`two-agents-one-landing-zone`: each
state holds its own fragment and key only). The key read is ephemeral: the tests use the real `azapi` provider with a
made-up offline credential, and the read is deferred at plan.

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
| app | ../../modules/app-onboarding |
| landing_zone_naming | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0 |
| naming | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0 |

## Resources

| Name | Type |
|------|------|
| terraform_data.onboarding_contract | resource |
| [azurerm_api_management.this](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/data-sources/api_management) | data source |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| deid_enabled | Whether the environment runs the Azure Health Data Services de-identification service (aiplz-platform deid_enabled; the same value as environments/<env>/apis.tfvars). Only then may an onboarding file choose detector deid (ADR-048). | `bool` | n/a | yes |
| environment | dev or prod. | `string` | n/a | yes |
| foundry_agents_enabled | Whether the environment has the gateway's Foundry entrance (aiplz-platform foundry_agents_enabled; the same value as environments/<env>/apis.tfvars). Only then may an onboarding file be of kind foundry-project (ADR-050). | `bool` | n/a | yes |
| global_model_deployments | The Global deployments among model_deployments (aiplz-platform ai-services sku_name GlobalStandard). A Global deployment may process prompts in any Azure region, so a highly_confidential app that calls one gets a warning (check phi_on_global_deployment, ADR-048). | `list(string)` | n/a | yes |
| model_deployments | Model deployments of this environment (the same list as environments/<env>/apis.tfvars; scripts/check_onboarding.py fails if they differ). | `list(string)` | n/a | yes |
| onboarding_file | Path to onboarding/<env>/<app>.yaml (the pipelines pass the absolute path as TF_VAR_onboarding_file). If the<br/>file has been deleted, this root plans the removal of everything its state owns (offboarding, ADR-037). The<br/>landing zone the file names is read from onboarding/<env>/landing-zones/<landing_zone>.yaml next to it (ADR-052). | `string` | n/a | yes |
| subscription_id | Subscription of the lab (sub-platform). Also seeds the naming suffix. | `string` | n/a | yes |
| tenant_id | Entra tenant of the lab. | `string` | n/a | yes |
| usage_pipeline_enabled | Whether the environment runs the per-request usage pipeline (aiplz-platform usage_pipeline_enabled, ADR-051; the same value as environments/<env>/apis.tfvars). Then the app fragment sends a usage event before its model_not_allowed refusal, through the platform's logger. | `bool` | n/a | yes |
| extra_tags | Tags added to every taggable resource. The lab's required tags (workload, env, owner, repo, managed_by, data_classification, cost_center) cannot be overridden. | `map(string)` | `{}` | no |
| foundry_inference_api_version | Azure OpenAI API version a Foundry project's gateway connection calls (ADR-050, ADR-053): the version of the contract the gateway's APIs are imported from (apis/azure-openai/openapi-2024-10-21-minimal.json). | `string` | `"2024-10-21"` | no |
| location | Azure region (programmatic name). | `string` | `"eastus2"` | no |
| name_suffix | Override of the naming suffix of globally unique names. Null = derived from subscription_id (naming module). | `string` | `null` | no |

## Outputs

| Name | Description |
|------|-------------|
| app | App name (= onboarding file name). |
| data_protection | The app's effective data protection: data_classification and the pii_mode it decides (or the app chose), extra_categories, log_content (null when offboarding). |
| fragment_name | Fragment the apis stack's caller registry includes (null when offboarding). |
| fragment_xml | The rendered app-<app> fragment (null when offboarding). |
| gateway_access | The agent's gateway access (ADR-053; null when offboarding): product and subscription (aiplz-<app>), where the key is delivered (the Key Vault secret's ID for kind app, the gateway connection's ID for kind foundry-project), the key header, rotation days and key generation. Never the key. |
| kind | The app's onboarding kind: app (a container agent in a landing zone, /openai) or foundry-project (no network, /foundry/openai; ADR-050). Null when offboarding. |
| landing_zone | The landing zone the agent names (its workload code; ADR-052): attached by stacks/landing-zone, never by this state. Null when offboarding or for a foundry-project without one. |
| offboarding | True when the onboarding file is gone and this state is being emptied. |
<!-- END_TF_DOCS -->
