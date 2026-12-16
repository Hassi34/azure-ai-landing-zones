# zava-agent-portal — Design

Status: **written; tested with mocks and fakes; nothing deployed.** Decisions: [adr/README.md](adr/README.md)
(planning: ADR-0001–0011; implementation: ADR-0100–0119) · changes other repositories need:
[handover-to-platform.md](handover-to-platform.md) · overall:
[../../zava-platform/docs/architecture.md](../../zava-platform/docs/architecture.md)

## 1. Responsibility

One shared single-page web app (SPWA) where Zava staff sign in and use the agents they are
entitled to (ADR-0001). Owner: AI-Platform-Ops. Its own repository because it is an application with its
own build and release cadence (platform ADR-0090). Holds the SPA, the backend API and their
infrastructure; modules and pipeline templates come from `zava-platform` (ADR-0100).

## 2. Architecture

```text
Browser ──► Azure Static Web Apps (Standard) stapp-portal-<env>-eus2-001
            React SPA (Vite, TypeScript, MSAL Browser), public, Entra sign-in to app-portal-<env>
            (assigned users only: Agent-Portal-Users)          /config.json written at deploy (ADR-0113)
              │  /api/*  (user token in X-Portal-Authorization)
              ▼  linked backend: "Azure Static Web Apps (Linked)" identity provider (ADR-0101)
           ca-portal-api-<env>-eus2-001 — Python FastAPI on Container Apps (Consumption, scale to zero),
           cae-portal-<env>-eus2-001 in snet-portal-<env>-eus2-001-aca (/24) of the vended spoke
              │ validates the user's token; OBO → gateway token (MI as federated credential, ADR-0104)
              │ egress: route table → hub firewall
              ├─► API Center apic-aigw-<env>-…  (ARM; agents of kind a2a, filtered by roles; ADR-0103)
              ├─► gateway Key Vault kv-aigw-<env>-…  (contract key, ADR-0105)
              ├─► Cosmos DB cosmos-portal-<env>-… serverless, private endpoint in snet-…-pe (/26) (ADR-0106/0107)
              ├─► Application Insights appi-portal-<env>-… → AI trace workspace, via hub AMPLS (ADR-0110)
              ▼  OBO token + api-key + A2A-Version: 1.0
           AI gateway (APIM, internal) ──► agent APIs (A2A 1.0 JSON-RPC) ──► agents in workload landing zones
```

| Topic | Decision | ADR |
|---|---|---|
| Ownership | Shared portal, own repository | 0001 |
| Hosting | Static Web Apps (Standard) + backend API in Container Apps | 0002 |
| Exposure | Public SWA endpoint, Entra only; Front Door Premium + WAF for production | 0003 |
| Placement | `sub-portal` ($50) under `zava-online` | 0004 |
| Sign-in | `Agent-Portal-Users` only; agents shown per app role | 0005 |
| Agent calls | Through the gateway with the user's OBO token | 0006 |
| Network | Backend in a vended spoke; restricted public ingress, private egress to the gateway | 0007 |
| Environments | dev and prod resource groups, each with its own SWA, backend and spoke | 0008, platform ADR-0086 |
| Conversation index | Cosmos DB serverless per environment, local auth off, private endpoint | 0009 |
| Stack | React + TypeScript (Vite, MSAL); Python FastAPI | 0010 |
| Agent discovery | API Center catalogue, filtered by the user's app roles | 0011 |
| Repository layout | `app/frontend`, `app/backend`, `infra`, `pipelines`; platform modules by relative path | 0100 |
| Ingress restriction | Static Web Apps linked backend; token validated in code | 0101 |
| Agent protocol | A2A 1.0 `SendMessage` with `returnImmediately`; SPA polls `GetTask` (45 s proxy limit) | 0102 |
| Agent visibility | `roles` of the OBO token vs `requiredRoles` metadata; endpoint must be on the gateway host | 0103 |
| Backend credential | User-assigned identity as federated credential of `app-portal-<env>`; no secret | 0104 |
| Contract key | Read at run time from the gateway Key Vault | 0105 |
| Index content | Metadata only; transcripts from the agent (`ListTasks`) | 0106 |
| Cosmos DB settings | `/userId` partition, narrow index, periodic local backup, built-in data role | 0107 |
| Container Apps | Workload profiles, Consumption, 0.25 vCPU / 0.5 GiB, 0–2 replicas | 0108 |
| Registry | ACR Basic per environment, managed identity pull | 0109 |
| Telemetry | App Insights on the AI trace workspace through the hub AMPLS; no browser telemetry | 0110 |
| Lookups | Subscriptions by display name, gateway names from the naming module, apps by display name | 0111 |
| Terraform style | azurerm/AzAPI resources + platform modules | 0112 |
| SPA | MSAL redirect, runtime `config.json`, locked-down `staticwebapp.config.json` | 0113 |
| Pipeline | One environment per run: validate, build, infra plan/apply, deploy; destroy = infra only | 0114 |
| Delivery | Build once; push and deploy with the apply service connection | 0115 |
| CI | tflint, `terraform test`, checkov baseline, gitleaks, ruff/pytest, Vitest, pipeline expansion tests | 0116 |
| Subnets | Container Apps first /24, endpoints next /26; NSGs | 0117 |
| Backend runtime | Python 3.13, hashed pins at least two weeks old | 0118 |
| Lab profile | Same SKUs in dev and prod, scale to zero; production changes documented | 0119 |

