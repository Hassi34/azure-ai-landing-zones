# infra/: the staff assistant workload's landing zone and agents

The root configuration of `agent-staff-assistant`, the staff assistant **workload** (code `sta`, owner
`grp-agent-sta-devs`, data boundary non-PHI; aiplz-platform ADR-052). One state per environment (`tfstate-agent-sta` /
`<env>/infra.tfstate`) for the landing zone and every agent of the workload, applied by `agent-staff-assistant-cd`,
`-up` and `-down` (project `agent-sta`, ADR-047) with the `sc-agent-staff-assistant-<env>-<plan|apply>` service
connections.

What it does, in one sentence: **the platform's template builds one landing zone for the workload and a gateway
identity per agent; this root adds each container agent's app and smoke-test job, and wires them to the gateway by
name and to their gateway key by its Key Vault URI (never the key, aiplz-platform ADR-053).**

```
agents.tf                                                   the workload's agents (one place, every environment)
  staff-assistant = { kind = "container", code = "asst", ... }
aiplz-platform//modules/agent-landing-zone?ref=v1.0.0      (main.tf), once per landing zone:
  VNet 10.60.4.0/22 · snet-aca /26 (delegated) · snet-pe /27 · nsg-aca · nsg-pe · Network Contributor for gateway-config
  id-agent-sta-probe-<env>-eus2 (T4) · log-agent-sta-<env>-eus2 · cae-agent-sta-<env>-eus2 (internal, while runtime_enabled)
  telemetry contract: telemetry_env (ADR-049) · with a Foundry agent: aif-agent-sta-<env>-eus2-<sfx> (ADR-050)
  kvagentsta<env><sfx> + pe-kv-agent-sta-<env>: the agents' gateway keys (written by their onboarding states, ADR-053)
  per agent: container -> id-agent-sta-<code>-<env>-eus2 (AcrPull, Monitoring Metrics Publisher)
                          + gateway_key_secret_uri .../secrets/aiplz-gateway-key-<agent>
             foundry   -> proj-agent-sta-<code>-<env> (its connection aiplz-gateway: from its onboarding state)
this root                                                   (container-agents.tf), per container agent:
  ca-agent-sta-<code>-<env>          the agent, its image by digest, scale 0-max_replicas, internal ingress :8080
  caj-agent-sta-<code>-test-<env>    its smoke job, same digest, `python -m smoke`, its identity + the probe identity
  both with GATEWAY_KEY_SECRET_URI   they read the key at run time with the agent's identity; no Container Apps secret
```

| File | Holds |
|---|---|
| `terraform.tf`, `providers.tf` | versions, empty `azurerm` backend, provider (subscription from `TF_VAR_subscription_id`) |
| `variables.common.tf` | the six inputs every environment-scoped root of the lab declares identically (brief 5.11) |
| `agents.tf` | the workload's agents (`agents` map: kind, code, data classification, models, environments, replicas, settings) and the landing zone's PHI boundary (`data_boundary`), with the boundary rule |
| `variables.tf` | this root's other inputs; `environments/<env>.tfvars` holds the network values |
| `locals.tf` | the naming module (`?ref=v1.0.0`, with the agents' codes) and every derived name, URL and tag |
| `data.tf` | the workload's registry and the platform App Insights, found by name (no remote state) |
| `main.tf` | the template module (one landing zone, the agents, the platform App Insights for its telemetry contract) |
| `container-agents.tf` | per container agent its Container App and smoke job, each with the template's `telemetry_env` and its own service name |
| `outputs.tf` | the landing zone's attachment values, per agent its onboarding values, the `agents` map the pipelines read (with each container agent's `gateway_key_secret_uri`) |
| `tests/` | `terraform test` with a mocked provider: `infra.tftest.hcl` (template outputs overridden) and `template.tftest.hcl` (real template), each with two container agents and a Foundry agent |

Switches (pipeline inputs, never in tfvars, because `-var-file` would override `TF_VAR_*`):

