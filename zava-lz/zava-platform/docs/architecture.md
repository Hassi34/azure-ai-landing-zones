# Zava — Overall Architecture

Status: **code written, nothing deployed** (design decided 2026-11-14/15; code written 2026-11-16). Every
Terraform root in `zava-platform` (bootstrap, identity, platform, vending, modules, pipelines) and
`zava-ai-platform` (gateway, agent landing zone) passes `terraform validate` and its mocked
`terraform test` suite; nothing has been applied to Azure, Entra or Azure DevOps. The agent portal and the
staff knowledge assistant are design only.
This document lives in `zava-platform`. Platform and organisation-wide decisions:
[adr/README.md](adr/README.md); platform design: [design.md](design.md). Reference analysis of the upstream
repos: [discovery/01-reference-repos-analysis.md](discovery/01-reference-repos-analysis.md).

ADR references name the repository: "platform ADR-nnnn" = `zava-platform`, "ai-platform ADR-nnnn" =
`zava-ai-platform`, "gateway-config ADR-nnnn" = `zava-ai-gateway-config`, "portal ADR-nnnn" =
`zava-agent-portal`, "ska ADR-nnnn" = `zava-staff-knowledge-assistant`. All open decisions
(OD-01…OD-51) are resolved (§15).

---

## 1. Purpose and constraints

| Topic | Decision | ADR |
|---|---|---|
| Purpose | Reusable blueprint for the hospital **and** a lab; every layer has a *lab* and a *production* profile | [platform ADR-0028](adr/ADR-0002-zava-is-both-a-reusable-blueprint-and-a-lab.md) |
| Regulation | US HIPAA / HITRUST | [platform ADR-0029](adr/ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md) |
| Data | Synthetic only, controlled as if PHI | [platform ADR-0030](adr/ADR-0004-synthetic-data-only-with-controls-built-as-if-phi-were-prese.md) |
| Budget | $300–$1,000 per month (lab profile); budget + alerts per subscription (~$970 total) | [platform ADR-0031](adr/ADR-0005-monthly-cost-envelope-of-300-1-000.md), platform ADR-0062, ADR-0078 |
| Cost control | Expensive components toggled with `enable_*` variables and a lab on/off pipeline | [platform ADR-0032](adr/ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md), platform ADR-0059 |
| Realism | Greenfield, cloud-only identities, no on-prem network, no EHR; RBAC designed for separate teams | [platform ADR-0033](adr/ADR-0007-simulate-separate-teams-assume-a-greenfield-cloud-only-hospi.md) |
| Tenant | Existing contoso.com tenant with Microsoft 365, Entra ID Free; no sign-in log export accepted | [platform ADR-0049](adr/ADR-0023-existing-microsoft-365-tenant-on-entra-id-free.md), platform ADR-0064 |
| IaC | Terraform (azurerm ≥ 4.81 < 5.0), plain CLI in Azure DevOps pipelines | [platform ADR-0036](adr/ADR-0010-run-terraform-with-the-plain-cli-in-pipelines.md), platform ADR-0060 |

## 2. Layer model

```text
L0  Tenant          Entra ID (Free) · break-glass · Security Defaults · groups, app registrations,
                    Foundry-provisioned agent identities (identity stack in zava-platform)
L1  Platform        Management groups (+ canary tree) · ALZ policy + ai-platform / corp-phi archetypes
                    Management (central LAW, AMBA, Defender) · Connectivity (hub, Firewall, DNS Resolver,
                    private DNS + custom DNS policies, Bastion, jumpbox, AMPLS, AVNM IP pools)
                    DevOps spoke (shared Managed DevOps Pool) · Subscription vending
L2  AI platform     AI gateway (APIM, Azure OpenAI in Foundry, PII anonymisation, Content Safety, usage,
                    API Center, AI trace workspaces) · Agent portal (public SPA, Online landing zone)
L3  Agent LZs       Agent landing zone template → workloads (first: staff knowledge assistant, Corp-PHI)
```

## 3. Management groups and subscriptions