## 3. Identity

- **Sign-in:** the SPA signs users in to `app-portal-<env>` (MSAL redirect, scope
  `api://<client ID>/access_as_user`). The enterprise app requires assignment; `identity/assignments` assigns
  every `Agent-Portal-Users` member (platform ADR-0107).
- **Backend:** validates the v2 token (issuer `https://login.microsoftonline.com/<tenant>/v2.0`, audience the
  client ID, tenant, scope). On-behalf-of with MSAL, client assertion = the backend identity's token for
  `api://AzureADTokenExchange`, scope `api://<app-aigw-<env> client ID>/.default`. The resulting token carries
  the user's gateway roles (`Agent.Invoke`).
- **Gateway:** checks the token's audience and `Agent.Invoke` plus the `portal-backend` contract's key
  (ai-platform ADR-0011).
- **Managed identity everywhere:** `id-portal-backend-<env>-eus2-001` — AcrPull, Cosmos DB Built-in Data
  Contributor (database `portal`), Monitoring Metrics Publisher; on the gateway side Key Vault Secrets User and
  Reader on API Center (hand-over §5).

## 4. Data

Cosmos DB item per conversation: `id`, `userId` (partition), `agentId`, `agentName`, `contextId`, `taskId`,
`taskState`, `messageCount`, `createdAt`, `updatedAt`. No message text (ADR-0106).

## 5. API

| Method and path | Purpose |
|---|---|
| `GET /api/agents` | Agents the user may use |
| `GET /api/conversations` | The user's conversations, last activity first |
| `POST /api/conversations` `{agentId}` | Start a conversation |
| `GET /api/conversations/{id}` | Metadata + transcript from the agent (`historyAvailable`) |
| `DELETE /api/conversations/{id}` | Remove from the index |
| `POST /api/conversations/{id}/messages` `{text}` | Send (≤ 4,000 characters); answer or `pending` task |
| `GET /api/conversations/{id}/tasks/{taskId}` | Poll a pending task |
| `GET /healthz` | Container Apps probes (not proxied) |

## 6. Lab vs production

| | Lab (built) | Production (documented) |
|---|---|---|
| Edge | SWA public endpoint + Entra; linked backend | Front Door Premium + WAF, Private Link origins |
| Backend | Scale to zero | `min_replicas = 1`, zone redundancy |
| Registry | ACR Basic, public endpoint, Entra only | Premium, private endpoint, dedicated data endpoints |
| Cosmos DB | Periodic backup, local redundancy | Continuous backup, zone redundancy |

## 7. Verified and not verified

Verified offline (2026-11-16): `terraform fmt`/`validate`/tflint and 13 mocked `terraform test` runs; checkov
against the reviewed baseline; gitleaks; backend ruff + 61 pytest tests and a hash-checked install with a
uvicorn smoke run; frontend TypeScript 7 typecheck, 29 Vitest tests and a production build; pipeline YAML
expanded for every branch and action (12 tests).

Not verified (needs Azure): the backend image build (Docker wasn't running), the deploy stage, whether Static
Web Apps forwards `X-Portal-Authorization` to the linked backend, the placeholder first revision, API Center's
`a2a` kind, the agent's A2A behaviour, firewall FQDNs for the deploy client. Each is listed in its ADR and in
the hand-over.

## 8. Open decisions

None.
