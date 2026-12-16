# Zava Landing Zones — Analysis of the Reference Repositories

> Status: discovery (read-only analysis of the upstream repos). Nothing in this file is an
> Zava decision; decisions are recorded separately as ADRs.
> IaC language for Zava: **Terraform** (stated by the owner).

Snapshot analysed (Nov 2026):

| Repo | Upstream | Commit / release | IaC | What it really is |
|---|---|---|---|---|
| `Enterprise-Scale` | Azure/Enterprise-Scale | `fab1cb2` (AMBA update) | ARM JSON (portal accelerator) | ALZ **reference implementation + policy library** for the platform landing zone |
| `terraform-ai-gateway-landing-zone` | Azure/terraform-ai-gateway-landing-zone | `74bddfd`, release.json `master-version 1.0.3` | Terraform (AVM, azurerm `~> 4.81`, azapi `~> 2.12`, TF 1.16.5) | Terraform port of **AI Citadel Governance Hub** (centralised AI gateway on APIM) |
| `agent-landing-zone` | Azure/agent-landing-zone | `v7.5.2` | Bicep **and** Terraform (parity), driven by `azd` + Python hooks | Successor of **GPT-RAG**: foundation + reference agent app (UI, orchestrator, ingestion, MCP) on Foundry |
| `zava-lz` | — | empty | — | Zava's own implementation (this folder) |

---

## 1. How the three repos fit together (layer model)

```text
L0  Tenant foundation      Entra tenant · break-glass · PIM · Conditional Access · billing (EA/MCA)
                           ───────────────────────────────────────────────────────────────────────
L1  Platform landing zone  Management groups · Azure Policy · RBAC · Management (LAW, AMA, Defender, AMBA)
    (Enterprise-Scale /    Connectivity (hub VNet or vWAN, Firewall, DNS resolver, private DNS zones, VPN/ER,
     ALZ Terraform)        Bastion, DDoS) · Identity (DCs) · Security (Sentinel) · Subscription vending
                           ───────────────────────────────────────────────────────────────────────
L2  AI platform            Centralised AI Gateway (APIM) + Foundry model backends + PII/Content Safety
    (AI Gateway LZ /       + usage/chargeback pipeline + API Center registry (LLM, MCP tools, A2A agents)
     "Citadel")            Lives in a vended *Corp* subscription per environment, spoke of the L1 hub
                           ───────────────────────────────────────────────────────────────────────
L3  Agent / application    Per-application spoke: Foundry account+project (Agent Service, standard setup),
    landing zones          AI Search / Foundry IQ, Cosmos, Storage, Key Vault, App Config, ACA + ACR,
    (Agent LZ)             the agent app itself. Consumes models through L2, egress/DNS through L1
```

Microsoft's AI Landing Zones FAQ states the same split: shared services (firewall, DDoS, Bastion,
jump boxes) belong to the platform landing zone; resources specific to an agentic application belong
to the AI landing zone. In "Platform Landing Zone mode" the AI LZ hides APIM because the gateway is
managed centrally — exactly the L2/L3 split above.

---

## 2. Enterprise-Scale (Azure Landing Zones reference implementation)

### 2.1 What it contains

- `eslzArm/` — the portal accelerator: `eslzArm.json` (≈10.4k lines, ~260 parameters) orchestrating
  tenant-scope deployments of `managementGroupTemplates/`, `subscriptionTemplates/`,
  `resourceGroupTemplates/`.
- `src/resources/Microsoft.Authorization/` — the **ALZ custom policy library**: 159 policy
  definitions, initiatives (`policySetDefinitions/`), custom role definitions. This is the part that
  survives into every IaC flavour (Bicep, Terraform) through the ALZ Library.
- `docs/wiki` — **frozen**. Every page says documentation moved to
  <https://azure.github.io/Azure-Landing-Zones/>.
- `examples/`, `tests/policy` (Pester-based policy tests), `.github` (policy test workflows).

### 2.2 Management group hierarchy (current defaults in the template)

