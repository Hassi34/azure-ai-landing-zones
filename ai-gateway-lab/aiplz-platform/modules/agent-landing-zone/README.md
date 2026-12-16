# agent-landing-zone

The platform's template for an agent landing zone (guide page 07): one landing zone per agent **workload** (one owner,
one data and compliance scope, one lifecycle; ADR-052), which hosts the workload's agents and is attached to the AI
gateway by its landing-zone file in aiplz-gateway-config. Released by git tag; the workload repository pins it:

```hcl
module "landing_zone" {
  source = "git::https://dev.azure.com/contoso-healthcare/ai-platform/_git/aiplz-platform//modules/agent-landing-zone?ref=v1.0.0"

  workload_code                 = "sta"
  agents = {                                                       # keyed by agent name = its onboarding file name
    staff-assistant = { kind = "container", code = "asst" }
    # staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] }
  }
  environment                   = var.environment
  location                      = var.location
  subscription_id               = var.subscription_id
  resource_group_name           = "rg-agent-sta-dev-eus2"          # created by aiplz-platform/bootstrap
  address_space                 = "10.60.4.0/22"
  subnet_container_apps_cidr    = "10.60.4.0/26"
  subnet_private_endpoints_cidr = "10.60.4.64/27"
  gateway_subnet_cidr           = "10.60.0.64/26"                  # hub snet-pe
  registry_id                   = data.azurerm_container_registry.shared.id
  gateway_config_principal_id   = var.gateway_config_principal_id  # id-aiplz-gwcfg-apply-<env>
  runtime_enabled               = var.runtime_enabled
  log_analytics_retention_days  = 30
  application_insights = {                                         # the platform's appi-aiplz-<env>-eus2
    id                = data.azurerm_application_insights.platform.id
    connection_string = data.azurerm_application_insights.platform.connection_string
  }
  name_suffix   = var.name_suffix
  foundry_setup = "basic"                                          # or "standard" (ADR-050)
  foundry       = null                                             # or the object below, with a Foundry agent
  tags          = local.tags
}

# Every container sets the telemetry contract, plus its own OTEL_SERVICE_NAME:
dynamic "env" {
  for_each = module.landing_zone.telemetry_env
  content {
    name  = env.key
    value = env.value
  }
}
```

## What is shared and what is per agent

| Once per landing zone | Per agent |
|---|---|
| VNet, `snet-aca`, `snet-pe`, both NSGs, Network Contributor for the gateway-config apply identity (one peering pair and one set of DNS links, whatever the number of agents) | **container**: a user-assigned identity `id-agent-<workload>-<agent>-<env>-eus2` (the gateway caller), AcrPull on the workload's registry, Monitoring Metrics Publisher on the platform App Insights; the names of its Container App and test job (the workload repository creates them) |
| Log Analytics workspace, Container Apps environment (while `runtime_enabled`), probe identity (test T4) | **foundry**: a Foundry project `proj-agent-<workload>-<agent>-<env>` (system-assigned identity: the gateway caller) in the landing zone's Foundry resource (its connection to the gateway, which carries its key, is created by its onboarding state, ADR-053); for the standard setup, its roles on the shared stores and its capability settings |
| The telemetry contract (`telemetry_env`), the Foundry resource and the standard setup's stores (only with a Foundry agent) | `tags.agent = <agent name>` on every per-agent resource |
| The Key Vault and its private endpoint (ADR-053) | **container**: its gateway key `aiplz-gateway-key-<agent>` in that vault, written and granted by its onboarding state (output `agents[<agent>].container.gateway_key_secret_uri`) |