| `runtime_enabled` | `images` | Result |
|---|---|---|
| `false` | any | landing zone only: VNet, identities, Foundry projects, workspace, Key Vault (`agent-staff-assistant-down`) |
| `true` | `{}` or an agent's entry `""` | landing zone + Container Apps environment, no app for that agent (no `env-<env>` tag yet, brief 5.9) |
| `true` | `{ staff-assistant = "…/staff-assistant@sha256:…" }` | that agent's app and job on its digest |

Onboarding (aiplz-gateway-config): `terraform output landing_zone_attachment` is the landing zone's file
`onboarding/<env>/landing-zones/sta.yaml` (one peering for the workload); `terraform output onboarding` gives one
file `onboarding/<env>/<agent>.yaml` per agent, each naming `landing_zone: sta` and its own caller. The agent's
onboarding state, not this root, creates its gateway key, writes it to the landing zone's Key Vault and lets only its
identity read it; until then the agent's calls fail with `gateway_key_unavailable_404`.

Run offline (no Azure): `make offline && make validate tf-test tflint checkov` from the repository root. `make offline`
writes the git-ignored `zz_offline_override.tf`, which points both module sources at `../../aiplz-platform/modules/…`.

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azapi | ~> 2.14 |
| azurerm | ~> 5.15 |

## Modules

| Name | Source |
|------|--------|
| landing_zone | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/agent-landing-zone?ref=v1.0.0 |
| naming | git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/naming?ref=v1.0.0 |

## Resources

