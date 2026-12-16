# agent-landing-zone

Reusable, infra-only Terraform module for an AI agent application landing zone (ai-platform ADR-0017).
Application repositories (`zava-<app>`) call it by prefixed tag:

```hcl
module "agent_landing_zone" {
  source = "git::https://dev.azure.com/<org>/zava/_git/zava-ai-platform//agent-landing-zone?ref=agent-landing-zone/v1.0.0"
  # ...
}
```

Design: [../docs/design.md](../docs/design.md#part-b--agent-landing-zone) · example:
[examples/ska](examples/ska) (staff knowledge assistant) · status: **written, mock-tested, not deployed**.

## What it creates

Inside an existing, vended subscription and spoke (it never touches peering, address space, DNS or firewall):

| Area | Resources | ADR |
|---|---|---|
| Network | subnets in the vended /22 via `zava-platform/modules/subnet-baseline`: Agent Service /24 (delegated `Microsoft.App/environments`), private endpoints /25, Container Apps /24 (when enabled), ACR Tasks /27; NSG each; vended route table | 0152 |
| Foundry | account (AIServices, network injection into the agent subnet, no public access, no local auth), projects, BYO connections, capability host per project; **no model deployments** | 0153 |
| AI gateway | per project: `ApiManagement` connection (project identity token + access contract key as secret header) | 0154 |
| Agent Service stores | Cosmos DB serverless (threads), Storage (files), AI Search Basic (vector stores, Foundry IQ) | 0153, 0156 |
| Retrieval | document Storage with containers; Search reads it through a resource instance rule | 0160 |
| Runtime | ACR Premium + ACR Tasks agent pool (0 instances), App Configuration (Developer), Key Vault (Standard, RBAC) | 0156, 0161 |
| Observability | Application Insights on the environment's AI trace workspace, joined to the hub AMPLS; Foundry tracing connection | 0158 |
| Access | role assignments for project identities, Search, workload identity | 0159 |
| Optional | Container Apps environment (+ workload identity), Durable Task Scheduler (needs Container Apps), PostgreSQL (Entra-only), Grounding with Bing (non-PHI only) | 0157 |

Every private endpoint has **no DNS zone group** (platform policy adds it), public network access is off,
local/key authentication is off, keys are Microsoft-managed and diagnostic settings are left to policy (0155).

## Inputs

| Name | Type | Default | Description |
|---|---|---|---|
| `workload` | string | — | short code, 2–10 lower-case letters/digits (`ska`) |
| `environment` | string | — | `dev` or `prod` |
| `location` | string | `eastus2` | must equal the spoke's region |
| `tags` | object | — | `owner`, `cost_center`, `data_classification`, `criticality` (+ optional `application`, `compliance_scope`, `managed_by`, `additional_tags`) → shared tags module |
| `resource_group` | object | `{ create = false }` | workload RG `rg-<wl>-<env>-<region>-001`, created by vending and read by name; `create = true` creates it |
| `virtual_network_id` | string | — | vended spoke VNet ID |
| `route_table_id` | string | — | vended route table ID |
| `subnet_address_prefixes` | object | `{}` | override `agent`, `private_endpoints`, `container_apps`, `acr_tasks` (all four required for a non-/22 spoke) |
| `ai_trace_workspace` | object | `{}` | `resource_id`, or lookup by `subscription_id`/`subscription_name` (`sub-aigw-<env>`), `resource_group_name` (`rg-aigw-<env>-<region>-001`), `name` (`log-aigw-trace-<env>-<region>-001`) |
| `azure_monitor_private_link_scope` | object | `{}` | `enabled` (true), `resource_id`, or lookup by `subscription_name` (`sub-platform`), `resource_group_name` (`rg-hub-<region>-001`), `name` (`ampls-hub-<region>-001`) |
| `ai_gateway` | object | `null` | `endpoint`, `audience` (api://<client-id> of app-aigw-<env>), `models` [{`name`, `model_name`, `model_version`, `format`}], optional `llm_api_path` (`openai`), `connection_name` (`ai-gateway`), `key_delivery` (`secret_header` \| `custom_header`), `key_header_name` (`api-key`), `deployment_in_path` (true), `inference_api_version` (`2024-10-21`) |
| `ai_gateway_subscription_key` | string, sensitive, **ephemeral** | `null` | access contract key; required with `ai_gateway`; never in plan/state |
| `ai_gateway_subscription_key_version` | number | `1` | bump after key rotation |
| `foundry_projects` | map(object) | `{ main = {} }` | project code → optional `display_name`, `description` |
| `search` | object | Basic, 1×1, semantic `free` | AI Search tier and size |
| `documents_containers` | list(string) | `["documents"]` | containers in the document storage account |
| `app_configuration_sku` | string | `developer` | `developer`, `standard` or `premium` |
| `key_vault` | object | purge protection on, 7 days | soft delete / purge protection |
| `acr_tasks_agent_pool` | object | enabled, S1, 0 instances | count changes after creation are ignored |
| `application_insights` | object | ingestion/query public on, 1 GB cap | see ADR-0158 |
| `enable_container_apps` | bool | `false` | Container Apps environment + workload identity |
| `enable_durable_task_scheduler` | bool | `false` | needs `enable_container_apps` |
| `durable_task_scheduler` | object | Consumption, hub `default` | SKU, capacity (Dedicated), task hubs |
| `enable_postgresql` / `postgresql` | bool / object | off / B1ms, v16, 32 GiB | needs `postgresql.entra_administrator` |
| `enable_grounding_with_bing` | bool | `false` | refused when `tags.data_classification = PHI` |
| `rbac_propagation_wait` | string | `60s` | wait before the capability host |
| `enable_telemetry` | bool | `false` | AVM telemetry |

## Outputs

`names` (all deterministic names, incl. projects and subnets) · `resource_group_id` · `subnets` · `foundry`
(account, projects with endpoint and principal ID) · `ai_gateway_connection` (connection name, model names
`ai-gateway/<model>`) · `principals_for_gateway_app_roles` · `search` · `storage` · `cosmos_db` ·
`container_registry` · `app_configuration` · `key_vault` · `application_insights` ·
`application_insights_connection_string` (sensitive) · `container_apps_environment` · `durable_task_scheduler` ·
`postgresql` · `grounding_with_bing`.

## What the consuming landing zone needs

- **From vending**: subscription with the resource providers registered (Microsoft.CognitiveServices,
  Microsoft.Search, Microsoft.DocumentDB, Microsoft.Storage, Microsoft.ContainerRegistry,
  Microsoft.AppConfiguration, Microsoft.KeyVault, Microsoft.Insights, Microsoft.OperationalInsights,
  Microsoft.Network, Microsoft.ManagedIdentity, Microsoft.App, Microsoft.DurableTask,
  Microsoft.DBforPostgreSQL, Microsoft.Bing as used); workload RG `rg-<wl>-<env>-eus2-001`; spoke
  `vnet-<wl>-<env>-eus2-001` + `rt-<wl>-<env>-eus2-001` in `rg-<wl>-network-<env>-eus2-001`; state and
  pipeline identities.
- **Apply identity rights**: Contributor + Role Based Access Control Administrator on the workload RG;
  Network Contributor on the spoke VNet (subnets, `routeTables/join/action`); read access to the AI trace
  workspace to link a workspace-based Application Insights (Log Analytics Reader — confirm at the first dev
  apply); scoped-resource rights on the hub AMPLS. **Plan identity**: read on the landing zone subscription
  (with the list actions Terraform's refresh needs), the gateway's workload resource group and the hub AMPLS.
  Vending grants all of these when the definition declares `access: { hub_ampls: true, trace_workspace: aigw }`
  (platform ADR-0123; committed for ska dev and prod).
- **From the gateway**: an access contract (key + `Model.Invoke`) for the agents and one for AI Search
  embeddings; the key as a secret pipeline variable `TF_VAR_ai_gateway_subscription_key` in plan and apply
  jobs; gateway-config must **not** also create the Foundry connection (`foundry.enabled = false`).
- **From identity/assignments**: app role assignments on `app-aigw-<env>` for the principal IDs in
  `principals_for_gateway_app_roles`.
- **Firewall allow-list (PR to zava-platform)**: Foundry Agent Service and ACR Tasks dependencies
  (Microsoft Entra ID, Azure Monitor, MCR, storage/Key Vault service tags), plus whatever tools the agents call.

## What is mock-tested only

`terraform test` (module: 23 runs; example: 3 runs) uses mock providers and plan only. It proves names,
layout, toggles, guards, request bodies and role sets — **not** that Azure accepts them. Not yet verified
against Azure:

- capability host creation with network injection, the 60 s RBAC wait and the post-host grants;
- the `ApiManagement` connection with `ProjectManagedIdentity` (schema validation disabled) and secret
  headers (may need the service flag `admin_connected_secret_headers`; fallback `custom_header`);
- reachability of an internal APIM from Foundry's managed inference plane and from AI Search (Basic);
- Container Apps environment with a private endpoint and `internal = false`; ACR agent pool at 0 instances;
- App Configuration Developer with a private endpoint; Search → document storage through the resource
  instance rule; App Insights linked across subscriptions and joined to the AMPLS;
- AVM module internals (only their inputs are exercised by the plan).

Request bodies of every AzAPI resource except the gateway connection and Bing were checked against the
azapi 2.13.0 embedded schemas.

## Testing

```bash
export TF_DATA_DIR=<scratch>/tfdata TF_PLUGIN_CACHE_DIR=<scratch>/plugins   # keep .terraform out of OneDrive
terraform init -backend=false && terraform fmt -check -recursive && terraform validate && terraform test
```

The same commands work in `examples/ska`. The module itself commits no lock file; the example does
(linux_amd64, darwin_arm64, darwin_amd64, windows_amd64).

## Decisions

| ADR | Title |
|---|---|
| [0150](../docs/adr/ADR-0150-agent-landing-zone-template-is-a-terraform-module-consumed-b.md) | Template is a Terraform module consumed by prefixed tag |
| [0151](../docs/adr/ADR-0151-find-the-ai-trace-workspace-and-ampls-by-deterministic-name.md) | Find the AI trace workspace and AMPLS by deterministic name |
| [0152](../docs/adr/ADR-0152-agent-landing-zone-subnets-inside-the-vended-22-via-subnet-b.md) | Subnets inside the vended /22 via subnet-baseline |
| [0153](../docs/adr/ADR-0153-foundry-account-and-projects-with-agent-service-standard-set.md) | Foundry account and projects with Agent Service standard setup through AzAPI |
| [0154](../docs/adr/ADR-0154-landing-zone-owns-the-foundry-connection-to-the-ai-gateway-k.md) | Landing zone owns the Foundry connection to the AI gateway |
| [0155](../docs/adr/ADR-0155-private-endpoints-without-dns-zone-groups-public-access-and.md) | Private endpoints without DNS zone groups; public access and local auth off |
| [0156](../docs/adr/ADR-0156-cheapest-private-capable-skus-and-expected-cost-of-an-agent.md) | Cheapest private-capable SKUs and expected cost |
| [0157](../docs/adr/ADR-0157-optional-components-and-guards-in-the-agent-landing-zone-tem.md) | Optional components and guards |
| [0158](../docs/adr/ADR-0158-application-insights-bound-to-the-ai-trace-workspace-and-joi.md) | Application Insights on the AI trace workspace and the hub AMPLS |
| [0159](../docs/adr/ADR-0159-role-assignments-made-by-the-agent-landing-zone-template.md) | Role assignments made by the template |
| [0160](../docs/adr/ADR-0160-separate-storage-accounts-for-agent-service-files-and-knowle.md) | Separate storage for agent files and knowledge documents |
| [0161](../docs/adr/ADR-0161-acr-tasks-agent-pool-created-at-zero-instances.md) | ACR Tasks agent pool created at zero instances |

Earlier decisions that shape the template: ai-platform ADR-0017 to ADR-0026, ADR-0029, ADR-0032 to ADR-0034.