```text
Tenant Root Group
├── zava
│   ├── zava-platform
│   ├── zava-platform              [1] sub-platform    (free trial: state, identities, DevOps spoke + pool,
│   │   │                                                     central LAW, hub, firewall, DNS, Bastion, AMPLS, AVNM)
│   │   └── zava-ai-platform       [2] sub-aigw-dev    [3] sub-aigw-prod
│   ├── zava-landingzones
│   │   ├── zava-corp              (no subscription yet)
│   │   ├── zava-corp-phi          [4] sub-ska-dev     [5] sub-ska-prod
│   │   └── zava-online            [6] sub-portal      (dev + prod resource groups, two spokes)
│   ├── zava-sandbox
│   └── zava-decommissioned
└── zava-canary                    mirror tree (-canary suffix)   [7] sub-canary
```

Seven subscriptions (platform ADR-0120): `sub-platform` is the free-trial "Azure subscription 1" (`22222222-…`) holding
management, connectivity and identity together in the ALZ single-platform-subscription pattern (no Management,
Connectivity, Identity or Security child groups); the others are created by hand — billing is a Microsoft Customer
Agreement (individual), not MOSP as ADR-0087 assumed — and
adopted by Terraform (platform ADR-0019, platform ADR-0068). Names: `sub-<workload>-<env>`, or no environment suffix
for single-purpose subscriptions (platform ADR-0058, ADR-0081). The trial must be upgraded to pay-as-you-go when its credit
or 30 days run out (platform ADR-0120).

## 4. Network

| Topic | Decision | ADR |
|---|---|---|
| Regions | East US 2 primary; Central US DR — designed now, deployed later | platform ADR-0022 |
| Topology | Hub-and-spoke VNet | platform ADR-0034 |
| Supernet | `10.100.0.0/14`: East US 2 `10.100.0.0/16`, Central US `10.101.0.0/16`, `10.102.0.0/15` reserved | platform ADR-0035 |
| IP pools (AVNM in Connectivity, scope `zava`) | platform `10.100.0.0/20` (hub /22, DevOps spoke), non-prod `10.100.64.0/18`, prod `10.100.128.0/18`; vending takes the next free /22 | platform ADR-0067 |
| Spokes | /22 each, all vended: gateway dev/prod, assistant dev/prod, portal dev (non-prod pool) + prod (prod pool), DevOps (platform pool) | platform ADR-0055, ADR-0077, ADR-0086; portal ADR-0007 |
| Hub subnets | Firewall /26, Firewall mgmt /26, Bastion /26, GatewaySubnet /27 (reserved), resolver in /28 + out /28, jumpbox /28, hub PE /27 | platform ADR-0084 |
| Spoke subnets | Gateway: APIM /24, PE /26, Logic App /26, ASE /24 (reserved). Agent LZ: Agent Service /24, PE /25, Container Apps /24, ACR Tasks /27. Portal (each env): Container Apps /24, PE /26. DevOps: pool /24, PE /26 | platform ADR-0082 |
| Firewall | Basic (lab, toggleable; limits accepted) / Premium (production) | platform ADR-0036, ADR-0074 |
| Egress | Default deny; 0.0.0.0/0 → firewall; allow-lists per landing zone | platform ADR-0037 |
| Rule ownership | One rule collection group per landing zone in `zava-platform`, changed by PR | platform ADR-0038 |
| Spoke-to-spoke | Through the firewall | platform ADR-0043 |
| DNS | Private DNS Resolver; central zones; ALZ policy + custom policies (3-zone Foundry groups, azure-api.net, Container Apps, Durable Task, PostgreSQL); per-FQDN records for dev APIM in the platform repo | platform ADR-0039, ADR-0073 |
| Admin access | Bastion Basic + Windows Server (Azure Edition) B2s-class jumpbox, Entra sign-in, auto-shutdown, toggleable | platform ADR-0040, ADR-0070, ADR-0084 |
| Ingress | Workloads internal; agent portal SPA public; portal backend public ingress restricted to SWA + Entra | platform ADR-0041; portal ADR-0003, ADR-0007 |
| DDoS | None in lab (audit); Network Protection in production | platform ADR-0042 |
| Monitoring traffic | Hub AMPLS; ingestion Open → PrivateOnly once all resources joined; query Open | platform ADR-0046, ADR-0071 |

