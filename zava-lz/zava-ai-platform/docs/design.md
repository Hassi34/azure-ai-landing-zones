# zava-ai-platform — Design

Status: gateway and agent landing zone written and tested with mocked providers; not deployed. Decisions: [adr/README.md](adr/README.md) · organisation-wide:
[../../zava-platform/docs/adr/README.md](../../zava-platform/docs/adr/README.md) · overall:
[../../zava-platform/docs/architecture.md](../../zava-platform/docs/architecture.md) · upstream analysis:
[../../zava-platform/docs/discovery/01-reference-repos-analysis.md](../../zava-platform/docs/discovery/01-reference-repos-analysis.md)

## 1. Responsibility and layout

Owned by the AI platform team (AI-Platform-Ops). Holds the AI gateway and the agent landing zone template
(platform ADR-0090). Environment values and access contracts are in `zava-ai-gateway-config`.

```text
zava-ai-platform/
├── docs/                 design, ADRs
├── gateway/              forked AI gateway stacks
└── agent-landing-zone/   reusable agent landing zone template (consumed by tag agent-landing-zone/vX.Y.Z)
```

One GitFlow release train for the repository; pipelines use path filters; shared pipeline templates and
modules come from `zava-platform`; azurerm `>= 4.81, < 5.0`. State and pipeline identities per
environment come from vending (platform ADR-0085).

Pipelines ([../pipelines/README.md](../pipelines/README.md), ADR-0180–0185): `pipelines/gateway.yml`
deploys one gateway environment per run, chosen by branch (`develop` → dev; `main` → prod after approval
on `aigw-prod`; `release/*`, `hotfix/*` plan prod), in stack order with the access contracts found at run
time, and in reverse with `action: destroy`; pushes to the config repository's `develop`/`main` run it
too. `pipelines/drift.yml` plans both environments nightly with the plan identity and raises an Azure
Boards issue per drifted stack or contract, skipping torn-down states. `pipelines/ci.yml` validates the repository (fmt, the gateway's rules and tflint, unit tests,
check-config, agent landing zone tests, checkov baseline, gitleaks). Both check out `zava-platform`
and `zava-ai-gateway-config` next to this repository and use the shared templates of
`zava-platform/pipelines` (platform ADR-0130).

---

## Part A — gateway/

### A1. Origin

Fork of `Azure/terraform-ai-gateway-landing-zone` at a pinned release, adapted to Azure DevOps and the
shared naming module (ADR-0001). The AI gateway is the only path to models, tools and agents (ADR-0002).

| Upstream stack | In the fork (ADR-0030) |
|---|---|
| bootstrap | removed — `zava-platform/bootstrap` and vending |
| identity | removed — `zava-platform/identity` |
| network | kept, `alz_spoke` mode (platform ADR-0077) |
| app-hosting (ASE v3) | kept, off in the lab profile, used by the production profile |
| platform, gateway-config, llm-backend-onboarding, access-contracts | kept |

### A2. Placement

| | dev | prod |
|---|---|---|
| Management group | `zava-ai-platform` | `zava-ai-platform` |
| Subscription | `sub-aigw-dev` ($100) | `sub-aigw-prod` ($200) |
| Region | East US 2 | East US 2 |
| Spoke | /22 from the non-prod pool | /22 from the prod pool |
| Subnets | APIM /24, PE /26, Logic App /26, ASE /24 (reserved) | same (platform ADR-0082) |

### A3. Components per environment

| Component | dev | prod | ADR |
|---|---|---|---|
| API Management | Developer, `internal` VNet mode | StandardV2, VNet integration + private endpoint, public off, toggleable; `Deny-Apim-Sku-Vnet` exemption | 0004 |
| Hostname | default `*.azure-api.net` (per-FQDN records in the platform repo) | default (`privatelink.azure-api.net` by custom policy) | 0015 |
| Foundry (AIServices) | 1 account, East US 2 | 1 account, East US 2 | 0008 |
| Models | Azure OpenAI only, Data Zone Standard (US) | same | 0006, 0007 |
| PII / PHI | Language PII anonymisation + de-anonymisation in the LLM API policies | same | 0009, 0031 |
| Content safety | Azure AI Content Safety in the LLM API policies + deployment filters | same | 0012, 0031 |
| Semantic cache / Redis | not deployed | not deployed | 0013 |
| API Center | MCP and A2A APIs registered | same | 0014 |
| Usage pipeline | Event Hub → Logic App Standard (Workflow Standard, private endpoint, public off; 90-day shared-key exemption) → Cosmos DB | same | 0005 |
| Showback | Power BI over the usage data | same | 0016 |
| AI trace workspace | Log Analytics + App Insights (dev) | Log Analytics + App Insights (prod) | 0027 |
| Key Vault | contract secrets (write-only), logger credentials | same | upstream |

### A4. Request policy pipeline