```text
Tenant Root Group
└── <prefix>                         (intermediate root, e.g. "zava")
    ├── <prefix>-platform
    │   ├── -management
    │   ├── -connectivity
    │   ├── -identity
    │   └── -security                 ← newer addition (Sentinel / security tooling)
    ├── <prefix>-landingzones
    │   ├── -corp                     (connected to hub, no public endpoints)
    │   ├── -online                   (internet-facing)
    │   └── -local                    ← Azure Local / disconnected operations ("ALDO" policy)
    ├── <prefix>-sandboxes
    └── <prefix>-decommissioned
```

`singlePlatformSubscriptionId` allows collapsing all platform roles into one subscription
(cost/simplicity option for small estates).

### 2.3 What gets deployed / assigned (by area)

| Area | Main parameters / assignments |
|---|---|
| Management | Log Analytics (`retentionInDays`), AMA DCRs (VM Insights, Change Tracking, Defender for SQL), Update Manager, user-assigned MI for AMA, **AMBA** (Azure Monitor Baseline Alerts) per area |
| Security | Defender for Cloud plan toggles (`enableAscFor*`: Servers, VA, OSS DB, Cosmos, App Services, Storage, SQL, SQL on VM, Key Vault, ARM, **APIs**, CSPM, Containers), MDE, security contact email |
| Connectivity | Hub-and-spoke **or** Virtual WAN, Azure Firewall (SKU, zones, DNS proxy), VPN/ER gateways (AZ SKUs), Bastion, **Private DNS Resolver**, private DNS zones for Private Link, DDoS Network Protection, AVNM, secondary region hub |
| Identity | Policies on identity sub: deny mgmt ports, deny PIP, subnet NSG, VM backup |
| Landing zones | Deny IP forwarding, mgmt ports from Internet, subnet without NSG, storage w/o HTTPS, AKS privileged/escalation/HTTP, classic resources, unmanaged disks; TLS/SSL enforcement; VM/VMSS/Arc monitoring; VM backup; SQL audit/TDE/threat; Key Vault & backup guardrails; Trusted Launch; zone resilience audit |
| Corp only | **Deny public endpoints** for PaaS, **DINE private DNS zone groups**, deny PIP on NIC, deny hybrid networking, audit PE DNS zones |
| Workload "guardrail" initiatives | `Enforce-Guardrails-*` for APIM, App Services, Automation, Bot Service, **CognitiveServices**, Compute, **ContainerApps**, ACI, **ACR**, **CosmosDb**, Data Explorer, ADF, Event Grid, **EventHub**, **KeyVault**, AKS, **MachineLearning**, MySQL, Network, **OpenAI**, **PostgreSQL**, SQL, Service Bus, **Storage**, Synapse, AVD — each assignable to a chosen MG (`ws*SelectorMG`) |
| Encryption | `Enforce-Encryption-CMK` (customer-managed keys) initiative |
| Regulatory | `regulatoryComplianceInitativesToAssign` + parameters for **HITRUST/HIPAA**, Canada PBMM, NZ ISM, Aus ISM, Sovereign baselines, etc. |
| Sandbox / Decommissioned | `Enforce-ALZ-Sandbox` (deny hybrid networking/peering), `Enforce-ALZ-Decomm` (deny all, shut down VMs) |

AI-relevant ALZ guardrails (from the initiative definitions):

- `Enforce-Guardrails-OpenAI`: deny outbound network access, deny/require network ACLs, **require
  managed identity**, **deny local (key) auth** (+ Modify to disable it), customer-owned storage,
  deny public network access on Azure AI, audit Private Link, diagnostic settings.
- `Enforce-Guardrails-CognitiveServices`: AI Search SKU, disable local auth, disable public endpoint,
  Cognitive Services public network access (Modify), managed identity, customer storage, resource logs.
- `Enforce-Guardrails-MachineLearning`: local auth, public network, idle shutdown, allowed
  registries/modules/python packages, legacy mode, private link.

### 2.4 Why we will NOT deploy this repo directly (Terraform)

- It is ARM/portal. For Terraform, the current Microsoft path is the **ALZ IaC Accelerator** with the
  **`platform_landing_zone` Terraform starter module**, built on Azure Verified Modules:
  `avm-ptn-alz` (MGs, policy, RBAC via the `Azure/alz` provider + ALZ Library), `avm-ptn-alz-management`,
  `avm-ptn-alz-connectivity-hub-and-spoke-vnet` / `avm-ptn-alz-connectivity-virtual-wan`, and
  `avm-ptn-alz-sub-vending` for landing zone subscriptions.
