# Runbook — lab lifecycle: build, learn, tear down, rebuild

Decision: [platform ADR-0122](adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md).
Build the whole estate, learn it, tear down the cost layers within a day, rebuild on demand.

## What it costs while it runs (list prices, East US 2)

| Part | Subscription | Per day | Paid by |
|---|---|---|---|
| Hub: Firewall Basic, DNS resolver inbound endpoint, zones, logs | `sub-platform` | ≈ $19 | trial credit ($200 ≈ 10 days) |
| Gateway dev (APIM Developer, Logic App WS1, endpoints, Event Hub) | `sub-aigw-dev` | ≈ $10 | Customer Agreement |
| Gateway prod (APIM StandardV2 …) | `sub-aigw-prod` | ≈ $32 | Customer Agreement |
| Agent landing zone, each environment (AI Search Basic, ACR Premium, endpoints) | `sub-ska-dev` / `-prod` | ≈ $6.50 | Customer Agreement |
| Foundations left after teardown | mostly `sub-platform` | ≈ $1.50–2 | trial credit |

Everything on is about $75 a day; dev only is about $36 a day. Model calls are pay per token on top.

When the trial credit is spent or 30 days have passed, Azure disables `sub-platform` until you upgrade it
to pay-as-you-go (Azure portal → Subscriptions → sub-platform → Upgrade). State, pipeline identities, the
agent pool and the hub live there, so upgrade before the credit runs out if you want to rebuild later.

## First build (in order)

| # | Step | How | Waits on |
|---|---|---|---|
| 1 | bootstrap phase 1 | locally, [bootstrap/README.md](../bootstrap/README.md) | ADO organization, PAT, Owner + elevated access, `sub-canary` |
| 2 | identity | `identity` pipeline (main, approval) | 1 |
| 3 | platform: governance canary → governance prod → management → connectivity | `platform` pipeline (develop for canary, main for prod) | 2; persona object IDs and mailboxes in `platform/environments/*` |
| 4 | Entra AuditLogs diagnostic setting | by hand (platform ADR-0211) | 3 |
| 5 | vending canary, prod | `vending` pipeline | 3; subscriptions created by hand and their IDs in the definition files |
| 6 | bootstrap phase 2 | locally (peering, private state) | 3 |
| 7 | identity/assignments | locally, as an admin: portal users, gateway identities' Graph read | 5 |
| 8 | gateway dev: network → platform → gateway-config → llm-backend-onboarding → access-contracts | gateway pipeline (or `task up ENV=dev`) | 5, 7 |
| 9 | staff knowledge assistant dev: infra | `ska-infra` (develop) | 8; contract key in the pipeline; then identity/assignments for the project's `Model.Invoke` |
| 10 | staff knowledge assistant dev: release | `ska-release` (runs after `ska-infra`): knowledge, agent, evaluation | 9; contract `secret_reader_principal_ids` filled with `id-ska-plan-dev` |
| 11 | agent portal dev | `portal` (develop): infra, then deploy | 8; then identity (redirect URI, backend credential), gateway-config (API Center and Key Vault readers, `portal-backend` contract), identity/assignments; re-run |
| 12 | prod gateway, ska prod, portal prod (optional) | as 8–11 from `main` | 11 |

Create time: APIM Developer 30–45 minutes, everything else minutes.

## Teardown (same day, in this order)

| # | Step | How |
|---|---|---|
| 0 | Agent portal (prod, then dev) | `portal` with `action: destroy` |
| 1 | Agent landing zones (prod, then dev) | `ska-infra` with `action: destroy` (or `terraform plan -destroy` + apply locally) |
| 2 | Gateway: access-contracts → llm-backend-onboarding → gateway-config → platform → network, prod then dev | gateway pipeline with `action: destroy` (or `task down ENV=<env>`) |
| 3 | Hub switches: `enable_firewall`, `enable_dns_resolver`, `enable_bastion`, `enable_jumpbox` = `false` in `platform/environments/prod/connectivity.tfvars` | PR to `main` → `platform` pipeline applies after approval |

Protected types (resource groups, Key Vaults, workspaces, VNets, identities) are deleted only when the run's
"Allow deleting protected resources" box is ticked.

Kept on purpose: management groups and policy, Entra groups and apps, vending (subscriptions, spokes, state,
identities, service connections), bootstrap (state, agent pool — billed only while jobs run), the central
workspace (1 GB/day cap), the hub VNet, private DNS zones, AMPLS and AVNM IP pools. The hub is switched off,
not destroyed: spokes peer with it and vending reads its firewall and resolver addresses.

## Rebuild

1. Hub switches back to `true` (PR → `platform` pipeline).
2. Gateway, then agent landing zones, as in the first build (steps 8–10). Names are the same: APIM and Foundry
   accounts were purged on destroy; Key Vaults and Log Analytics workspaces are recovered by name.
3. identity/assignments if new managed identities need gateway roles (their object IDs change on rebuild).

## Values known only after a deployment

| After | Put | Where |
|---|---|---|
| vending | object ID of `id-ska-plan-<env>-eus2-001` | `zava-ai-gateway-config/<env>/access-contracts/ska-*.tfvars` → `secret_reader_principal_ids` |
| vending | spoke /22s | narrow `@nonprod` / `@prod` in `platform/connectivity/firewall-rules/portal.yaml` and `ska.yaml` |
| gateway | Key Vault name and gateway endpoint | `zava-staff-knowledge-assistant/pipelines/variables/<env>.yml`, `infra/environments/<env>/infra.tfvars` |
| ska infra | Foundry project principal | `identity/assignments` → `gateway_role_assignments` (Model.Invoke) |
| portal infra | Static Web App host, backend principal | `identity/environments/prod/identity.tfvars` (`portal_redirect_uris`, `portal_backend_identities`) |
| portal infra | backend principal | gateway-config `<env>/platform.tfvars` → `api_center_reader_principal_ids`, `secret_reader_principal_ids` |

## Azure DevOps definitions created by hand

Bootstrap creates the zava-platform pipelines. The others are created once in Azure DevOps, with their
resources permitted on the first run (platform ADR-0121): `gateway`, `ci` and `gateway-drift` (zava-ai-platform),
`zava-ai-gateway-config-ci`, `ska-ci`, `ska-infra` (exact name — `ska-release` triggers on it), `ska-release`,
`zava-agent-portal-ci`, `portal`. Details: each repository's `pipelines/README.md` and `docs/handover-to-platform.md`.
