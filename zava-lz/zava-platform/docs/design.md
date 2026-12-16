# zava-platform — Design

Status: every folder written and tested with mocked providers (`terraform test`); nothing applied to Azure
yet. Decisions: [adr/README.md](adr/README.md) (organisation-wide and platform ADRs) ·
overall architecture: [architecture.md](architecture.md)

## 1. Responsibility and layout

Owned by the Platform team (Platform-Owners / Platform-Contributors; Network-Ops and Security-Ops review
their paths). Holds L0/L1 for Zava plus the shared building blocks every other repository uses
(ADR-0090).

```text
zava-platform/
├── docs/        architecture, org-wide + platform ADRs, discovery
├── bootstrap/   phase 1/2: platform-layer state + identities, DevOps spoke, Managed DevOps Pool
├── identity/    Entra groups and app registrations (azuread)
├── platform/    management groups, policy, management, connectivity (ALZ accelerator code)
├── vending/     vending code + one definition file per landing zone
├── modules/     naming, tags, private-endpoint, subnet-baseline, budget
└── pipelines/   shared Azure DevOps YAML templates
```

Each folder with Terraform is its own root with its own state; pipelines trigger on path filters;
branch policies add required reviewers by path (Network-Ops for connectivity, Security-Ops for policy
and identity). GitFlow (ADR-0017, ADR-0056): `develop` applies dev / canary, `main` applies prod after
approval. One release train for the whole repository.

## 2. bootstrap/

Creates what the platform layers need before their first pipeline run, plus shared build
infrastructure (ADR-0026, ADR-0065; narrowed by ADR-0085). The ALZ accelerator only generates platform
code (local mode).

| Item | Design |
|---|---|
| Platform-layer prerequisites | For `identity/`, `platform/`, `vending/`: state account (Entra auth only, versioning, soft delete, container per stack/environment), plan + apply managed identities, federated Azure DevOps service connections, environments with approvals (ADR-0012, ADR-0013) |
| DevOps spoke | In `sub-platform`, from the platform IP pool; agent pool subnet /24, PE /26 (ADR-0066, ADR-0082) |
| Agent pool | One Managed DevOps Pool used by every repository (ADR-0011, ADR-0066) |
| Phases | 1: a Platform-Owner runs it locally; early platform runs use Entra-only public endpoints. 2: after connectivity, peer the DevOps spoke, private endpoints for state, switch public access off (ADR-0083) |
| Implementation | Phase 1 written in `bootstrap/` per ADR-0091–0102 (see its README); tested with mocked providers, not applied yet. Creates the `zava-platform-ci`, `identity`, `platform`, `vending` and `drift` pipelines with their authorizations, and the vending plan identities' Graph and Azure DevOps read rights (ADR-0121, ADR-0261). Vending's landing-zone rights come from `platform/` (ADR-0103, ADR-0206) |

## 3. identity/

Two roots split by privilege (ADR-0051, ADR-0112); code written and tested with mocks (see
[identity/README.md](../identity/README.md)):

- `identity/` — run by the identity pipeline (`Application.ReadWrite.OwnedBy`, `Group.Create`,
  `User.ReadBasic.All`):
  - persona security groups named exactly as the personas, membership from the gitignored tfvars
    (ADR-0053, ADR-0105, ADR-0106): Platform-Owners, Platform-Contributors, Network-Ops, Security-Ops,
    AI-Platform-Ops, App-ska-Owners, App-ska-Devs, FinOps-Readers, Auditors, Agent-Portal-Users;
  - `app-aigw-dev/prod`: app roles `Model.Invoke`, `MCP.Invoke`, `Agent.Invoke`, scope `access_as_user`,
    v2 tokens, `api://<client-id>`, assignment required (ADR-0108);
  - `app-portal-dev/prod`: SPA, own `access_as_user` scope, pre-authorized on the gateway, backend
    federated credential from its managed identity — redirect URIs and identity added once the portal
    exists (ADR-0109).
- `identity/assignments/` — run locally by an administrator: every app role assignment
  (`Agent-Portal-Users` members individually, because Entra ID Free can't assign groups — ADR-0107;
  agents and managed identities to gateway roles). Replaces the ownership approach of ADR-0104, which
  Microsoft's Graph documentation doesn't support.