- The older `caf-enterprise-scale` Terraform module was archived on 1 Aug 2026 (extended support
  only) according to several secondary sources — do not start new work on it.
- What we take from this repo: the **design** (MG hierarchy, archetypes), the **policy semantics**
  (which guardrail lands at which scope), and the **regulatory hooks** (HIPAA/HITRUST). In Terraform
  those arrive via the ALZ Library archetypes, which we can override (archetype overrides /
  policy default values) instead of copying JSON.

---

## 3. terraform-ai-gateway-landing-zone (AI Citadel Governance Hub, Terraform)

### 3.1 Architecture

Centralised "AI hub gateway": every team consumes LLMs, tools (MCP) and agents (A2A) through **one
governed APIM** per environment. APIM fronts Foundry model deployments (and optionally Azure OpenAI,
AWS Bedrock, Gemini, Anthropic, any OpenAI-compatible endpoint), enforces auth, model allow-lists,
token limits/quotas, PII anonymisation/blocking, content safety, semantic cache, and emits usage for
chargeback.

```text
rg-<workload>-<env>   (vended Corp spoke)
  VNet: snet-apim · snet-pe · snet-agent · snet-ase · snet-cicd (· snet-logic)
  APIM ──► Foundry (models, PII, Content Safety) · AI Search · MCP servers · A2A agents
   │ usage metrics / events
   ▼
  Event Hub ──► Logic App Standard (ASE v3, keyless) ──► Cosmos DB (usage-db) ──► Power BI
  Key Vault · Log Analytics · App Insights · API Center · Azure Managed Redis (semantic cache)
```

### 3.2 Stack model (one Terraform state per stack)

| # | Stack | Owns | Notes |
|---|---|---|---|
| 0 | bootstrap | state storage account (container per stack), workload RG, **plan + apply UAMIs with GitHub OIDC** | run once by a human (Contributor + UAA). In an ALZ, vending provides RG + identities |
| 1 | identity | Entra app registration (JWT audience; app roles `Model.Invoke`, `MCP.Invoke`, `Agent.Invoke`) | needs Graph rights — usually kept off the pipeline |
| 2 | network | `greenfield` VNet+DNS, **`alz_spoke`** subnets/NSGs/UDR in vended VNet, or `byo` (skipped) | |
| 2b | app-hosting | ILB **App Service Environment v3** | **2–4 h** to create |
| 3 | platform | APIM, KV, Foundry (+ models), Cosmos, Event Hub, Redis, API Center, LAW/App Insights, Logic App | APIM 45–90 min |
| 4 | gateway-config | named values, shared policy fragments, non-LLM backends, service APIs | |
| 5 | llm-backend-onboarding | LLM backends/pools derived from Foundry deployments, routing, aliases, circuit breakers, LLM APIs | |
| 6 | access-contracts (×N) | per use case: APIM product + subscription + policy, keys to Key Vault (write-only), Foundry connection | **one state per use case** |

Design rules enforced in CI: stack → custom module → AVM module only; no `terraform_remote_state`
(stacks find each other by **deterministic names**: `<prefix>-<workload>-<env>[-<seed>]`); one AVM
version per module; secrets never in state (ephemeral reads, `value_wo` write-only args); every
environment's tfvars live in a **separate private config repo**; plan identity read-only, apply
identity scoped to the workload RG.

Operational tooling: `Taskfile.yml` (`task bootstrap/up/plan-all/contract/down/validate`),
`scripts/preflight.py` (detects blocking Deny policies *before* the 60-min APIM create), CI =
fmt + tflint + terraform-docs + repo rules + checkov + gitleaks + mocked `terraform test`; plan on PR,
apply on merge dev→test→prod with environment approvals, **nightly drift** workflow, weekly e2e.

### 3.3 Key configuration axes

