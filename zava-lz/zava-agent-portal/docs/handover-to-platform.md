# Hand-over: changes other repositories need for the agent portal

Written by the agent portal session (2026-11-16). This repository was the only one changed; everything
below is for the owners of `zava-platform`, `zava-ai-platform` and `zava-ai-gateway-config`.
Values in angle brackets are known only after the portal's first infrastructure apply in that environment
(`terraform output` in `infra/`, or the run's plan summary).

## Order for the first build

1. **vending** — §1, then apply vending prod (creates/updates `rg-portal-<env>-eus2-001`, spokes, state,
   identities, `vg-portal-<env>`, `sc-portal-<env>-plan|apply`, `portal-<env>`).
2. **identity/assignments** — §3 (Graph read for the portal's pipeline identities, consent grants).
3. **firewall** — §4 (portal spokes and DevOps pool).
4. **gateway** — §5.1–§5.4 (API Center schema and reader variable, agent registration); the gateway must be
   deployed: the portal's plan reads APIM, API Center, Key Vault and the trace workspace by name.
5. **Azure DevOps** — §6, then run `portal` on `develop`: infra apply (dev) creates the backend identity and
   the Static Web App; the deploy stage runs too, but sign-in works only after step 6.
6. **identity** — §2 with the dev outputs (redirect URI, backend principal ID); **gateway-config** — §5.5–§5.7
   (Key Vault and API Center roles for the backend identity, the `portal-backend` contract).
7. Re-run `portal` on `develop`; then the same for prod from `main`.

## 1. Vending — `zava-platform/vending/environments/prod/landing-zones/portal.yaml`

```yaml
resource_providers:
  - Microsoft.App
  - Microsoft.ContainerRegistry # new: one Basic registry per environment (portal ADR-0109)
  - Microsoft.DocumentDB
  - Microsoft.Web

# new: rights outside sub-portal (platform ADR-0123), as the staff knowledge assistant has
access:
  hub_ampls: true       # Application Insights joins ampls-hub-eus2-001 (portal ADR-0110)
  trace_workspace: aigw # Application Insights on log-aigw-trace-<env>-eus2-001 (portal ADR-0110)
```

Why `trace_workspace` matters beyond telemetry: the plan identity's Reader and the apply identity's Log
Analytics Reader (which includes `*/read`) on `rg-aigw-<env>-eus2-001` are what let the portal's Terraform list
`sub-aigw-<env>` and read APIM, API Center and the gateway Key Vault by name (portal ADR-0111). Without it the
plan stops at the precondition on `data.azapi_resource.apim`.

Rights the portal's **apply** identity already gets from vending and that the code relies on: Contributor +
RBAC Administrator (conditioned) on `rg-portal-<env>-eus2-001` (AcrPull, AcrPush and Monitoring Metrics
Publisher assignments, Cosmos DB data-plane role assignment), Network Contributor on
`rg-portal-network-<env>-eus2-001` (two subnets, two NSGs, route table join). **Unverified:** that creating a
workload-profiles Container Apps environment needs no subscription-level right for its managed `ME_…` group
(Azure's resource provider creates it; tag policy already exempts `ME_*`).

Budget: both environments left running cost roughly $45–50/month before usage (portal ADR-0119) against the
$50 budget; daily teardown keeps it far below.

## 2. Identity — `zava-platform/identity/environments/prod/identity.tfvars`

The two commented lines become (platform ADR-0109; code in `identity/portal.tf` is ready):

```hcl
portal_redirect_uris = {
  dev  = ["https://<dev: terraform output static_web_app.default_host>/"]
  prod = ["https://<prod: terraform output static_web_app.default_host>/"]
}

# Federated credential subject = the backend identity's principal (object) ID.
portal_backend_identities = {
  dev  = { principal_id = "<dev: terraform output backend.principal_id>" }   # id-portal-backend-dev-eus2-001
  prod = { principal_id = "<prod: terraform output backend.principal_id>" }  # id-portal-backend-prod-eus2-001
}
```

What the code expects of `app-portal-<env>` and finds already in `identity/portal.tf`: SPA redirect URIs (exact
`https://<host>/`), v2 access tokens (`requested_access_token_version = 2`), scope `access_as_user`,
assignment required, pre-authorized on `app-aigw-<env>`'s `access_as_user` (so the on-behalf-of exchange needs
no user consent), federated credential issuer `https://login.microsoftonline.com/<tenant>/v2.0`, audience
`api://AzureADTokenExchange`. No other Static Web Apps setting is needed in identity: the SPA uses MSAL, not
Static Web Apps authentication (portal ADR-0113).

## 3. Identity assignments — `zava-platform/identity/assignments`

- **Portal users:** nothing new. `main.tf` already assigns every `Agent-Portal-Users` member to
  `app-portal-<env>` (default access) and to `app-aigw-<env>` `Agent.Invoke`; the portal shows agents by that
  role (portal ADR-0103). Re-run after membership changes. Agents with dedicated roles later: add the role to
  `local.gateway_roles` in `identity/locals.tf`, assign it here, and list it in the agent's `requiredRoles`
  (§5.3).
- **Graph `Application.Read.All`** for the portal's pipeline identities, which read `app-portal-<env>` and
  `app-aigw-<env>` by display name (portal ADR-0111) — `assignments.auto.tfvars`:

  ```hcl
  graph_application_readers = [
    # … the gateway's four identities …
    "id-portal-plan-dev-eus2-001", "id-portal-apply-dev-eus2-001",
    "id-portal-plan-prod-eus2-001", "id-portal-apply-prod-eus2-001",
  ]
  ```

  Alternative without Graph rights: set the client IDs in `zava-agent-portal/infra/environments/<env>.tfvars`
  (`entra = { portal_client_id = "…", gateway_client_id = "…" }`).
- **Recommended: admin consent for the portal's own scope.** On first sign-in the SPA asks for
  `api://<app-portal client ID>/access_as_user` (plus `openid profile offline_access`). If the tenant restricts
  user consent, users are blocked. New resources in `assignments/main.tf` (admin-run, Graph
  `DelegatedPermissionGrant.ReadWrite.All` via the administrator's role):

  ```hcl
  resource "azuread_service_principal_delegated_permission_grant" "portal_self" {
    for_each                             = var.environments
    service_principal_object_id          = data.azuread_service_principal.portal[each.key].object_id
    resource_service_principal_object_id = data.azuread_service_principal.portal[each.key].object_id
    claim_values                         = ["access_as_user"]
  }

  resource "azuread_service_principal_delegated_permission_grant" "portal_graph" {
    for_each                             = var.environments
    service_principal_object_id          = data.azuread_service_principal.portal[each.key].object_id
    resource_service_principal_object_id = data.azuread_service_principal.msgraph.object_id
    claim_values                         = ["openid", "profile", "offline_access", "User.Read"]
  }
  ```

## 4. Firewall — `zava-platform/platform/connectivity/firewall-rules/`

### 4.1 `portal.yaml` (replace the file)

Replace `<portal-dev /22>`, `<portal-prod /22>`, `<aigw-dev /22>`, `<aigw-prod /22>` with the ranges vending
allocated (the README's "narrow a rule to a spoke's /22"); until then `@nonprod` / `@prod` work but are wider
than needed. Sources: Microsoft's Container Apps firewall list for workload-profiles environments with UDR.

```yaml
# Agent portal backend spokes (owner: AI-Platform-Ops). Container Apps platform dependencies, Entra, the
# environment's registry, Azure Resource Manager (API Center catalogue) and the gateway spoke (portal
# ADR-0101, ADR-0103, ADR-0105, ADR-0109). Cosmos DB is a private endpoint in the same spoke and the hub
# AMPLS is reached over the peering: no rules for them.
name: rcg-portal
priority: 500
application_rule_collections:
  - name: arc-portal
    priority: 100
    action: Allow
    rules:
      - name: entra-id
        source_addresses: ["<portal-dev /22>", "<portal-prod /22>"]
        destination_fqdns: ["login.microsoftonline.com", "*.login.microsoftonline.com", "*.login.microsoft.com", "graph.microsoft.com", "*.identity.azure.net"]
        protocols: [{ type: Https, port: 443 }]
      - name: container-apps-platform
        source_addresses: ["<portal-dev /22>", "<portal-prod /22>"]
        destination_fqdns: ["mcr.microsoft.com", "*.data.mcr.microsoft.com"]
        protocols: [{ type: Https, port: 443 }]
      - name: container-registry
        source_addresses: ["<portal-dev /22>", "<portal-prod /22>"]
        # Basic registries keep layers in Microsoft-managed storage; narrow to crportal<env>eus2<sfx>.azurecr.io
        # and the blob host seen in the firewall logs after the first pull.
        destination_fqdns: ["*.azurecr.io", "*.blob.core.windows.net"]
        protocols: [{ type: Https, port: 443 }]
      - name: azure-resource-manager
        source_addresses: ["<portal-dev /22>", "<portal-prod /22>"]
        destination_fqdns: ["management.azure.com"]
        protocols: [{ type: Https, port: 443 }]
network_rule_collections:
  - name: nrc-portal
    priority: 200
    action: Allow
    rules:
      - name: gateway-dev # internal APIM and the gateway Key Vault's private endpoint
        source_addresses: ["<portal-dev /22>"]
        destination_addresses: ["<aigw-dev /22>"]
        destination_ports: ["443"]
        protocols: [TCP]
      - name: gateway-prod
        source_addresses: ["<portal-prod /22>"]
        destination_addresses: ["<aigw-prod /22>"]
        destination_ports: ["443"]
        protocols: [TCP]
      - name: container-apps-service-tags
        source_addresses: ["<portal-dev /22>", "<portal-prod /22>"]
        destination_addresses: ["AzureActiveDirectory", "MicrosoftContainerRegistry", "AzureFrontDoor.FirstParty"]
        destination_ports: ["443"]
        protocols: [TCP]
```

### 4.2 `platform.yaml` — DevOps pool egress for the portal's pipelines

Add to `arc-devops-pool` (source `@devops`), HTTPS 443:

| Rule | FQDNs | Used by |
|---|---|---|
| `npm` | `registry.npmjs.org` | `npm ci`, `npx @azure/static-web-apps-cli` |
| `docker-hub` | `registry-1.docker.io`, `auth.docker.io`, `production.cloudflare.docker.com` | `python:3.13-slim-trixie` base image |
| `trivy-db` | `mirror.gcr.io`, `ghcr.io`, `pkg-containers.githubusercontent.com` | Trivy vulnerability database |
| `container-registry` | `*.azurecr.io`, `*.blob.core.windows.net` | `docker push` (narrow as in §4.1) |
| `static-web-apps` | `aka.ms`, `*.azurestaticapps.net`, and the host `aka.ms/swalocaldeploy` redirects to | Static Web Apps CLI deploy client — **unverified**, check the firewall log on the first run |
| `node` | `nodejs.org` | `UseNode@1`, only if the pool image doesn't carry Node 24 |

The pool image also needs Docker and `jq` (Microsoft's Ubuntu images have both).

## 5. Gateway — `zava-ai-platform` and `zava-ai-gateway-config`

### 5.1 API Center metadata schema — `zava-ai-platform/gateway/modules/apic/apic-metadata.json`

Add (portal ADR-0103):

```json
{
  "name": "requiredRoles",
  "schema": "{\"title\":\"Required roles\",\"description\":\"Gateway app roles (app-aigw-<env>) whose holders see this agent in the agent portal; empty means Agent.Invoke\",\"type\":\"array\",\"items\":{\"type\":\"string\"}}",
  "assignedTo": [{ "entity": "api", "required": false }]
}
```

### 5.2 API Center reader for the portal backend — `zava-ai-platform/gateway/stacks/platform`

No input exists today. Proposed: `variable "api_center_reader_principal_ids" { type = map(string), default = {} }`
and, for each, `azurerm_role_assignment` with **Reader** (`acdd72a7-3385-48ef-bd42-f606fba81ae7`) on the API
Center resource. The backend reads `…/workspaces/default/apis` and `…/apis/<name>/deployments` through Azure
Resource Manager (API version 2024-03-01).

### 5.3 Registering an agent so the portal shows it

- API kind **`a2a`** (the `api-center-registration` module's `kind`). **Unverified** that API Center accepts this
  value; if it uses another, set `agent_catalogue.api_kinds` in the portal's tfvars (no code change).
- One **active** deployment whose `server.runtimeUri` starts with the gateway URL exactly
  (`https://apim-aigw-<env>-eus2-<sfx>.azure-api.net/<path>`): the portal ignores any other host (ADR-0103).
- Optional custom property `requiredRoles`, e.g. `["Agent.Invoke"]`; `Visibility: false` hides it. The module
  writes `customProperties = {}` today — it needs an input for these.
- The agent speaks A2A 1.0 JSON-RPC at that URI: `SendMessage` (honouring `configuration.returnImmediately`),
  `GetTask`, and preferably `ListTasks` (filter `contextId`) for the portal's history (portal ADR-0102, ADR-0106).
- Title and summary are shown to users.

### 5.4 Internal name resolution

The portal backend resolves `apim-aigw-<env>-eus2-<sfx>.azure-api.net` (internal APIM in dev) and
`kv-aigw-<env>-eus2-<sfx>.vault.azure.net` (private endpoint) through the hub resolver 10.100.0.228. Please
confirm the gateway's DNS records are in zones linked to the hub.

### 5.5 Key Vault reader — `zava-ai-gateway-config/<env>/platform.tfvars`

```hcl
secret_reader_principal_ids = {
  portal_backend = "<env: terraform output backend.principal_id>" # id-portal-backend-<env>-eus2-001 reads PORTAL-AGENT-KEY
}
```

This grants Key Vault Secrets User on the whole vault (every contract's key); a role assignment on the single
secret `PORTAL-AGENT-KEY` would be tighter (portal ADR-0105).

### 5.6 API Center reader value — `zava-ai-gateway-config/<env>/platform.tfvars`

```hcl
api_center_reader_principal_ids = {
  portal_backend = "<env: terraform output backend.principal_id>"
}
```

### 5.7 Access contract — `zava-ai-gateway-config/<env>/access-contracts/portal-backend.tfvars`

Rename `portal-backend.tfvars.example` to `portal-backend.tfvars` once the first agent API is published in APIM
(AI-Platform-Ops + Security-Ops approval). The portal relies on exactly these values, which the example already
has: `api_key_secret_name = "PORTAL-AGENT-KEY"` (the portal's `gateway.key_secret_name` default),
`jwt_required = true`, `required_roles = ["Agent.Invoke"]` (add any dedicated agent roles), `agent_apis` and
`api_name_mapping.AGENT` listing every agent API the portal may call, `agent_limit` 60/minute, 100,000/month.

## 6. Azure DevOps (bootstrap or owner)

- Pipeline definitions on `zava-agent-portal`, default branch `main`: `zava-agent-portal-ci` →
  `pipelines/ci.yml`; `portal` → `pipelines/portal.yml`.
- On first run, permit: repository `zava-platform`, variable groups `vg-portal-dev|prod`, service
  connections `sc-portal-dev|prod-plan|apply` (the deploy stage's `AzureCLI@2` names the apply connection),
  environments `portal-dev|prod`, pool `mdp-devops-eus2-001`.
- Branch policies on `develop` and `main`: build validation with `zava-agent-portal-ci`.
- Optional: add `portal-dev` / `portal-prod` (`infra`, `infra.tfstate`, `environments/<env>.tfvars`) to
  `zava-platform/pipelines/drift.yml`.

## 7. Project context (main session)

`project-context/03-architecture-at-a-glance.md` (L3 portal state: written, mock-tested), `04-progress-log.md`,
`05-trajectory.md`, and the diagrams' portal values (names `stapp-`, `cae-`, `ca-portal-api-`, `crportal…`,
`cosmos-portal-…`, `appi-portal-…`; subnets first /24 + .1.0/26).