- SharePoint indexer app: added with the staff knowledge assistant (ADR-0110).
- Break-glass accounts and Security Defaults: [runbook](../identity/RUNBOOK-break-glass.md) (ADR-0111).
- Entra ID Free: two break-glass accounts, Security Defaults, group-only minimal standing roles; PIM,
  Conditional Access, access reviews and sign-in log export documented for the hospital (ADR-0023,
  ADR-0052, ADR-0064).

## 4. platform/

Built from the same AVM pattern modules as the ALZ accelerator's `platform_landing_zone` starter module,
composed directly with the ALZ Library (ADR-0027, ADR-0028, ADR-0201). Three roots in run order, each with
its own state key in the platform state account (ADR-0200); see [platform/README.md](../platform/README.md):

| Root | Builds | State key | Environments |
|---|---|---|---|
| `governance` | management groups, policy, custom roles, sub-platform placement, hierarchy settings, persona roles, vending's rights, exemptions | `governance.tfstate` | canary, prod |
| `management` | central workspace, AMA identity + DCRs, audit retention, action group + alerts, sub-platform budget | `management.tfstate` | prod |
| `connectivity` | hub VNet, Firewall Basic + rule collection groups, DNS resolver, private DNS zones, Bastion, jumpbox, AMPLS, AVNM IP pools | `connectivity.tfstate` | prod |

Canary runs governance only; management and connectivity serve both trees (ADR-0202). One `platform/names`
module holds every platform name that other layers look up (ADR-0209).

### 4.1 Governance

| Topic | Design | ADR |
|---|---|---|
| Hierarchy | `zava` → platform (holds `sub-platform`; child ai-platform), landingzones (corp, corp-phi, online), sandbox, decommissioned; no Local MG; ALZ single-platform-subscription pattern — management/connectivity/identity policies assigned at `zava-platform` | 0029, 0120 |
| Canary | `zava-canary` mirror tree with `sub-canary` | 0068 |
| Policy source | ALZ Library archetypes via `avm-ptn-alz` + overrides | 0028 |
| `ai-platform` archetype | Corp rules + APIM, OpenAI, Cognitive Services, Event Hub, Cosmos DB, Key Vault, Storage guardrails | 0076 |
| `corp-phi` archetype | Corp rules + all AI/data guardrails + deny Grounding with Bing + require `DataClassification = PHI` | 0076 |
| `ai-platform` / `corp-phi` implementation | ALZ Library archetype overrides of `corp` | 0204 |
| Lite placement | Management, connectivity and identity policies assigned at `zava-platform` | 0216 |
| Private DNS policies | At `zava-landingzones` and `zava-ai-platform` | 0205 |
| Persona roles | On management groups from object IDs in tfvars | 0207 |
| New subscriptions | Default management group `zava-landingzones`; creating groups needs authorization | 0208 |
| Rollout | DoNotEnforce first; enforce before the AI gateway; one switch over every library assignment | 0030, 0203 |
| Compliance | HIPAA HITRUST initiative (audit) at `zava` | 0031 |
| Tags | Healthcare set; Deny on subscriptions/RGs, Modify-inherit on resources; custom definitions | 0021, 0218 |
| Exemptions | As code; time-boxed ones 90 days. Known: `Deny-Apim-Sku-Vnet` (gateway prod APIM), `Deny-Storage-Shared-Key` (usage Logic App storage) | 0032, 0075 |
| Encryption | Microsoft-managed keys | 0033 |
| DDoS | Policy at audit; no plan in lab | 0042 |

### 4.2 Platform subscriptions

| Subscription | Contents | Budget |
|---|---|---|
| `sub-platform` (free-trial "Azure subscription 1", `22222222-…`) | state accounts, pipeline identities, DevOps spoke + agent pool (from `bootstrap/`); central Log Analytics, AMBA; hub VNet, firewall, DNS resolver, private DNS zones, Bastion, jumpbox, AMPLS, AVNM | $420 |

Budgets: ADR-0062, ADR-0078, ADR-0120. Names: ADR-0081, ADR-0120. One platform subscription: ADR-0120 (free trial: upgrade to pay-as-you-go when the credit ends).

### 4.3 Management

