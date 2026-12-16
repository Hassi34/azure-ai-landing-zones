# app-onboarding

What admits **one agent** to the gateway of one environment (ADR-037): its policy fragment and its gateway key
(ADR-053), for every kind:

| Object | Name | Where |
|---|---|---|
| Policy fragment | `app-<app>` | APIM: caller allow-list (token `oid`), the binding check (the call's key must be this agent's subscription, else 403 `subscription_mismatch`), content safety and data protection settings (data classification and the PII mode it decides, ADR-048), model allow-list, `llm-token-limit` |
| Product | `aiplz-<app>` | APIM: subscription required, no approval; `stacks/apis` links it to the agent's entrance |
| Subscription | `aiplz-<app>` | APIM, scoped to the product, tracing off: the agent's gateway key. Regenerated every `key_rotation_days` (60) and whenever `app.key_generation` is raised |
| Secret (kind `app`) | `aiplz-gateway-key-<app>` | the landing zone's Key Vault (`key_vault_id`), written over the management plane with an expiry of `key_validity_days` (90) after the rotation; each caller gets Key Vault Secrets User on this secret only |
| Connection (kind `foundry-project`) | the landing zone's gateway connection (`foundry_connection.name`) | the Foundry project: `ApiManagement`, target `/foundry/openai`, the gateway audience, the key as its `api-key` header |

The key is never in Terraform state: the subscription is created without keys, APIM generates them, an ephemeral
`listSecrets` reads the primary key during apply only, and the secret value and the connection's header are
write-only arguments (`sensitive_body`), re-sent only when the key rolls. The ephemeral read uses the `azapi` provider
the caller passes; unit tests use the real provider with a made-up offline credential, because mock providers cannot
mock ephemeral resources (the read is deferred at plan, so nothing is called).

No network: the landing zone an agent of kind `app` runs in is attached once, by its own file and state
(`modules/landing-zone-attachment`, `stacks/landing-zone`), so the agents of one workload share one pair of peerings
and one DNS link (aiplz-platform ADR-052). A `foundry-project` (ADR-050) has no VNet at all. The fragment is rendered
from `fragment_template_path` (`policies/app-fragment.xml.tftpl`) and created with `../policy-fragment` (the one level
of nesting allowed). Inputs are validated as `onboarding/schema.json` validates the file.

`app.data_protection.data_classification` is required and decides the PII mode (`local.pii_modes`, the one place the
default is derived): a null `pii_mode` takes the classification's default (public and general `block`, confidential
`anonymize`, highly_confidential `off`), another mode must be one the classification allows, and `detect` is allowed in
dev for any classification and in prod for highly_confidential only. The fragment sets `data-classification` next to `pii-mode`, so the
PII step's traces and metric carry it; the `data_protection` output is the effective setting. `detector` is
`language` unless the app chooses `deid` (the optional de-identification service, whose availability per environment
the onboarding stack checks); Hospital, Organization and Profession may be opted in with `deid` only.

Rights needed by the applying identity: API Management Service Contributor on APIM; on the landing zone's resource
group the custom role aiplz Gateway Key Writer (secrets write, connections write) and the right to grant Key Vault
Secrets User (aiplz-platform `bootstrap`, ADR-053).

`app.kind` decides the entrance the fragment matches on (`aiplz-entrance` set by the API policy): `app` the private
`/openai`, `foundry-project` the public `/foundry/openai`; the fragment also sets `caller-kind`, which each API policy
checks.

Tests: `tests/app_onboarding.tftest.hcl` with golden files `tests/fixtures/app-*.xml`.

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azapi | ~> 2.14 |
| azurerm | ~> 5.15 |
| time | ~> 0.14 |

## Modules

| Name | Source |
|------|--------|
| fragment | ../policy-fragment |

## Resources