| Name | Type |
|------|------|
| azurerm_container_app.agent | resource |
| azurerm_container_app_job.smoke | resource |
| azurerm_application_insights.platform | data source |
| azurerm_container_registry.shared | data source |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| address_space | Address space of the landing zone's VNet, shared by the workload's agents: one /22 from the address plan (dev 10.60.4.0/22, prod 10.60.20.0/22). | `string` | n/a | yes |
| environment | dev or prod. | `string` | n/a | yes |
| gateway_config_principal_id | Object ID of id-aiplz-gwcfg-apply-<env> (GWCFG_APPLY_PRINCIPAL_ID): Network Contributor on the landing zone's VNet for its attachment to the hub. | `string` | n/a | yes |
| gateway_subnet_cidr | CIDR of the hub's snet-pe (dev 10.60.0.64/26, prod 10.60.16.64/26): nsg-aca's only data destination, and where the gateway host must resolve (smoke DNS check). | `string` | n/a | yes |
| subnet_container_apps_cidr | snet-aca: the Container Apps environment's delegated subnet, a /26 inside address_space. | `string` | n/a | yes |
| subnet_private_endpoints_cidr | snet-pe: reserved for the workload's own private endpoints, a /27 inside address_space. | `string` | n/a | yes |
| subscription_id | Subscription of the lab (sub-platform). Also seeds the naming suffix. | `string` | n/a | yes |
| tenant_id | Entra tenant of the lab. | `string` | n/a | yes |
| agents | The workload's agents, keyed by agent name: its folder agents/<name>/ (container), its image repository and its onboarding file in aiplz-gateway-config (onboarding/<env>/<name>.yaml). Fields: kind, code, data_classification, models, environments, max_replicas, settings (agents.tf). | `map(object)` | the staff assistant (agents.tf) | no |
| chat_deployment | Chat model deployment in the environment's Foundry account, called through the gateway (CHAT_DEPLOYMENT of every container agent and job). | `string` | `gpt-5-mini` | no |
| data_boundary | The landing zone's side of the PHI boundary (ADR-052): non-phi (the staff assistant workload: public, general and confidential agents) or phi (highly_confidential agents only). It goes into the landing zone's attachment file in aiplz-gateway-config. | `string` | `non-phi` | no |
| embedding_deployment | Embedding model deployment in the environment's Foundry account, called through the gateway (EMBEDDING_DEPLOYMENT of every container agent and job). | `string` | `text-embedding-3-small` | no |
| extra_tags | Tags added to every taggable resource. The lab's required tags (workload, env, owner, repo, managed_by, data_classification, cost_center) cannot be overridden. | `map(string)` | `{}` | no |
| foundry_allowed_ip_ranges | Public addresses (CIDR) that may reach the landing zone's Foundry resource endpoint: the portal, the SDK and test T12 from your machine. Everything else is denied. Required for foundry_setup standard (AI Search must restrict its network). | `list(string)` | `[]` | no |
| foundry_setup | How the landing zone's Foundry projects keep agent state, when the workload has a Foundry agent (agents.tf). basic: Microsoft-managed storage (the lab's default for cost); standard: Cosmos DB, Storage and AI Search in this landing zone, shared by its projects, so conversation state stays in our tenant (production for confidential and highly_confidential agents, ADR-050). | `string` | `basic` | no |
| images | Image of each container agent, by digest: <agent name> = cragentsta<sfx>.azurecr.io/<agent name>@sha256:<64 hex> (the pipeline's step output images, JSON). A missing or empty entry = no app and no job for that agent. | `map(string)` | `{}` | no |
| location | Azure region (programmatic name). | `string` | `eastus2` | no |
| log_analytics_retention_days | Retention of the landing zone's Log Analytics workspace (Container Apps logs, ADR-031). | `number` | `30` | no |
| name_suffix | Override of the naming suffix of globally unique names. Null = derived from subscription_id (naming module). | `string` | `null` | no |
| openai_api_version | Azure OpenAI API version the gateway exposes (GA 2024-10-21, the spec the azure-openai API is imported from). | `string` | `2024-10-21` | no |
| runtime_enabled | Container Apps environment, the agents' apps and test jobs on (true) or off (false, agent-staff-assistant-down). The VNet, identities and workspace stay. | `bool` | `false` | no |
| smoke_timeout_seconds | Replica timeout of each agent's smoke job. The pipeline waits up to 15 minutes for each execution. | `number` | `600` | no |
| t5_max_requests | Upper bound of requests T5 sends while waiting for the 429 (the staff assistant's limit is 5,000 tokens per minute). | `number` | `30` | no |

## Outputs

| Name | Description |
|------|-------------|
| agents | Per agent of this environment (the pipelines read it from the state): kind, code, and for a container agent container_app_name, container_app_fqdn, test_job_name, image, runtime_active (its app and job exist: runtime on and an image digest) and gateway_key_secret_uri (where it reads its gateway key, ADR-053; never the key); for a Foundry agent its project (name, endpoint, connection_name, model_references for T12). |
| foundry | The landing zone's Foundry resource (null without a Foundry agent in this environment): account name, setup and, for standard, the stores its projects share. |
| landing_zone_attachment | Values for the landing zone's attachment file, aiplz-gateway-config/onboarding/<env>/landing-zones/sta.yaml: landing_zone, env, owner_group, data_boundary (phi \| non-phi) and network.vnet_id. One peering and one DNS link for the whole workload. |
| onboarding | Per agent of this environment, values for its onboarding file aiplz-gateway-config/onboarding/<env>/<agent>.yaml: app, kind (app for a container agent, foundry-project for a Foundry agent), env, owner_group, data_origin, landing_zone, callers (the agent's own identity or Foundry project), models and data_protection.data_classification. The gateway operator adds limits and content_safety. |
| probe_identity_principal_id | Object ID of the landing zone's probe identity: must NOT appear in any onboarding file (test T4). |
| resource_group_name | Resource group of the landing zone, its agents' apps and jobs (for az containerapp job start). |
| runtime_active | True when at least one agent's app and smoke job exist (runtime_enabled and an image digest). |
| vnet_id | Resource ID of the landing zone's VNet: network.vnet_id of its attachment file. |
| vnet_name | Name of the landing zone's VNet. |
<!-- END_TF_DOCS -->