| Axis | Options |
|---|---|
| `network_mode` | `greenfield` · `alz_spoke` · `byo` (no in-place migration between them) |
| APIM SKU × `vnet_mode` | Developer/Premium: `none`/`external`/`internal`; StandardV2/PremiumV2: `none`/`integration` (+PE); PremiumV2: `injection` |
| Usage pipeline | `ase_v3` (keyless, no shared-key storage, expensive & slow) or `workflow_standard` (needs storage shared key → conflicts with ALZ `Deny-Storage-Shared-Key`) |
| Auth | subscription key always; **Entra JWT + app roles opt-in per contract**; Foundry `ProjectManagedIdentity` connections |
| Monitoring | own LAW or central LAW; AMPLS (join hub AMPLS — one per DNS); diagnostics by Terraform or by Policy (`policy_managed_diagnostics`) |
| Features | PII redaction/anonymisation/blocking + PII audit events, content safety, semantic cache, API Center, MCP samples, unified AI API, realtime, document intelligence, AI Search |

### 3.4 Contract with the platform team (what L2 needs from L1) — from `platform-team-requests.md`

| # | Request | Detail |
|---|---|---|
| P1 | Subscription vending | one Corp subscription per environment, budget + tags |
| P2 | Spoke VNet | ≥ /22 per env/region (/21 with agents + MCP), peered to hub, UDR 0/0 → hub firewall; APIM subnet sizing by mode; PE /26, agent /24, ASE /24, CI runner /27 |
| P3 | Hub DNS | `privatelink.openai.azure.com`, `privatelink.services.ai.azure.com`, `privatelink.azure-api.net`, `privatelink.redis.azure.net` (**not in the ALZ DINE set**), ASE zone resolution, per-FQDN APIM zones for internal/injection (never apex `azure-api.net`) |
| P4 | DNS/network RBAC | `privateDnsZones/join/action`, VNet join on hub/resolver, Network Contributor on spoke |
| P5 | Firewall rules | APIM management-plane dependencies, Foundry agent egress allow-list, ASE outbound, external LLM endpoints, runner egress |
| P6 | **Policy exemptions** | MCSB "APIM calls to backends should be authenticated" (false positive when Deny); **ALZ `Enforce-GR-APIM` `Deny-Apim-Sku-Vnet` blocks every V2 SKU** (no parameter fix); `Deny-Storage-Shared-Key` for Workflow Standard |
| P7 | Pipeline identities | plan + apply UAMIs with federated creds, Graph perms |
| P8 | Private CI runners | GitHub private networking or self-hosted |
| P9 | ALZ-shaped sandbox MG | for convergence testing |
| P10 | Cost approval | ASE v3 + Isolated v2; APIM Premium units |
| P11 | Hub AMPLS | Monitoring Contributor; central LAW must keep **public query enabled** (Logic App connector queries via ARM) |

### 3.5 Gotchas found that affect Zava decisions

1. ALZ Corp + APIM V2 SKUs ⇒ mandatory policy exemption; classic Premium `internal` needs none but is
   the most expensive SKU (and APIM classic Premium is per-unit priced).
2. ALZ `Deny-Storage-Shared-Key` ⇒ either ASE v3 (2–4 h deploy, fixed cost) or an exemption.
3. Private monitoring is only partly private: the workspace must accept public queries or the usage
   export silently returns nothing.
4. Key Vault secret expiry (ALZ KV guardrail: max 90 days) is handled by rotation (60/90 days).
5. Several Foundry/APIM/Redis private DNS zones are not covered by the ALZ DINE policy → Terraform
   binds them, or we extend the policy.
6. Semantic cache partitions by subscription + model only; Redis uses access keys (APIM limitation).
7. Usage events record client IP; prompts/completions are not stored by the usage pipeline, but
   `pii-state-saving` stores PII and must never be used with real data.

---

## 4. agent-landing-zone (formerly GPT-RAG)

### 4.1 What it is

A **product**, not just a foundation: infra (`infra/bicep` and `infra/terraform`, co-maintained with
bidirectional parity, ADR-0028) + post-provision Python configurators (`config/`: Foundry, Search /
Foundry IQ, Container Apps, governance/audit seeding, App Configuration) + `azd` lifecycle hooks
(`scripts/pre*/post*` in sh and pwsh) + four application components pinned in `manifest.json`:
`agent-app-ui` (Chainlit + BFF), `agent-app-orchestrator` (Microsoft Agent Framework),
`agent-app-ingestion`, `agent-app-mcp` (NL2SQL MCP server). `infra/` was incorporated from
`bicep-ptn-aiml-landing-zone v2.7.3` (the AI LZ Bicep pattern).