```text
                       Internet
                          │  Static Web Apps (SPA) ──► portal backend (public ingress, SWA + Entra only)
┌─────────────────────────┼────────────── East US 2 ────────────────────────────────────┐
│  Hub /22 (sub-platform): Azure Firewall · DNS Private Resolver · Bastion · jumpbox · AMPLS │
│     ▲ UDR 0/0         ▲ UDR 0/0          ▲ UDR 0/0          ▲ UDR 0/0                   │
│  DevOps spoke      AI gateway spokes   Assistant spokes    Portal spoke                 │
│  (platform pool)   dev/prod            dev/prod            dev + prod spokes            │
│  agent pool        APIM, Foundry, …    Foundry, Search, …  Container Apps backend       │
└────────────────────────────────────────────────────────────────────────────────────────┘
Central US: 10.101.0.0/16, same pool layout, deployed later
```

## 5. Identity and access

- Entra ID Free: two break-glass accounts, Security Defaults (MFA), group-based minimal standing roles;
  PIM, Conditional Access, access reviews and sign-in log export documented as hospital requirements
  (platform ADR-0052, platform ADR-0064).
- RBAC personas: Platform-Owners, Platform-Contributors, Network-Ops, Security-Ops, AI-Platform-Ops,
  App-&lt;name&gt;-Owners/Devs, FinOps-Readers, Auditors, Agent-Portal-Users; ALZ custom roles (platform ADR-0053).
- Identity stack (`zava-platform/identity`, pipeline-run) creates persona groups and app registrations:
  `app-aigw-dev/prod` (app roles `Model.Invoke`, `MCP.Invoke`, `Agent.Invoke`) and `app-portal-dev/prod`.
  App role assignments are made by `identity/assignments`, run by an administrator (platform ADR-0112);
  on Entra ID Free, portal users are assigned individually (platform ADR-0107). The SharePoint indexer app
  comes with the assistant (platform ADR-0110).
- Pipelines: plan + apply managed identities per layer/environment with workload identity federation,
  created by `zava-platform/bootstrap` for platform layers and by vending for landing zones (platform ADR-0013, platform ADR-0065).
- Agents: the Entra agent identities Foundry provisions; agent CA/ID Protection/governance documented
  (ai-platform ADR-0032). Data access: OBO for PHI, managed identity for non-sensitive corpora (ai-platform ADR-0022).

## 6. Governance and policy

- Policy as code via `avm-ptn-alz` + ALZ Library + Zava overrides (platform ADR-0028).
- DoNotEnforce first; enforce before the AI gateway is built (platform ADR-0030).
- HIPAA HITRUST initiative (audit) at `zava` (platform ADR-0031).
- Archetypes (platform ADR-0076): `ai-platform` = Corp rules + APIM, OpenAI, Cognitive Services, Event Hub,
  Cosmos DB, Key Vault, Storage guardrails. `corp-phi` = Corp rules + all AI/data guardrails + deny
  Grounding with Bing + require `DataClassification = PHI`.
- Healthcare tags enforced; CAF naming with short codes (platform ADR-0020, ADR-0021, ADR-0058).
- Exemptions as code; time-boxed ones expire after 90 days (platform ADR-0032, ADR-0075). Known: `Deny-Apim-Sku-Vnet`
  (gateway prod), `Deny-Storage-Shared-Key` (usage Logic App).
- Microsoft-managed keys; Purview out of scope.

## 7. Observability and security operations

