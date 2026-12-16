# 3. Architecture at a glance

Full design: [zava-platform/docs/architecture.md](../zava-platform/docs/architecture.md). Visuals:
[diagrams/index.html](diagrams/index.html). Network explained end to end:
[diagrams/13-network-guide.html](diagrams/13-network-guide.html).

## Layers

| Layer | What | Repo / folder | State |
|---|---|---|---|
| L0 bootstrap | State accounts, plan/apply identities (OIDC), Azure DevOps project, repos, service connections, Managed DevOps Pool, DevOps spoke | `zava-platform/bootstrap` | local first run, then remote |
| L0 identity | Entra persona groups, gateway and portal app registrations; admin-run app role assignments | `zava-platform/identity` (+ `assignments/`) | `identity-prod` |
| L1 platform | governance (MGs, policy, roles) → management (Log Analytics, alerts) → connectivity (hub, firewall, DNS, AMPLS, AVNM) | `zava-platform/platform/*` | `platform-<env>` × 3 keys |
| L1 vending | Adopts landing-zone subscriptions: MG, tags, budget, spoke, state, identities, ADO wiring, cross-LZ access | `zava-platform/vending` | `vending-<env>` |
| L2 AI gateway | APIM, Foundry + models, PII, content safety, usage pipeline, API Center, trace workspace, access contracts | `zava-ai-platform/gateway` + `zava-ai-gateway-config` | `aigw-<env>`, 6 stacks |
| L3 agent LZ | Foundry account/projects, Agent Service standard setup, AI Search, Cosmos DB, Storage, ACR, App Config, Key Vault | `zava-ai-platform/agent-landing-zone` → `zava-staff-knowledge-assistant` (infra, agent `ska-staff-knowledge-assistant`, 20 synthetic documents, 63-row evaluation) | `ska-<env>` |
| L3 portal | Static Web Apps SPA (React, MSAL) + FastAPI on Container Apps + Cosmos DB + Basic registry | `zava-agent-portal` | `portal-<env>` |

## Management groups (ALZ "lite": one platform subscription)

```text
Tenant Root Group
├── zava                       ALZ root + HIPAA/HITRUST (audit) + healthcare tags + diagnostics
│   ├── zava-platform          sub-platform (hub, logging, state, DevOps)
│   │   └── zava-ai-platform   sub-aigw-dev, sub-aigw-prod       (ai_platform archetype)
│   ├── zava-landingzones
│   │   ├── zava-corp
│   │   ├── zava-corp-phi      sub-ska-dev, sub-ska-prod         (corp_phi archetype)
│   │   └── zava-online        sub-portal
│   ├── zava-sandbox
│   └── zava-decommissioned
└── zava-canary                the same tree with -canary suffixes; sub-canary
```

Policy starts at **DoNotEnforce** and is switched to Default (canary first) before the AI gateway is built.

## Network (East US 2; Central US designed, not deployed)

| Range | Use |
|---|---|
| `10.100.0.0/14` | Zava supernet |
| `10.100.0.0/16` | East US 2 (AVNM root pool `ipam-eus2`); Central US `10.101.0.0/16` later |
| `10.100.0.0/20` | platform pool: hub `10.100.0.0/22`, DevOps spoke `10.100.4.0/22` |
| `10.100.64.0/18` | non-prod pool: one /22 per dev/canary spoke (AVNM IPAM allocates the next free /22) |
| `10.100.128.0/18` | prod pool: one /22 per prod spoke |

Hub `vnet-hub-eus2-001` (10.100.0.0/22): AzureFirewallSubnet .0.0/26 (firewall **10.100.0.4**),
AzureFirewallManagementSubnet .0.64/26, AzureBastionSubnet .0.128/26, GatewaySubnet .0.192/27 (reserved),
`snet-hub-dns-in` .0.224/28 (resolver **10.100.0.228**), `snet-hub-dns-out` .0.240/28 (reserved),
`snet-hub-jumpbox` .1.0/28, `snet-hub-pep` .1.32/27.

Every spoke: route table 0.0.0.0/0 → 10.100.0.4, DNS → 10.100.0.228, peered with the hub, spoke-to-spoke
via the firewall. Firewall rules: one YAML file per landing zone (`platform/connectivity/firewall-rules/`).

Spoke layouts (/22 each): gateway — APIM /24 (3rd), PE /26, Logic App /26; agent LZ — Agent Service /24,
Container Apps /24, PE /25, ACR Tasks /27; portal — Container Apps /24, PE /26; DevOps — agents /24, PE /26.

## Identity and delivery

- 10 persona groups (Platform-Owners, Platform-Contributors, Network-Ops, Security-Ops, AI-Platform-Ops,
  App-ska-Owners, App-ska-Devs, FinOps-Readers, Auditors, Agent-Portal-Users).
- Apps `app-aigw-<env>` (roles Model.Invoke, MCP.Invoke, Agent.Invoke) and `app-portal-<env>`.
- Every layer environment has a **plan** and an **apply** user-assigned identity federated with an Azure
  DevOps service connection (`sc-<layer>-<env>-plan|apply`), a variable group `vg-<layer>-<env>`, and an
  environment `<layer>-<env>` (approval on prod). Plan with the plan identity → saved plan → apply after
  approval. GitFlow: `develop` applies dev/canary, `main` applies prod.

## AI path

Portal (SWA + Entra) → backend (OBO token + contract key) → **APIM** (JWT + app role + subscription key,
token limits, PII anonymisation via Azure AI Language, content safety) → **Azure OpenAI** (gpt-5-nano,
text-embedding-3-small, Data Zone Standard US). Agents run in Foundry projects in their landing zone and
reach models through a Foundry "bring your own gateway" connection. LLM content is logged only to the
30-day AI trace workspace `log-aigw-trace-<env>-eus2-001`; gateway logs go to the central workspace
`log-mgmt-eus2-001` (6-year audit tables). Usage: Event Hub → Logic App → Cosmos DB → showback.

## Lab cost (list prices)

| Part | Per month if left on | Per day |
|---|---|---|
| Hub (Firewall Basic $288, DNS resolver inbound $180, zones, logs) | ≈ $575 | ≈ $19 |
| Gateway dev (APIM Developer, Logic App WS1, endpoints, Event Hub) | ≈ $300 | ≈ $10 |
| Gateway prod (APIM StandardV2 …) | ≈ $960 | ≈ $32 |
| Agent landing zone, each env (AI Search Basic, ACR Premium, endpoints) | ≈ $190 | ≈ $6.50 |
| Foundations after teardown | ≈ $45–60 | ≈ $1.50–2 |