Each agent keeps its own gateway identity, so the gateway's caller registry, model allow-list, token limit and data
protection stay per agent (one onboarding file per agent). What the agents share is the blast radius of the workload:
the same network, environment and owner. Departments, PHI and non-PHI data, and internet-facing and internal agents
never share a landing zone (ADR-052; aiplz-gateway-config refuses an agent whose data classification is on the other
side of its landing zone's PHI boundary).

`agents` rules: the key is the agent name (2-40 lowercase letters, digits and single hyphens, the onboarding file
name); `kind` is `container` or `foundry`; `code` is 2-8 characters, unique in the landing zone, not `probe`, and
workload code plus agent code hold 11 characters at most (`caj-agent-<workload>-<agent>-test-prod` must fit the
32 characters of a Container Apps name); a Foundry agent lists its `models` (the deployments its connection offers),
a container agent none.

## What it creates

| Resource | Name (dev, workload `sta`, agent `asst`) | Notes |
|---|---|---|
| VNet | `vnet-agent-sta-dev-eus2` | one /22 from the address plan (ADR-019), shared by the agents |
| Subnet `snet-aca` | /26 | delegated `Microsoft.App/environments`; default outbound access **on** (lab compromise "Egress control": Container Apps needs Microsoft service tags and there is no NAT gateway or firewall) |
| Subnet `snet-pe` | /27 | the workload's own private endpoints (its Key Vault); network policies on; default outbound access off |
| NSG `nsg-agent-sta-aca-dev-eus2` | | rules below |
| NSG `nsg-agent-sta-pe-dev-eus2` | | 100 allow snet-aca → snet-pe 443; 4000 deny all inbound |
| Identity `id-agent-sta-asst-dev-eus2` | per container agent | the agent's identity: AcrPull on the registry; its object ID goes into the agent's onboarding file |
| Identity `id-agent-sta-probe-dev-eus2` | once | never onboarded; test T4 proves it gets 403 |
| Role assignment | Network Contributor on the VNet | for `gateway_config_principal_id`: the landing zone's attachment (`onboarding/<env>/landing-zones/<workload>.yaml`) creates the peering to the hub and the DNS links |
| Role assignment | Monitoring Metrics Publisher on the platform App Insights | per container agent: Entra-authenticated OpenTelemetry ingestion (App Insights keeps local auth off, ADR-049) |
| Log Analytics `log-agent-sta-dev-eus2` | | Container Apps logs (ADR-031: no cross-scope rights needed); local auth stays on because Container Apps' `log-analytics` destination uses the workspace key |
| Key Vault `kvagentstadev<sfx>` | once | ADR-053: each onboarded container agent's gateway key (an APIM subscription key). RBAC authorization, public network access off, purge protection, soft delete 7 days. Written by aiplz-gateway-config's onboarding state through the ARM management plane (the firewall applies to the data plane only); read by each agent with its own identity through the private endpoint. No role here: the bootstrap gives gateway-config its rights on the resource group, and the onboarding state gives each agent Key Vault Secrets User on its own secret |
| Private endpoint `pe-kv-agent-sta-dev` | once | in `snet-pe`, subresource `vault`, no DNS zone group: the landing zone's attachment links the hub's `privatelink.vaultcore.azure.net` to the VNet and writes the vault's record |
| Container Apps environment `cae-agent-sta-dev-eus2` | only while `runtime_enabled` | internal load balancer, workload profiles (Consumption), `logs_destination = "log-analytics"`, infrastructure resource group `rg-agent-sta-cae-dev-eus2`; hosts every container agent |

### nsg-aca

| Priority | Direction | To / from | Port | Why |
|---|---|---|---|---|
| 100 | Out | `gateway_subnet_cidr` (hub snet-pe) | 443 | the model path: agent → gateway |
| 101 | Out | `snet-pe` (this landing zone) | 443 | the workload's own private endpoints: its Key Vault, where each agent reads its gateway key (ADR-053) |
| 110–115 | Out | `AzureActiveDirectory`, `AzureContainerRegistry`, `Storage.<Region>`, `MicrosoftContainerRegistry`, `AzureFrontDoor.FirstParty`, `AzureMonitor` | 443 | tokens, image pulls (registry without private endpoint), system containers, telemetry; one rule per service tag |
| 120 | Out | `168.63.129.16` | 53 (TCP+UDP) | Azure DNS |
| 130 | Out | snet-aca | any | Container Apps infrastructure inside the subnet |
| 4000 | Out | Internet | any | deny |
| 100 | In | `AzureLoadBalancer` | 30000–32767 | the environment's load balancer probes |

The guide (data.py) shows rules 110–115 as one row; an NSG rule takes one service tag, so each tag is its own rule.

## Foundry agents (optional, ADR-050)

New Microsoft Foundry only: one Foundry resource per landing zone (`Microsoft.CognitiveServices/accounts`, kind
`AIServices`, project management on), created with the workload's first agent of kind `foundry`, and one Foundry
project (`accounts/projects`) per Foundry agent, whose **Foundry Agent Service v2 prompt agents** use the platform's
models through the gateway (Microsoft's Foundry planning guidance: one Foundry resource per workload, typically one
project per use case). No model deployment here (Azure Policy denies them outside the platform, ADR-036), no Azure
Machine Learning hub or workspace (denied too). A Foundry agent needs the landing zone's `foundry` settings:

```hcl
  agents = {
    staff-assistant         = { kind = "container", code = "asst" }
    staff-assistant-foundry = { kind = "foundry", code = "fdry", models = ["gpt-5-mini"] } # the onboarding file's models
  }
  foundry = {
    allowed_ip_ranges = ["<your public address>/32"] # portal, SDK, test T12
  }
```

| Resource | Name (dev, workload `sta`, agent `fdry`) | Notes |
|---|---|---|
| Foundry resource | `aif-agent-sta-dev-eus2-<sfx>` | once per landing zone; kind AIServices, custom subdomain, project management on, local auth off; its endpoint public but `networkAcls` Deny except `allowed_ip_ranges` and trusted services (Azure Policy 037eea7a) |
| Foundry project | `proj-agent-sta-fdry-dev` | per Foundry agent; azapi `accounts/projects@2026-07-15-preview`, system-assigned identity: `agents[<agent>].principal_id` is the onboarding file's caller (kind `foundry-project`) |
| Project connection | `aiplz-gateway` | **not created here** (ADR-053): the project's onboarding state in aiplz-gateway-config creates it with the project's gateway key in a write-only body (AI Citadel's access contract does the same). Agents name a model `aiplz-gateway/<deployment>` |

`foundry_setup`:

| Setup | Agent state (conversations, files, vector stores) | Extra resources |
|---|---|---|
| `basic` (default) | Microsoft-managed storage, kept 60 days | none |
| `standard` | in this landing zone, so PHI stays in our tenant (production for confidential and highly_confidential agents) | once per landing zone, shared by its projects (the service keeps each project's state in its own containers): Cosmos DB `cosmos-agent-sta-dev-<sfx>` (serverless, local auth off), Storage `stagentstadev<sfx>` (shared keys off), AI Search `srch-agent-sta-dev-<sfx>` (local auth off); per project: its identity's roles on them (plus Cosmos DB's data-plane Built-in Data Contributor) and its **capability settings** `documentStore`, `blobStore`, `vectorStore` (api-version 2026-07-15-preview, the mechanism that replaces capability hosts). Needs at least one `allowed_ip_ranges` entry (AI Search must restrict its network) |

- **No App Insights connection** on the projects: Foundry's server-side tracing would record user input, model input and
  output and tool arguments and results in clear text (table `AppGenAIContent`), with no content switch. The gateway's
  masked traces are the record. To trace the agents anyway, connect a dedicated App Insights to a project and grant
  its `AppGenAIContent` table to Privileged Monitoring Data Reader only; never connect the platform App Insights.
- To create agents, a person needs **Foundry User** (formerly Azure AI User) on the project; the owner grants it to
  themselves (guide page 12). The workload's apply identity cannot grant any Cognitive Services role.
- The module needs the **azapi** provider in its consumer (`azure/azapi ~> 2.14`), also without a Foundry agent.
- Resource providers for the Foundry project: `Microsoft.CognitiveServices`; for `standard` also `Microsoft.DocumentDB`,
  `Microsoft.Search`, `Microsoft.Storage` (guide step 1.3).
- verify on the first deployment: the agent service works behind the Foundry resource's network rules, Foundry requests
  a token for the custom audience, and for `standard` the stores are reachable through the trusted-service bypass with
  these roles (ADR-050).

## Telemetry contract (ADR-049)

Every agent in the landing zone is traced by default to the platform App Insights `appi-aiplz-<env>-eus2`
(workspace-based, so its data sits in the central workspace next to the gateway's). The output `telemetry_env` is
the environment every container must set; it is sensitive because the connection string comes from a sensitive
provider attribute, so plans hide it, and a `dynamic "env"` block accepts it as it is.

| Variable | Value | Why |
|---|---|---|
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | the platform App Insights | an identifier: ingestion uses each agent identity's Entra token |
| `ENABLE_INSTRUMENTATION` | `true` | Agent Framework spans (agent runs, chat calls, tools) |
| `ENABLE_SENSITIVE_DATA` | `false` | no message content in the agents' spans: inside an agent the text is the unmasked original |
| `OTEL_RESOURCE_ATTRIBUTES` | `deployment.environment=<env>,service.namespace=agent-<workload>` | the environment and the landing zone on every span |

`OTEL_SERVICE_NAME` is left to each container (the agent name). An agent's outgoing calls carry W3C trace context,
and the gateway's diagnostic correlates with W3C, so App Insights shows one transaction: the agent's request, its
agent and tool spans, the gateway call and the gateway's masked prompt and completion traces (aiplz-gateway-config
ADR-048).

## Interface notes

- `gateway_subnet_cidr` replaces the guide's `gateway_ip`: the gateway's private endpoint gets a new IP at every
  lab-up, the subnet stays.
- The module may not call `modules/naming` (one level of module nesting), so it computes the landing-zone and
  per-agent names itself; its tests run `modules/naming` and fail if any name differs.
- Outputs per agent (`agents`): `principal_id` (the onboarding file's `callers[].object_id`), `identity_name`, and
  `container` (`identity_id`, `client_id`, `container_app_name`, `test_job_name`) or `foundry` (project name, ID and
  endpoint, connection, `model_references`). `foundry` holds the landing zone's Foundry resource and stores.
- `container_app_environment_id` and `container_app_environment_default_domain` are `null` while `runtime_enabled`
  is `false`.
- The caller's identity (the workload's apply identity) needs `Microsoft.Authorization/roleAssignments/write` limited to AcrPull and Network
  Contributor (ADR-026), plus for the standard setup Cosmos DB Operator, Storage Blob Data Contributor, Search Index
  Data Contributor and Search Service Contributor (ADR-050), on the resource group and on the registry, and limited to
  Monitoring Metrics Publisher on the platform's monitoring resource group (bootstrap delegation `agent_monitoring`,
  ADR-030).
- `application_insights` is required: an agent landing zone without tracing is not an option.
- Resource providers the subscription must register (guide step 1.3): `Microsoft.App`, `Microsoft.KeyVault`,
  `Microsoft.ManagedIdentity`, `Microsoft.Network`, `Microsoft.OperationalInsights`, and for a Foundry project those
  listed under Foundry agents. A missing one stops the apply half-way with 409 `MissingSubscriptionRegistration`
  (`Microsoft.KeyVault` did on the first build, 2026-12-15).

## Tests

`terraform init -backend=false && terraform test` (mocked azurerm and azapi): landing-zone and per-agent names against
`modules/naming` (Foundry names included), NSG rules, role assignments, the telemetry contract (role, every
`telemetry_env` value, no service name), the runtime toggle, two container agents and a Foundry agent in one landing
zone (shared VNet, environment and Foundry resource; an identity, roles and a project per agent), two Foundry agents
sharing the standard setup's stores, Foundry off, basic and standard (account, project, gateway connection, stores,
roles, capability settings), and every validation (agent names, kinds, codes unique and not `probe`, name length,
Foundry models and settings, address space, subnet containment and overlap, registry ID, App Insights ID, wrong
subscription, the Foundry entrance as target, standard without an IP rule).

<!-- BEGIN_TF_DOCS -->
<!-- Generated by `make docs` (terraform-docs, .terraform-docs.yml). -->
<!-- END_TF_DOCS -->