| Topic | Decision | ADR |
|---|---|---|
| Platform/resource logs | Central workspace in Management; diagnostic settings by policy | platform ADR-0044, ADR-0047 |
| AI traces | Prompts, completions, tool calls, agent spans, evaluations — anonymised only, 30 days | ai-platform ADR-0010 |
| AI trace store | One AI trace workspace per environment in the gateway subscriptions; App Insights of gateway and agent landing zones bind to it | ai-platform ADR-0027 |
| LLM log safety | Test that APIM LLM logs are post-anonymisation; fallback: custom logging after anonymisation | ai-platform ADR-0028 |
| Retention | 90 days; 6 years for AzureActivity, Entra AuditLogs, Key Vault audit, APIM gateway logs, usage events, firewall logs | platform ADR-0045, ADR-0072 |
| Defender | Foundational CSPM + Defender for AI services | platform ADR-0048 |
| Alerting | AMBA + service health; no Sentinel | platform ADR-0049 |
| RPO/RTO | Tier0 platform: IaC rebuild, RTO 4 h · Tier1 prod PHI app + gateway prod: RPO 1 h, RTO 4 h · Tier2 portal/non-prod: 24 h/24 h · Tier3 sandbox: best effort | platform ADR-0063 |

## 8. AI platform — gateway

Fork of `Azure/terraform-ai-gateway-landing-zone` keeping network (alz_spoke mode), app-hosting (off in
lab), platform, gateway-config, llm-backend-onboarding, access-contracts; upstream bootstrap and identity
stacks removed (ai-platform ADR-0001, ADR-0030).

| Topic | dev | prod |
|---|---|---|
| Subscription / MG | sub-aigw-dev / ai-platform | sub-aigw-prod / ai-platform |
| APIM | Developer, internal VNet | StandardV2, VNet integration + private endpoint (exemption), toggleable |
| Models | Azure OpenAI in one Foundry account (East US 2), Data Zone Standard (US): `gpt-5-nano` + `text-embedding-3-small` (ai-platform ADR-0104) | same |
| PHI | Anonymised always — fragment in the LLM API policies | same |
| Safety | Azure AI Content Safety in the LLM API policies + deployment content filters | same |
| Auth | Subscription key + Entra JWT + app roles, every contract | same |
| Semantic cache | Off | Off |
| Usage | Event Hub → Logic App (Workflow Standard, private endpoint, 90-day exemption) → Cosmos DB → Power BI showback | same |
| Tools/agents | MCP and A2A through APIM, registered in API Center | same |
| Hostname | default `*.azure-api.net` | same |
| Traces | `log-aigw-trace-dev-eus2-001`; caller bodies never logged, LLM content after anonymisation (ai-platform ADR-0102) | `log-aigw-trace-prod-eus2-001` |
| Catalogue | API Center Free in East US (ai-platform ADR-0106) | shared |
| Onboarding | PR to `zava-ai-gateway-config`; default 10k TPM / 1M tokens per month; PHI contracts need AI-Platform-Ops + Security-Ops approval | same |

Model access for consumers (ai-platform ADR-0029): Foundry managed agents use a Foundry APIM connection;
Hosted Agents call the gateway from code; AI Search gets embeddings through the gateway's Azure
OpenAI-compatible API under its own contract. No landing zone deploys models.

Implementation: `zava-ai-platform/gateway` (stacks network, app-hosting, platform, gateway-config,
llm-backend-onboarding, access-contracts; state keys `<stack>.tfstate` and
`access-contracts/<use-case>.tfstate`) with values in `zava-ai-gateway-config/<env>/`
(ai-platform ADR-0100–0107, gateway-config ADR-0100–0101). Gateway names wrap the shared naming module;
the gateway finds its vended spoke, route table and identities by name.

## 9. Agent landing zones and workloads

Own infra-only template (`zava-ai-platform/agent-landing-zone`, consumed by prefixed git tag), instantiated in one
repository per application (`zava-<app>`):

- Foundry account per landing zone with Agent Service standard setup (BYO Storage, Cosmos DB, AI Search,
  network injection); agents as Foundry managed agents or Hosted Agents; no model deployments.
- AI Search / Foundry IQ + document Storage; private ACR + ACR Tasks pool; App Configuration; Key Vault.
- Conversations live in the Agent Service store (no extra Cosmos DB) (ai-platform ADR-0033).
- Optional: PostgreSQL; Durable Task Scheduler + Container Apps as a pair for durable workflows
  (ai-platform ADR-0034).