### 4.2 Terraform root (`infra/terraform`)

- **Single integrated root** (≈6.3k lines across domain files: networking, foundry, compute, data,
  identity, monitoring, durable, postgresql). Not stacked.
- **222 inputs** (213 mirror Bicep in camelCase + 9 Terraform-only), 64 uppercase outputs consumed by
  hooks. Inputs are generated into `main.tfvars.json` by a Python adapter from `main.parameters.json`
  (azd env substitution).
- Exact provider pins: azurerm `= 4.81.0`, azapi `= 2.13.0`, modtm, random, time; Terraform ≥ 1.13.
- AVM resource modules for VNet/subnets, firewall + policy, route table, NAT GW, App Gateway, Bastion,
  public IP, private DNS, Key Vault, App Config, ACR, LAW, Search, PostgreSQL; **Foundry resources are
  raw `azapi_resource`** (account, project, deployments, connections, account/project
  **capability hosts** = Agent Service *standard setup* with BYO Storage/Cosmos/Search, Bing,
  Search shared private links).
- **azd caveat (important for an enterprise)**: azd 1.37.1 runs `init -upgrade` and passes
  `-lock=false` to plan/apply — **state locking is disabled**. The README itself says shared/prod
  states need an external single-executor serialization. That is a strong argument against using azd
  as the production deployment engine.

### 4.3 Deployment modes and hub integration

| Input | Meaning |
|---|---|
| `deploymentMode` | `standalone` (own VNet, own firewall Basic/Standard, own Bastion/jumpbox) or `ailz-integrated` (spoke of a platform hub) |
| `networkIsolation` | private networking on/off |
| `useExistingVNet` / `existingVnetResourceId` | BYO spoke VNet (e.g. vended) |
| `hubIntegrationEgressNextHopIp` / `hubIntegrationExistingRouteTableResourceId` | default route to hub firewall (mutually exclusive with local firewall) |
| `hubIntegrationHubVnetResourceId`, `hubIntegrationCreateHubPeering`, gateway transit flags | peering to the hub |
| `existingPrivateDnsZone*ResourceId` (×15) + `policyManagedPrivateDns` | use central hub zones / let ALZ DINE policy create zone groups |
| `existingLogAnalyticsWorkspaceResourceId`, `existingApplicationInsights*` | central observability |
| `existingBastionResourceId`, `existingNatGatewayResourceId`, `existingJumpboxResourceId` | reuse platform assets |
| `createResourceGroup`, `createApplicationResourceGroup`, `createNetworkResourceGroup` | RG ownership (Foundry/app/network split, ADR-0023/0024) |

Default address plan is `192.168.0.0/21` with up to 12 subnets (agent /24, ACA /24, PE /26, Bastion,
Firewall + Firewall mgmt, GatewaySubnet, App Gateway /27, jumpbox /27, DevOps agents /27,
application-PE /26, Power Platform /24 delegated, **AI Gateway /24 delegated to
`Microsoft.Web/serverFarms`** for APIM v2 integration). It must be overridden to fit an enterprise
IPAM plan.

### 4.4 Application/runtime choices (relevant for hospital use)

- `ORCHESTRATION_HOST`: `hosted` (Foundry Hosted Agents, default) or `container_apps`;
  `APPLICATION_MODE`: `conversational` / `workflow` / `both` (MAF workflows on Durable Task Scheduler).
- Retrieval: **Foundry IQ** knowledge bases (default) or classic AI Search; **document-level
  authorization** via `rbacScope` permission metadata; **user delegation (OBO) by default**
  (`HOSTED_AGENT_AUTH_MODE=user_delegated`) vs `service_identity` (ADR-0038).
- Runtime egress is declared per component in `app-definition.json` and **reconciled into an Azure
  Firewall rule collection group at priority 400** by the hooks (ADR-0025) — i.e. the application
  lifecycle writes firewall rules. In a hub model this conflicts with central firewall ownership
  (externally managed policies get "plan only").