| Item | Design | ADR |
|---|---|---|
| Central workspace | platform, security and resource logs; 1 GB/day cap in the lab | 0044, 0210 |
| Retention | 90 days; 6 years for AzureActivity, Entra AuditLogs, Key Vault audit, APIM gateway logs, usage events, firewall logs | 0045, 0072 |
| Diagnostic settings | ALZ DeployIfNotExists policies; API Management under ai-platform by a category-list policy without `GatewayLlmLogs` | 0047, 0124 |
| Alerting | AMBA-minimal alerts in Terraform + service health; no Sentinel | 0049, 0212 |
| Entra audit export | Tenant diagnostic setting created once by an administrator | 0211 |
| Defender | Foundational CSPM (free); paid plans off except Defender for AI services on AI landing zones | 0048 |
| Backup / DR | Four tiers; backup policies as code; no failover built | 0050, 0063 |

AI trace workspaces live in the AI gateway subscriptions (ai-platform ADR-0027).

### 4.4 Connectivity (East US 2)

| Item | Design | ADR |
|---|---|---|
| Topology | Hub-and-spoke VNet | 0034 |
| AVNM / IP pools | AVNM for IP address management only (no connectivity configurations, so only the per-IP IPAM charge), in `sub-platform`, scope `zava` + `zava-canary`; pools platform `10.100.0.0/20`, non-prod `10.100.64.0/18`, prod `10.100.128.0/18`; Central US same layout in `10.101.0.0/16` later | 0035, 0067, 0214 |
| Hub subnets | Firewall /26, Firewall mgmt /26, Bastion /26, GatewaySubnet /27 (reserved), resolver in /28 + out /28, jumpbox /28, hub PE /27 | 0084 |
| Firewall | Basic (lab, toggleable, limits accepted) / Premium (production) | 0036, 0074, 0220 |
| Egress | 0.0.0.0/0 → firewall from all spokes; default deny; per-landing-zone allow-lists | 0037 |
| Rule ownership | One rule collection group per landing zone, one YAML file each under `connectivity/firewall-rules/`, changed by PR | 0038, 0213 |
| Spoke-to-spoke | Via the firewall | 0043 |
| DNS | Private DNS Resolver with an inbound endpoint only (ADR-0215); central zones; ALZ policy + custom DINE policies (3-zone Foundry groups; azure-api.net, Container Apps, Durable Task, PostgreSQL); per-FQDN records for the dev APIM | 0039, 0073 |
| Admin access | Bastion Basic + Windows Server (Azure Edition) B2s jumpbox as plain azurerm resources, Entra sign-in, auto-shutdown, toggleable | 0040, 0070, 0084, 0217 |
| AMPLS | Hub scope; ingestion Open → PrivateOnly once all resources joined; query Open; its endpoint manages its own DNS | 0046, 0071, 0219 |
| Ingress | No public ingress for workloads; the agent portal is the exception | 0041 |
| Toggles | `enable_*` variables + lab on/off pipeline; defaults firewall on, resolver on, Bastion off, jumpbox off | 0059, 0220 |

Vending rights (ADR-0103, ADR-0206): governance grants each vending apply identity a custom landing-zone
owner role on its management groups (prod: `zava-landingzones`, `zava-ai-platform`; canary: the
canary tree); connectivity grants hub VNet peering rights, IPAM Pool User and Network Manager Read.

Rule collection groups expected (content arrives by PR from each repository): AI gateway (APIM
dependencies, Foundry, Logic App), agent landing zones (Foundry Agent Service, ACR Tasks,
SharePoint/Graph for the indexer), agent portal backend → gateway, DevOps agent pool, jumpbox.

## 5. vending/

Adopts manually created landing-zone subscriptions and gives them their full landing-zone shape
(ADR-0054, ADR-0087). Billing is a Microsoft Customer Agreement (individual), not MOSP as ADR-0087 assumed;
subscriptions are still created by hand. One root per vending environment on `avm-ptn-alz-sub-vending`
(ADR-0250); one YAML definition per landing zone under `vending/environments/<env>/landing-zones/`
(ADR-0251). Written and mock-tested; definitions carry placeholder subscription IDs until the subscriptions
exist (see [vending/README.md](../vending/README.md)).

| Subscription | Management group | Spoke(s) |
|---|---|---|
| `sub-aigw-dev` / `sub-aigw-prod` | `zava-ai-platform` | non-prod / prod pool; gateway in `alz_spoke` mode (ADR-0077) |
| `sub-ska-dev` / `sub-ska-prod` | `zava-corp-phi` | non-prod / prod pool (ADR-0055) |
| `sub-portal` | `zava-online` | dev spoke (non-prod pool) + prod spoke (prod pool) (ADR-0086) |
| `sub-canary` | `zava-corp-phi-canary` | mirrors the staff knowledge assistant (ADR-0259) |

