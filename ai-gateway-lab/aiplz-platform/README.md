# aiplz-platform

**Repository 1 of 3 · owner: AI platform engineer** (`grp-aiplz-platform-engineers`) · Azure DevOps project
`ai-platform` (with aiplz-gateway-config; each agent workload has its own project, ADR-047, ADR-052)

The AI platform landing zone of the AI gateway lab: per environment (dev, prod) an AI hub network, Microsoft
Foundry with two model deployments behind a private endpoint, an APIM Standard v2 gateway (private endpoint for apps;
with `foundry_agents_enabled`, dev and prod, also public access for the token-and-key Foundry entrance, ADR-050),
monitoring and the gateway's Entra app; subscription guardrails (models only through the gateway, new Microsoft
Foundry only) and budget; the agent landing zone template the workload teams use, one landing zone per agent
workload hosting several agents (ADR-052), with optional Foundry agents; the
bootstrap and the shared pipeline templates. Nothing is deployed yet: the code is tested offline and built in Azure
by following the setup guide (guide page 12).

## What it creates

| Folder | Creates | Runs |
|---|---|---|
| [`bootstrap/`](bootstrap/README.md) | resource groups, state storage, the pipeline identities and their rights, each agent workload's registry, the Azure DevOps projects (the platform's and one per agent workload, "workload vending", ADR-047, ADR-052), service connections, variable groups, environments, pipelines | from the owner's laptop: once, then to vend or change a workload |
| `stacks/governance` | ADR-036 policy assignments (models only through the gateway: no model deployment and no AI account but a Foundry resource outside `rg-aiplz-ai-<env>`, no ML workspace), $150 budget (ADR-021) | pipeline, shared |
| `stacks/network` | hub VNet `vnet-aiplz-hub-<env>-eus2`, `snet-apim-out`, `snet-pe`, NSGs, ASGs, four private DNS zones + hub links, gateway-config's network rights; with `usage_pipeline_enabled` also `snet-func`, `nsg-aiplz-func-<env>-eus2` and `privatelink.servicebus.windows.net`, with `deid_enabled` the de-identification ASG and its `nsg-pe` rule (both off in the lab) | pipeline, per env |
| `stacks/monitoring` | `log-aiplz-<env>-eus2`, `appi-aiplz-<env>-eus2` (Entra-only, custom metrics with dimensions), showback workbook; with `usage_pipeline_enabled` (off in the lab, ADR-051) the per-request usage pipeline: Event Hubs, the usage ledger function, `AiplzUsage_CL` | pipeline, per env |
| `stacks/identity` | the gateway's Entra app `app-aigw-<env>` (`api://app-aigw-<env>`) | pipeline, per env |
| `stacks/ai-services` | Foundry `aif-aiplz-<env>-eus2-<sfx>`: gpt-5-mini + text-embedding-3-small, private endpoint `pe-aif-aiplz-<env>`; with `deid_enabled` (off in the lab) the de-identification service `deid-aiplz-<env>-eus2` and its private endpoint `pe-deid-aiplz-<env>` | pipeline, per env |
| `stacks/gateway` | APIM `apim-aiplz-<env>-eus2-<sfx>` (Standard v2), private endpoint `pe-apim-aiplz-<env>`, logger `appi-logger`, diagnostics (`GatewayLogs` only, never `GatewayLlmLogs`), four `aiplz-*` named values, roles; with `usage_pipeline_enabled` also the logger `usage-eventhub-logger` (off in the lab) | pipeline, per env; **lab-up applies it, lab-down destroys it** |
| `modules/` | `naming`, `network-hub`, `private-dns`, `monitoring`, `usage-pipeline` (optional, off in the lab: ADR-051), `foundry`, `deid-service` (optional, off in the lab: ADR-048 in aiplz-gateway-config), `apim-gateway`, `gateway-entra-app`, `governance`, `agent-landing-zone` (one per agent workload with an `agents` map, ADR-052; the telemetry contract every agent sets, ADR-049; optional Foundry agents, ADR-050; the Key Vault for the agents' gateway keys, ADR-053) | used by the stacks; `naming` and `agent-landing-zone` are also released by tag to the other repositories |
| [`functions/usage-ledger/`](functions/usage-ledger/README.md) | the usage ledger function (Python, Event Hubs trigger → Logs Ingestion API) and `usage_schema.json`, the ledger's columns | the CD's `platform_<env>_usage_ledger` stage, only where the usage pipeline is on |
| [`pipelines/`](pipelines/README.md) | shared ADO templates, this repo's CI/CD, `lab-up`, `lab-down` (the agents follow lab-up from their own projects) | Azure DevOps |
| `environments/` | `<env>/<stack>.tfvars`, `shared/governance.tfvars`: non-secret values only | |
| [`docs/adr/`](docs/adr/README.md) | ADR-028 onwards (ADR-047: one Azure DevOps project per agent workload; ADR-052: one landing zone per agent workload, several agents per landing zone; ADR-049: tracing by default, masked content in the central workspace; ADR-050: Foundry prompt agents through a public, identity-only gateway entrance; ADR-051: per-request usage events through Event Hub, optional; ADR-053: products and subscription keys on top of Entra identity) | |

Values (names, ranges, capacities) come from the design: `lab-guide/src/data.py`.

## Stacks and their order

```text
bootstrap (once, owner) ─► governance (shared) ─► per env: network ─► monitoring ─► identity ─► ai-services ─► gateway
                                                                                                    ▲ lab-up applies (2 passes)
                                                                                                    ▼ lab-down destroys
```

- Each stack has its own state in `tfstate-platform` (`shared/governance.tfstate`, `<env>/<stack>.tfstate`) and a
  partial `backend "azurerm" {}`; pipelines pass the backend settings.
- Stacks never read each other's state: every stack computes names with `modules/naming` and looks the others'
  resources up by name (`data` sources). Resource groups come from bootstrap.
- **gateway, two passes (ADR-035)**: pass 1 creates APIM with public access on (Azure refuses it closed), pass 2
  closes it, unless the environment has Foundry prompt agents (`foundry_agents_enabled`, ADR-050): then public access
  stays on for `/foundry/openai`: both entrances ask for a gateway key first (ADR-053) and `/openai` refuses every
  public source in its policy (T2). The apply job applies,
  re-plans and applies again while changes remain (`maxPasses: 2`).
- lab-down destroys only `stacks/gateway`; VNets, DNS zones, Foundry, monitoring, the Entra app and state stay.

## Who runs what, with which identity

| What | Who | Identity |
|---|---|---|
| `bootstrap/` | the owner, from the laptop, once | the owner's own Azure CLI login (see [bootstrap/README.md](bootstrap/README.md)) |
| plan of any stack (CI, CD, lab-up) | pipeline | `id-aiplz-platform-plan-<env>` via `sc-aiplz-platform-<env>-plan`: Reader on the subscription, the custom *aiplz Terraform Plan Reader* on the four platform resource groups, Blob Data Reader on `tfstate-platform`, Graph `Application.Read.All` |
| apply of the env stacks, lab-down | pipeline (prod waits for the `aiplz-platform-prod` approval; teardown does not, ADR-028) | `id-aiplz-platform-apply-<env>` via `sc-aiplz-platform-<env>-apply`: Contributor + RBAC Administrator limited to ten roles on the four platform resource groups, Blob Data Contributor on `tfstate-platform`, Graph `Application.ReadWrite.OwnedBy` and `Application.Read.All` |
| apply of governance | pipeline, prod connections | `id-aiplz-platform-apply-prod`, plus Resource Policy Contributor and Cost Management Contributor on the subscription |

Roles the stacks assign (the bootstrap's ABAC condition allows exactly these): Network Contributor and Private DNS
Zone Contributor (network stack, to `id-aiplz-gwcfg-apply-<env>`); API Management Service Contributor (gateway stack,
to the same identity); Cognitive Services OpenAI User, Cognitive Services User and Monitoring Metrics Publisher
(gateway stack, to APIM's system identity; Cognitive Services User also covers the gateway's Language PII detection,
aiplz-gateway-config ADR-048); DeID Realtime Data User (gateway stack, to APIM's system identity, only when the
optional de-identification service is on); with the optional usage pipeline (ADR-051) Azure Event Hubs Data Sender
(gateway stack, to APIM's system identity, on the usage event hub) and Azure Event Hubs Data Receiver, Storage Blob
Data Owner and Monitoring Metrics Publisher (monitoring stack, to the usage ledger function's identity). Nothing in
this repository holds a secret: pipelines federate, the gateway and the apps use managed identities, App Insights and
Foundry have local authentication off.

## What the other repositories rely on

- `modules/naming` and `modules/agent-landing-zone`, released by tag (`?ref=v1.0.0`), and the pipeline templates and
  scripts on the protected branch `release/v1` (ADR-054: prod's branch check refuses a tag); the agent projects read
  them across projects (their build identity is a Reader here). A template fix reaches them through a pull request
  into `release/v1`.
- lab-up's stage `lab_prove_<env>`: each agent project's `<repo>-up` triggers on it (pipeline resource, stage filter).
- APIM `apim-aiplz-<env>-eus2-<sfx>` with logger `appi-logger`, the service-level `applicationinsights`
  diagnostic (metrics on) and the named values `aiplz-env`, `aiplz-tenant-id`, `aiplz-gateway-app-client-id`,
  `aiplz-gateway-audience` (brief §5.6); with the usage pipeline also the logger `usage-eventhub-logger` (ADR-051).
  Its public access follows `foundry_agents_enabled` (dev and prod: on, for the Foundry entrance `/foundry/openai`).
- The Foundry account, App Insights and the hub network, found by name.
- The agent landing zone's telemetry contract (ADR-049): each container agent identity's Monitoring Metrics Publisher
  role on App Insights and the output `telemetry_env`, the environment every agent container sets. Every agent is
  traced to the central workspace by default; message content stays off in the agents' spans and reaches the logs only
  masked, from the gateway (aiplz-gateway-config ADR-048).
- The agent landing zone's optional Foundry agents (ADR-050, ADR-052): one Foundry resource per landing zone (kind
  AIServices, project management on, no model deployments) and one project per Foundry agent, whose Agent Service v2
  prompt agents use the platform's models through the gateway's Foundry entrance; `foundry_setup` basic
  (Microsoft-managed agent state) or standard (Cosmos DB, Storage, AI Search in the landing zone, shared by its
  projects and declared as each project's capability settings). T12 (`scripts/t12_foundry_agent.py`) proves the path.
- Rights for `id-aiplz-gwcfg-apply-<env>`: API Management Service Contributor on APIM, Network Contributor on the hub
  VNet, Private DNS Zone Contributor on `privatelink.azure-api.net`.

## Offline checks

Nothing below contacts Azure, Entra or Azure DevOps. Requirements: Terraform 1.14.5 exactly, the version the pipelines
use (`.terraform-version`, which tfenv follows: guide step 1.1), tflint with the azurerm ruleset 0.33.0
(`make lint-init`), checkov, ruff and pytest; terraform-docs for `make docs`. `make lint` fails on any finding, as CI
does.

```bash
make all                       # fmt-check, validate, test, tfvars-check, lint, checkov, python
make test                      # terraform test (mock providers) in every module and stack
make tfvars-check              # plans every stack with the committed environments/*.tfvars (mocked)
make all TFLINT=~/bin/tflint CHECKOV=~/venv/bin/checkov TF_DATA_ROOT=/tmp/tfdata/aiplz-platform
```

`.terraform/` never lands in this (OneDrive-synced) folder: the Makefile gives every configuration its own
`TF_DATA_DIR` under `TF_DATA_ROOT` (default `$TMPDIR/tfdata/aiplz-platform`). Root configurations keep their
committed `.terraform.lock.hcl` (linux_amd64 + darwin_arm64; refresh with
`terraform providers lock -platform=linux_amd64 -platform=darwin_arm64`); modules have none.

Checkov exceptions are inline (`#checkov:skip=<id>:<reason naming the ADR or lab compromise>`), never global.

## Read the design

Open `../lab-guide/index.html`: 02 Personas & repos · 03 Architecture · 04 Network & DNS · 05 AI gateway ·
06 Identity & access · 07 Agent landing zone · 09 Delivery pipelines · 10 Observability & FinOps ·
11 Security & guardrails · 12 Setup guide · 13 Prove it: tests · 14 Operate & teardown · 15 Decisions.