- Subnets inside the vended /22; egress by PR to the platform firewall policy.
- Release quality: pre-deploy evaluations, continuous evaluation, human approval for clinical actions.
- Web grounding only in Corp; denied in Corp-PHI.
- The landing zone owns the Foundry → gateway connection (key as a write-only secret header) and needs two
  access contracts: agents, and AI Search embeddings (ai-platform ADR-0154, gateway-config ADR-0101).
- Implementation: `zava-ai-platform/agent-landing-zone` + `examples/ska` (ai-platform ADR-0150–0161);
  cheapest private-capable SKUs, about $185–200 a month per environment before usage (ADR-0156).

First workload: **staff knowledge assistant** (`ska`, Corp-PHI, dev + prod): synthetic Blob documents
and SharePoint Online content indexed into AI Search with permissions (ska ADR-0003). Tags `Owner =
App-ska-Owners`, `CostCenter = clinical-apps`; contracts dev 10k TPM / 1M, prod 20k TPM / 2M, Search
embeddings 50k TPM (ska ADR-0004); curated evaluation set of ~50 Q&A + ~10 refusal/trimming cases (ska ADR-0005).

## 10. Agent portal

Shared SPA owned by AI-Platform-Ops in the agent portal subscription (Online): Static Web Apps (Standard) public with
Entra-only sign-in for `Agent-Portal-Users`; backend API in a VNet-integrated Container Apps environment
inside a vended portal spoke, public ingress restricted to the Static Web App + Entra, egress through the
hub firewall to the internal gateway; dev and prod in separate resource groups calling the dev or prod
gateway; dev and prod each have their own spoke (platform ADR-0086). Stack: React (Vite, TypeScript) + MSAL, Python
FastAPI backend; per-user conversation index in Cosmos DB serverless; agents discovered from the API
Center catalogue and filtered by app role (portal ADR-0002–ADR-0011).

## 11. End-to-end request flow (target)

```text
User browser
  → Static Web Apps (Entra sign-in, Agent-Portal-Users)
  → portal backend (Container Apps, portal spoke)  ── hub firewall ──►
  → AI gateway APIM  [subscription key + user OBO token, Agent.Invoke]
  → agent API (A2A) → Foundry agent in the staff-knowledge-assistant landing zone
       ├─ model calls → Foundry APIM connection → gateway [Model.Invoke]
       │      → PII anonymisation → Content Safety → Azure OpenAI (Data Zone Standard US)
       │      → de-anonymisation
       └─ retrieval (OBO) → AI Search / Foundry IQ (Blob + indexed SharePoint, permission-trimmed)
  ← response
Side channels: anonymised traces → AI trace workspace (env, 30 days)
               usage → Event Hub → Logic App → Cosmos DB → Power BI (showback)
               resource logs → central workspace (policy-managed, audit tables 6 years)
```

## 12. Delivery model