```text
inbound:  security-handler (subscription key + Entra JWT + app role)        ADR-0011
          → model allow-list, token limit (contract)
          → PII anonymisation   (LLM API policy — every contract)            ADR-0009, ADR-0031
          → content safety      (LLM API policy — every contract)            ADR-0012, ADR-0031
          → routing → usage capture
backend:  Azure OpenAI deployment in the environment's Foundry account
outbound: PII de-anonymisation → response headers → usage/trace events
```

### A5. Consumers and model access (ADR-0029)

| Consumer | Path |
|---|---|
| Foundry managed (prompt) agents | Foundry APIM connection → gateway |
| Foundry Hosted Agents | gateway endpoint from code, key + token |
| AI Search (embeddings for indexing) | gateway's Azure OpenAI-compatible API, dedicated contract, key + Search managed-identity token (audience override) |
| Agent portal backend | agent APIs (A2A) with the user's OBO token + key |

All calls need the subscription key plus an Entra token with the required app role (ADR-0011). Models
reached via a Foundry BYO gateway connection count as non-Microsoft products in Foundry; the gateway's PII
and content safety policies carry the responsible-AI duty.

### A6. Observability

| Layer | Captured | Store |
|---|---|---|
| APIM LLM logs | prompts, completions, tokens | AI trace workspace |
| MCP/A2A APIs | request/response | AI trace workspace |
| Agents | OpenTelemetry spans with content | AI trace workspace (agent App Insights bind to it) |
| Evaluations | evaluation runs | AI trace workspace |

Anonymised content only; 30 days; readable by AI-Platform-Ops and Auditors (ADR-0010, ADR-0027). A dev
test confirms built-in LLM logs hold anonymised content; otherwise built-in message logging is off and
the anonymised body is logged by policy (ADR-0028). Resource logs go to the central workspace by policy;
APIM gateway logs and usage events are kept 6 years (platform ADR-0072).

### A7. Lab vs production

| | Lab | Production (documented) |
|---|---|---|
| APIM | Developer (dev), StandardV2 toggleable (prod) | Premium (zones) or PremiumV2 |
| Usage pipeline | Workflow Standard + exemption | ASE v3 keyless (`app-hosting`) |

---

## Part B — agent-landing-zone/

### B1. Purpose

Infra-only Terraform template for an AI agent application landing zone (ADR-0017), consumed by
application repositories (`zava-<app>`) by prefixed tag. `Azure/agent-landing-zone` is a reference
only.

### B2. Inputs

| Input | Source |
|---|---|
| Subscription, vended /22 spoke, route table, state, pipeline identities | `zava-platform/vending` |
| Private DNS (policy, incl. 3-zone Foundry groups), AMPLS | `zava-platform` |
| AI trace workspace of its environment | `gateway/` (ADR-0027) |
| Gateway endpoint + access contracts (agent, AI Search) | `zava-ai-gateway-config` |
| App registrations, groups, SharePoint indexer app | `zava-platform/identity` |

All looked up by deterministic names (platform ADR-0080).

### B3. Components

| Component | Default | ADR |
|---|---|---|
| Foundry account + project(s), Agent Service standard setup (BYO Storage, Cosmos DB, AI Search; network injection) | on | 0018, 0020 |
| Model deployments | none — models through the gateway | 0029 |
| AI Search / Foundry IQ (embeddings via the gateway) | on | 0018 |
| Document Storage | on | 0018 |
| ACR (Premium, private) + ACR Tasks agent pool; Trivy before push | on | 0025, platform 0057 |
| App Configuration, Key Vault | on | 0018 |
| Application Insights bound to the environment's AI trace workspace | on | 0027 |
| Separate conversation-history Cosmos DB | removed — conversations in the Agent Service store | 0033 |
| Durable Task Scheduler + Container Apps environment | off — optional pair for durable workflows | 0034 |
| Container Apps alone (e.g. custom MCP servers) | off — optional | 0019 |
| PostgreSQL | off — optional | 0018 |

All data planes private; diagnostic settings by policy; Microsoft-managed keys.

### B4. Network

Subnets inside the vended /22 (ADR-0021, platform ADR-0082): Agent Service /24, private endpoints /25,
Container Apps /24 (when enabled), ACR Tasks /27; NSGs everywhere; vended route table. Egress needs are
requested by PR to `zava-platform`.

### B5. Agents

- Foundry managed agents or Foundry Hosted Agents per agent (ADR-0019); images from the landing zone's ACR.
- Entra agent identities provisioned by Foundry (ADR-0032); agent CA/ID Protection/governance documented.
- OBO for PHI/clinical sources; managed identity for non-sensitive corpora (ADR-0022).
- Web grounding only in `zava-corp`; denied in `zava-corp-phi` (ADR-0024).
- Release quality: pre-deploy evaluations, continuous evaluation, human approval for clinical-impact
  actions (needs the Durable Task Scheduler + Container Apps pair) (ADR-0026).

## Open decisions

None.