| Name | Type |
|------|------|
| [azapi_resource.foundry_connection](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource) | resource |
| [azapi_resource.subscription](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource) | resource |
| [azapi_resource_action.key_secret](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource_action) | resource |
| [azapi_resource_action.regenerate_key](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource_action) | resource |
| [azurerm_api_management_product.this](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/api_management_product) | resource |
| [azurerm_role_assignment.key_reader](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/role_assignment) | resource |
| terraform_data.key_roll | resource |
| [time_rotating.key](https://registry.terraform.io/providers/hashicorp/time/latest/docs/resources/rotating) | resource |
| [azapi_resource_action.key](https://registry.terraform.io/providers/Azure/azapi/latest/docs/ephemeral-resources/resource_action) | ephemeral resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| api_management_id | Resource ID of the API Management service that gets the app-<app> fragment, product and subscription. | `string` | n/a | yes |
| app | The app, from its onboarding file onboarding/<env>/<app>.yaml (format: onboarding/schema.json).<br/>  name               app name = file name; token-limit counter key and the app dimension of token metrics<br/>  kind               app (default: a container agent in an agent landing zone, calls /openai) \| foundry-project<br/>                     (a Foundry project whose prompt agents call /foundry/openai, ADR-050); the landing zone's<br/>                     network is attached by its own file and state, never here (ADR-052)<br/>  owner_group        Entra group that owns the app<br/>  callers            managed identities that may call: readable name and object ID (the token's oid)<br/>  models             deployments the app may call<br/>  tokens_per_minute  llm-token-limit per minute (over it: 429 with Retry-After)<br/>  tokens_per_month   monthly token quota (used up: 403)<br/>  prompt_shields     run content safety (Prompt Shields and harm categories) on the app's chat calls<br/>  data_protection    PII/PHI at the gateway (ADR-048); null attributes take the defaults:<br/>                       data_classification  public \| general \| confidential \| highly_confidential (required)<br/>                       pii_mode             null = the classification's default, or another mode it allows:<br/>                                              public, general      block (default) \| anonymize<br/>                                              confidential         anonymize (default) \| block<br/>                                              highly_confidential  off (default) \| anonymize \| block<br/>                                            and detect in dev; in prod for highly_confidential only<br/>                       detector             language (default, Azure AI Language) \| deid (Health Data Services<br/>                                            de-identification; the onboarding stack allows it only where the<br/>                                            environment has the service)<br/>                       extra_categories     opt-in categories beyond the defaults: Age, Date; Hospital,<br/>                                            Organization, Profession with the deid detector only<br/>                       log_content          masked prompt and completion in the traces (default true)<br/>  key_generation     raise it to roll the agent's gateway key now (default 1; ADR-053): APIM regenerates the<br/>                     key and this state delivers the new one | `object({ name = string kind = optional(string, "app") owner_group = string callers = list(object({ name = string object_id = string })) models = list(string) tokens_per_minute = number tokens_per_month = number prompt_shields = bool data_protection = object({ data_classification = string pii_mode = optional(string) detector = optional(string, "language") extra_categories = optional(list(string), []) log_content = optional(bool, true) }) key_generation = optional(number, 1) })` | n/a | yes |
| environment | dev or prod: the environment the app is attached to. | `string` | n/a | yes |
| fragment_template_path | Path to the app fragment template (policies/app-fragment.xml.tftpl in this repository). | `string` | n/a | yes |
| gateway_access | Names of the agent's gateway access (aiplz-platform modules/naming gateway_access, ADR-053): product and subscription prefixes, the prefix of the key's secret in the landing zone's Key Vault, and the header the key travels in. | `object({ product_prefix = string subscription_prefix = string gateway_key_name_prefix = string key_header = string })` | n/a | yes |
| foundry_connection | kind foundry-project: the project's gateway connection (ADR-050, ADR-053); null for kind app.<br/>  project_id             resource ID of the Foundry project (the onboarding file's only caller)<br/>  name                   connection name (aiplz-platform modules/naming foundry_gateway_connection); the agents name<br/>                         models <name>/<deployment><br/>  target                 https://<gateway host>/foundry/openai, the Foundry entrance<br/>  audience               the gateway's Entra audience (api://app-aigw-<env>): the project identity's token<br/>  inference_api_version  the Azure OpenAI API version of the entrance | `object({ project_id = string name = string target = string audience = string inference_api_version = string })` | `null` | no |
| key_rotation_days | Days between automatic gateway key rotations (ADR-053): APIM regenerates the key and this state delivers it. | `number` | `60` | no |
| key_validity_days | Days from a key's rotation to the expiry its Key Vault secret carries (exp): longer than key_rotation_days, so a missed rotation shows before the key stops working. | `number` | `90` | no |
| key_vault_id | kind app: resource ID of the landing zone's Key Vault (aiplz-platform modules/agent-landing-zone, ADR-053), which gets the secret <gateway_key_name_prefix><app>; null for a foundry-project. | `string` | `null` | no |
| usage_event_xml | The usage event (policies/usage-event.xml.tftpl, rendered by the stack) the fragment sends before its model_not_allowed refusal, where the environment runs the usage pipeline (aiplz-platform ADR-051); \"\" = off. A fragment cannot include a fragment, so it is inline. | `string` | `""` | no |

## Outputs

| Name | Description |
|------|-------------|
| data_protection | The app's effective data protection (ADR-048): data_classification, pii_mode (the classification's default unless the app chose another), detector, extra_categories, log_content. |
| entrance | The entrance the app's callers are admitted on (ADR-050): private (/openai) for kind app, foundry (/foundry/openai) for kind foundry-project. |
| fragment_id | Resource ID of the app-<app> policy fragment. |
| fragment_name | Fragment ID the caller registry includes (app-<app>). |
| fragment_xml | The rendered app-<app> fragment (golden-file tested). |
| gateway_access | The agent's gateway access (ADR-053): product and subscription names (never a key), the API kind the apis stack links the product to, and where the key is delivered (the Key Vault secret's ID for kind app, the connection's ID for kind foundry-project). |
| names | Names of the objects this module creates: the fragment (app-<app>), the product and subscription (aiplz-<app>) and the key's secret (aiplz-gateway-key-<app>, kind app only). |
<!-- END_TF_DOCS -->