| Topic | Decision | ADR |
|---|---|---|
| Repositories | Five Azure Repos repositories by owner and release cadence: `zava-platform`, `zava-ai-platform`, `zava-ai-gateway-config`, `zava-agent-portal`, one per application (`zava-staff-knowledge-assistant`) — see §12a | platform ADR-0008, ADR-0090 |
| CI/CD | Azure DevOps YAML pipelines | platform ADR-0009 |
| Build agents | One shared Managed DevOps Pool in a DevOps spoke (Management subscription) | platform ADR-0011, platform ADR-0066 |
| Bootstrap | `zava-platform/bootstrap` for platform layers + shared DevOps spoke/pool, in two phases (local run, then private lockdown after connectivity); ALZ accelerator in local mode only generates platform code | platform ADR-0026, ADR-0065, ADR-0083 |
| Landing zone onboarding | Vending creates each landing zone's state account, plan/apply identities and service connections | platform ADR-0085 |
| Cross-layer values | Deterministic names + data source lookups; no remote state | platform ADR-0080 |
| Shared modules | naming, tags, private-endpoint, subnet-baseline, budget — git source with semver tags | platform ADR-0088, ADR-0089 |
| State | One private, Entra-auth storage account per layer | platform ADR-0012 |
| Identities | Plan + apply UAMIs per layer/environment, federated service connections | platform ADR-0013 |
| Environments | Platform: production tree + canary tree/subscription. Gateway, workloads, portal: dev + prod | platform ADR-0014, platform ADR-0068 |
| Branches | GitFlow: PR→develop plans dev; merge to develop applies dev (canary for platform); release/* plans prod; merge to main applies prod after approval, then tag | platform ADR-0017, ADR-0056 |
| Gates | fmt, validate, tflint, `terraform test`, checkov, gitleaks, Trivy (High/Critical fail; any secret fails); nightly drift → work item; protected-delete guard | platform ADR-0018, ADR-0057, ADR-0079 |
| Versions | Exact pins + lock files; azurerm ≥ 4.81 < 5.0; Renovate; monthly upstream review | platform ADR-0016, ADR-0024, ADR-0060 |
| Toggles | `enable_*` variables + lab on/off pipeline | platform ADR-0059 |

### 12a. Repositories

| Repository | Owner | Contents | Contributors |
|---|---|---|---|
| `zava-platform` | Platform team | `docs/` (architecture, org-wide + platform ADRs, discovery), `bootstrap/`, `identity/`, `platform/`, `vending/`, `modules/`, `pipelines/` | Platform team; path-based reviewers (Network-Ops, Security-Ops) |
| `zava-ai-platform` | AI platform team | `gateway/` (forked gateway stacks), `agent-landing-zone/` (template), `docs/` | AI platform team |
| `zava-ai-gateway-config` | AI platform team | `dev/`, `prod/` stack values and access contracts | App teams submit; AI-Platform-Ops (+ Security-Ops for PHI) approve |
| `zava-agent-portal` | AI platform team | SPA, API, infrastructure | AI platform team |
| `zava-<app>` | App team | application code + landing zone instance (first: `zava-staff-knowledge-assistant`) | App team |

Inside merged repositories, pipelines use path filters and branch policies add required reviewers by
path. Shared modules and the agent landing zone template are consumed by prefixed tags (e.g.
`modules/naming/v1.0.0`, `agent-landing-zone/v1.0.0`) (platform ADR-0090).

Build order (platform ADR-0061): bootstrap → identity stack → management groups + policy (DoNotEnforce) →
management → connectivity → subscription vending → enforce policy → AI gateway dev → agent landing zone
template + staff knowledge assistant dev → agent portal → prod environments.

## 13. Lab and production profiles

| Component | Lab profile (Zava) | Production profile (hospital, documented) |
|---|---|---|
| Hub firewall | Basic, toggleable | Premium (TLS inspection, IDPS) |
| DDoS | None (policy audit) | DDoS Network Protection |
| APIM | dev Developer; prod StandardV2 + PE, toggleable | Premium (zones) or PremiumV2 |
| Usage pipeline | Workflow Standard + 90-day shared-key exemption | ASE v3 keyless (`app-hosting` stack) |
| Encryption | Microsoft-managed keys | CMK for PHI stores |
| Identity | Entra ID Free, Security Defaults, standing roles, no sign-in export | P1/P2: PIM, Conditional Access, access reviews, sign-in log export |
| Agent identities | Foundry-provisioned agent identities | + agent Conditional Access, ID Protection, governance |
| Defender | Foundational CSPM + AI services | plus paid plans as required |
| SIEM | AMBA alerts only | Sentinel |
| Portal edge | Static Web Apps endpoint + Entra; backend public ingress restricted | Front Door Premium + WAF |
| Admin access | Bastion Basic + Windows jumpbox, toggleable | per hospital network |
| DR region | Designed, not deployed | per RPO/RTO tiers |

## 14. Known conflicts and risks

| # | Item | Handling |
|---|---|---|
| R1 | APIM StandardV2 blocked by `Deny-Apim-Sku-Vnet` | resource-scoped exemption (platform ADR-0032) |
| R2 | Logic App Workflow Standard vs `Deny-Storage-Shared-Key` | 90-day exemption (platform ADR-0075) |
| R3 | Gateway usage export needs public query on the central workspace | AMPLS query mode stays Open (platform ADR-0071) |
| R4 | Upstream agent LZ writes firewall rules from scripts | not used; rules by PR (platform ADR-0038) |
| R5 | `azd` disables state locking | not used (platform ADR-0010) |
| R6 | Upstream default address ranges overlap | AVNM pools (platform ADR-0067) |
| R7 | ALZ DNS policy misses AI zones; Foundry needs 3 zones per endpoint | custom policies (platform ADR-0073) |
| R8 | APIM LLM logs might hold pre-anonymisation prompts | dev test + fallback (ai-platform ADR-0028) |
| R9 | Models reached via a Foundry BYO gateway connection count as non-Microsoft products; responsible-AI duty on us | gateway safety policies (ai-platform ADR-0029, ADR-0031) |
| R10 | Portal backend has a public ingress | restricted to SWA + Entra (portal ADR-0007) |
| R11 | No sign-in logs; no agent CA/ID Protection on Entra Free | accepted, documented (platform ADR-0064, ai-platform ADR-0032) |
| R12 | Firewall Basic limits | accepted (platform ADR-0074) |
| R13 | Turning the firewall off removes all spoke egress | expected in lab (platform ADR-0059) |
| R14 | Live SharePoint retrieval licensing unverified | indexed approach avoids it (ska ADR-0003) |
| R15 | Platform state is reachable over Entra-only public endpoints until bootstrap phase 2 | phase 2 right after connectivity (platform ADR-0083) |
| R16 | Unverified: Foundry managed agents and AI Search reaching the internal dev APIM through the BYO gateway connection | live check in dev before the ska build (ai-platform ADR-0154) |
| R17 | Running cost of the full lab (≈ $2,200 a month, ≈ $75 a day) exceeds the budgets and the $300–$1,000 envelope | build, learn, tear down within a day ([runbook](runbook-lab-lifecycle.md), platform ADR-0122) |
| R18 | Code is tested only against mocked providers; ALZ Library content, role names and policy IDs are checked first by a real plan | canary governance plan first (platform ADR-0202) |

## 15. Open decisions

### Resolved (OD-01 … OD-51)

| ID | Resolution | ADR |
|---|---|---|
| OD-01 | AVNM pools platform / non-prod / prod | platform ADR-0067 |
| OD-02 | Shared DevOps spoke in Management; AVNM in Connectivity | platform ADR-0066, platform ADR-0067 |
| OD-03 | Our bootstrap for all layers; accelerator in local mode | platform ADR-0065 |
| OD-04 | `zava-canary` tree + one canary subscription | platform ADR-0068 |
| OD-05 | Identity/Security as governed placeholders — superseded: one platform subscription | platform ADR-0069, ADR-0120 |
| OD-06 | Budget + alerts per subscription | platform ADR-0062 |
| OD-07 | Bastion Basic + Windows jumpbox | platform ADR-0070 |
| OD-08 | develop → dev, main → prod | platform ADR-0056 |
| OD-09 | Gateway uses a vended spoke | platform ADR-0077 |
| OD-10 | AI trace workspace per environment in gateway subscriptions | ai-platform ADR-0027 |
| OD-11 | Test LLM logs; fallback to custom logging | ai-platform ADR-0028 |
| OD-12 | All model access via the gateway (APIM connection, SDK, Search contract) | ai-platform ADR-0029 |
| OD-13 | Portal backend in Container Apps inside a vended portal spoke | portal ADR-0007 |
| OD-14 | Foundry-provisioned agent identities only | ai-platform ADR-0032 |
| OD-15 | Accept no sign-in log export | platform ADR-0064 |
| OD-16 | checkov + gitleaks + Trivy | platform ADR-0057 |
| OD-17 | AMPLS Open → PrivateOnly ingestion; query Open | platform ADR-0071 |
| OD-18 | Audit table set for 6 years | platform ADR-0072 |
| OD-19 | Custom DNS policies | platform ADR-0073 |
| OD-20 | Four RPO/RTO tiers | platform ADR-0063 |
| OD-21 | Accept Firewall Basic limits | platform ADR-0074 |
| OD-22 | Short codes | platform ADR-0058 |
| OD-23 | Portal dev/prod in separate resource groups | portal ADR-0008 |
| OD-24 | Agent Service store; no extra Cosmos DB | ai-platform ADR-0033 |
| OD-25 | Durable Task Scheduler + Container Apps optional pair | ai-platform ADR-0034 |
| OD-26 | 90-day exemption expiry | platform ADR-0075 |
| OD-27 | Fork drops bootstrap + identity stacks, keeps app-hosting | ai-platform ADR-0030 |
| OD-28 | PII + content safety in LLM API policies | ai-platform ADR-0031 |
| OD-29 | SharePoint indexed into AI Search with permissions | ska ADR-0003 |
| OD-30 | Tailored archetypes | platform ADR-0076 |
| OD-31 | `enable_*` variables + lab on/off pipeline | platform ADR-0059 |
| OD-32 | azurerm 4.x now, 5.x together | platform ADR-0060 |
| OD-33 | Layer-by-layer build order | platform ADR-0061 |
| OD-34 | Budget amounts (~$970 total) | platform ADR-0078 |
| OD-35 | High/Critical fail; any secret fails | platform ADR-0079 |
| OD-36 | Hub subnet layout; Windows Server B2s-class jumpbox | platform ADR-0084 |
| OD-37 | Standard spoke subnet sizes | platform ADR-0082 |
| OD-38 | Cosmos DB serverless for the portal index | portal ADR-0009 |
| OD-39 | React + TS / FastAPI; discovery via API Center | portal ADR-0010, ADR-0011 |
| OD-40 | Deterministic names + data lookups | platform ADR-0080 |
| OD-41 | Two-phase bootstrap | platform ADR-0083 |
| OD-42 | Vending creates landing zone state, identities, service connections | platform ADR-0085 |
| OD-43 | Shared modules + git semver tags | platform ADR-0088, ADR-0089 |
| OD-44 | Assistant tag values, contract limits, evaluation dataset | ska ADR-0004, ADR-0005 |
| OD-45 | PHI contracts: AI-Platform-Ops + Security-Ops | gateway-config ADR-0003 |
| OD-46 | Billing is MOSP pay-as-you-go; manual creation stays | platform ADR-0087 |
| OD-47 | Single-purpose subscriptions without env suffix; portal two spokes | platform ADR-0081, platform ADR-0086 |

| OD-48 | Platform grants vending scoped rights on landing-zone MGs, hub peering and AVNM pools | platform ADR-0103 |
| OD-49 | App role assignments: via ownership (ADR-0104), replaced by an admin-run Terraform root (ADR-0112) after Graph docs showed ownership isn't enough | platform ADR-0104, ADR-0112 |

| OD-50 | Lab running cost: build everything, tear down the cost layers within a day, rebuild on demand | platform ADR-0122 |
| OD-51 | AI Search embeddings: vectors off for now (keyword + semantic ranker); revisit when Search can reach a gateway it may call | ska ADR-0120 |

### Still open

None.

New questions that come up during implementation get the next OD number and are asked before the related
code is written.

## 16. Decision index

- `zava-platform`: [adr/README.md](adr/README.md) · design: [design.md](design.md)
- `zava-ai-platform`: [ADRs](../../zava-ai-platform/docs/adr/README.md) · [design](../../zava-ai-platform/docs/design.md)
- `zava-ai-gateway-config`: [ADRs](../../zava-ai-gateway-config/docs/adr/README.md) · [design](../../zava-ai-gateway-config/docs/design.md)
- `zava-agent-portal`: [ADRs](../../zava-agent-portal/docs/adr/README.md) · [design](../../zava-agent-portal/docs/design.md)
- `zava-staff-knowledge-assistant`: [ADRs](../../zava-staff-knowledge-assistant/docs/adr/README.md) · [design](../../zava-staff-knowledge-assistant/docs/design.md)