- Governance seeding: audit events, pseudonymisation HMAC key in Key Vault, RAI policies and
  blocklists (`config/aifoundry/raipolicies.json`, `raiblocklist.json`).
- Grounding with Bing optional (default off) — data leaves the tenant boundary.
- Supports **new deployments only** (ADR-0018): no in-place upgrade path between major versions.

---

## 5. Cross-repo integration contract (what Zava's own code must provide)

| Needed by L2 / L3 | Provided by L1 in Zava |
|---|---|
| Vended subscription in the right MG, tagged, with budget | sub-vending (`avm-ptn-alz-sub-vending`) |
| Spoke VNet from IPAM plan, peered to hub, UDR 0/0 → firewall | sub-vending (VNet + peering) or the workload stack (subnets) — **decision** |
| Hub firewall private IP, rules for APIM/Foundry/ASE/ACR/runner egress | connectivity stack + firewall policy ownership model — **decision** |
| Central private DNS zones (standard ALZ set + openai, services.ai, azure-api.net, redis.azure.net, ACA, durable task, etc.) + resolver | connectivity stack + DNS policy — **decision** |
| Central LAW, AMPLS, Defender, Sentinel | management/security stack |
| Policy archetypes compatible with APIM v2, Logic App, Foundry, ACA | policy overrides / exemptions-as-code — **decision** |
| Pipeline identities (plan/apply UAMIs, OIDC), state storage | bootstrap per layer — **decision** |
| Private runners that reach private data planes | DevOps/runner spoke — **decision** |
| Entra app registrations (gateway audience, app roles), groups | identity/Entra layer — **decision** |

## 6. Conflicts and risks already visible

| # | Conflict | Where |
|---|---|---|
| R1 | APIM StandardV2/PremiumV2 blocked by ALZ `Deny-Apim-Sku-Vnet` in Corp | gateway P6 |
| R2 | Logic App Workflow Standard vs `Deny-Storage-Shared-Key` | gateway D3 |
| R3 | Usage export needs LAW public query; healthcare usually wants private-only | gateway P11 |
| R4 | Agent LZ hooks write firewall rules; hub firewall is platform-owned | agent LZ ADR-0025 |
| R5 | azd disables Terraform state locking | agent LZ TF README |
| R6 | Default address spaces (192.168.0.0/21, 10.x /22) collide unless an IPAM plan exists | both |
| R7 | DINE private-DNS policy does not cover all AI zones | gateway P3 |
| R8 | Grounding with Bing, external LLM providers, Global Standard deployments: PHI residency / BAA scope | both AI repos |
| R9 | Semantic cache + PHI (cache returns another user's answer within same contract) | gateway §6.9 |
| R10 | Cost: Firewall Premium, DDoS, APIM Premium, ASE v3, Bastion — large fixed monthly cost for a personal lab | all |
| R11 | Agent LZ: no in-place upgrades between majors; Bicep/TF names are not compatible — never switch provider on an environment | agent LZ |
| R12 | Provider pins: both AI repos are on azurerm 4.81; AzureRM 5.x exists — mixing versions across layers needs a policy | both |

## 7. Sources

- Repos as cloned in this folder (paths above).
- [ALZ Terraform starter module (platform_landing_zone)](https://azure.github.io/Azure-Landing-Zones/accelerator/startermodules/terraform-platform-landing-zone)
- [ALZ Terraform docs](https://azure.github.io/Azure-Landing-Zones/terraform) · [Migration from caf-enterprise-scale](https://azure.github.io/Azure-Landing-Zones/terraform/migration) · [Sub vending (Terraform)](https://azure.github.io/Azure-Landing-Zones/sub-vending/tf)
- [AI Landing Zones](https://azure.github.io/AI-Landing-Zones) · [FAQ](https://azure.github.io/AI-Landing-Zones/architecture/faq) · [AI Gateway Landing Zone](https://azure.github.io/AI-Landing-Zones/ai-gateway-landing-zone/) · [AI Citadel Blueprint](https://azure.github.io/AI-Landing-Zones/ai-gateway-landing-zone/blueprint/)