Per landing zone: resource providers registered first (ADR-0260); management group placement; mandatory
tags; budget + daily anomaly alert (ADR-0078, ADR-0256); a workload resource group per environment
(`rg-<wl>-<env>-eus2-001`, ADR-0252); /22 spoke(s) from the environment's AVNM pool with hub peering, route
table 0.0.0.0/0 → firewall and resolver DNS, no subnets (ADR-0253); RBAC for the landing zone's groups;
**state account, plan + apply identities with federated credentials, Azure DevOps service connections,
environment (approval on prod) and variable group `vg-<wl>-<env>`** for the landing zone's repository
(ADR-0085, ADR-0254, ADR-0258); plan identities get the landing-zone plan reader role, and a definition's
`access` adds rights outside the subscription — hub AMPLS, another workload's AI trace workspace (ADR-0123).
Landing-zone repositories create their own pipelines; a Project
Administrator permits the vended resources on the first run (ADR-0121).

Standard spoke subnet sizes (ADR-0082): gateway APIM /24, PE /26, Logic App /26, ASE /24 (reserved);
agent landing zone Agent Service /24, PE /25, Container Apps /24, ACR Tasks /27; portal (each env)
Container Apps /24, PE /26.

## 6. modules/

| Module | Purpose | ADR |
|---|---|---|
| `naming` | `<type>-<workload>-<env>-<region>-<nnn>` (CAF); suffix only for globally unique names; regions `eus2`/`cus`; workloads `hub`, `mgmt`, `devops`, `aigw`, `ska`, `portal`; subscriptions `sub-<workload>-<env>` or no suffix for single-purpose ones | 0020, 0058, 0081 |
| `tags` | Mandatory healthcare tag set | 0021 |
| `private-endpoint` | Private endpoint without zone group (DNS from policy) | 0039, 0073, 0219 |
| `subnet-baseline` | Subnet + one NSG per subnet + the vended route table | 0082, 0257 |
| `budget` | Subscription budget with 50/80/100% alerts + daily cost anomaly alert | 0062, 0078, 0256 |

All five are written and tested. Shared modules declare provider ranges; roots pin exact versions (ADR-0255).

Consumers reference `git::…/zava-platform//modules/<name>?ref=modules/<name>/vX.Y.Z`; Renovate raises
bump PRs; tags protected (ADR-0088, ADR-0089, ADR-0090).

## 7. pipelines/

Written (see [pipelines/README.md](../pipelines/README.md)); not yet run in Azure DevOps. Decisions ADR-0113–0119:

- Templates in `pipelines/templates/` (steps, jobs, stages); other repositories consume them as a
  repository resource pinned to a `pipelines/vX.Y.Z` tag (ADR-0113).
- Tools installed by script at pinned versions, Terraform SHA-256 verified; no marketplace extensions
  (ADR-0114).
- Terraform signs in with workload identity federation and ID-token refresh via environment variables;
  bootstrap authorizes each pipeline for exactly its service connections (ADR-0115).
- Validate → plan with the plan identity (saved plan, protected-delete guard, summary) → apply the saved
  plan in a deployment job on the layer's environment, prod approval-gated (ADR-0116).
- Settings from `vg-<layer>-<env>` variable groups; layer values committed in
  `<layer>/environments/<env>/` including identity membership (ADR-0117, amends ADR-0106).
- checkov against a reviewed `.checkov.baseline`; gitleaks; High/Critical Trivy for images (ADR-0118).
- Nightly drift pipeline raising an Azure Boards Issue (ADR-0119).
- Pipelines: `zava-platform-ci`, `identity`, `platform` (canary governance; prod governance →
  management → connectivity), `vending` (canary, prod), `drift` (every root) — one stage pair per
  Terraform root (ADR-0121).

## 8. Interfaces to other repositories

Consumers find platform resources by deterministic names with data source lookups; no remote state
(ADR-0080).

| Consumer | Uses from here |
|---|---|
| `zava-ai-platform` | gateway app registration, AMPLS, central workspace, exemptions, rule collection group, DNS policies, modules, pipeline templates |
| `zava-ai-gateway-config` | pipeline templates |
| `zava-agent-portal` | portal app registration, `Agent-Portal-Users`, modules, pipeline templates |
| `zava-<app>` | SharePoint indexer app (assistant), modules, pipeline templates |
| all landing zones | vended subscription, spoke, state, identities, service connections |

## 9. Open decisions

None.
