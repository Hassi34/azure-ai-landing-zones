# Hand-over: changes other repositories need for the staff knowledge assistant

From the session that wrote this repository (2026-11-16). Nothing here was applied: this repository's session
writes only `zava-staff-knowledge-assistant/`. Each item names the owner repository, the file and the
values. Placeholders: `<env>` = `dev` | `prod`; `<sfx>` = the naming module's 4-character suffix of that
resource; ranges marked *illustrative* follow the diagrams' first-fit allocation — use the /22 vending got.

Priority: **1–4 block the first dev release**; 5–8 are needed for a complete lab; 9–11 are follow-ups.

## 1. Embeddings auth — key + token through the gateway adapter (zava-ai-platform, zava-platform/identity)

Decided 2026-11-26 (ska ADR-0121, ai-platform ADR-0188): the `ska-search-embeddings` contract stays as it is
(key + JWT + `Model.Invoke`). AI Search uses a custom Web API skill and vectorizer, which send the contract key in
`api-key` **and** a token for `app-aigw-<env>` (`authResourceId`), to the gateway's search-embeddings adapter, which
calls the Azure OpenAI API with both. Remaining steps for the platform:

- **zava-platform/identity/assignments**: give the AI Search identity `Model.Invoke` on `app-aigw-<env>`
  (`ska-dev-search` / `ska-prod-search`, principal from this repository's `principals_for_gateway_app_roles.search`;
  see `assignments.tfvars.example`).
- **zava-ai-gateway-config `<env>/llm-backend-onboarding.tfvars`**: `search_embeddings_adapter = { enabled = true }`
  (plus `allowed_source_ranges` when APIM sees AI Search's own addresses), applied **together with item 2**.
- No change to `ska-search-embeddings.tfvars`: `jwt_required = true`, `required_roles = ["Model.Invoke"]` stay.

## 2. Network entry from AI Search to the adapter (zava-ai-platform/gateway — needs Security-Ops approval)

AI Search calls the adapter from Microsoft's network, at indexing and for **every staff question** (query-time
vectorizer). The dev APIM is in **internal** VNet mode, so Search can't reach it. A Search shared private link to
APIM needs **APIM Premium v2** and covers indexer enrichments only, not query-time vectorization, so it can't be the
whole answer. The chosen design (ska ADR-0121) is one narrow entry:

- reachable for `/search-embeddings/*` only, nothing else on the gateway;
- allowed only from AI Search's outbound ranges (`AzureCognitiveSearch` service tag), as a WAF/NSG rule on the
  entry or as the adapter's `allowed_source_ranges` when APIM sees Search's address;
- every request still needs the contract key and a valid token (checked by the gateway's Azure OpenAI API).

Ways to build it (platform's choice): an Application Gateway (WAF v2) publishing only that path to the internal
APIM, or APIM exposure limited to that path (dev: external VNet mode with every other API refusing non-VNet callers;
prod StandardV2: public access with the same restriction). **Security-Ops approval is required** before it is
built. Until then this repository runs with `"vectorisation": "none"` (keyword + semantic ranker, no gateway calls
from Search); after it, switch to `"gateway"`. The same reachability question exists for Foundry's managed agent
plane → internal APIM (template risk R16).

## 3. Contract key access for the ska pipeline identities (zava-platform/vending, or the gateway)

The ska pipelines read the keys at run time with `AzureKeyVault@2` and `sc-ska-<env>-plan` (ska ADR-0102).

- Role **Key Vault Secrets User** for `id-ska-plan-<env>-eus2-001` (principal of the vended plan identity) at
  **secret scope** on `kv-aigw-<env>-eus2-<sfx>/secrets/SKA-ASSISTANT-LLM-KEY` and
  `kv-aigw-<env>-eus2-<sfx>/secrets/SKA-SEARCH-EMBEDDINGS-KEY`.
- Suggested home: vending's cross-landing-zone access (platform ADR-0123), e.g. in
  `zava-platform/vending/environments/prod/landing-zones/ska-<env>.yaml`:

  ```yaml
  access:
    hub_ampls: true
    trace_workspace: aigw
    gateway_secrets: [SKA-ASSISTANT-LLM-KEY, SKA-SEARCH-EMBEDDINGS-KEY]   # new: Key Vault Secrets User for the plan identity
  ```

  (needs a vending schema change; the alternative is a `secret_readers` list on the gateway's access-contract
  module). If `AzureKeyVault@2` also reads the vault through ARM, add **Reader** on the vault for the same
  identity (to verify at the first plan).
- After the gateway exists, the owner replaces `xxxx` in this repository's
  `pipelines/variables/<env>.yml` (`AIGW_KEY_VAULT_NAME`) and `infra/environments/<env>/infra.tfvars`
  (`ai_gateway_endpoint`, `ai_gateway_audience`).

## 4. Firewall — release jobs to the ska private endpoints (zava-platform/platform/connectivity/firewall-rules)

The release runs on `mdp-devops-eus2-001` and calls Search, document storage and Foundry through their private
endpoints (ska ADR-0115). Add to `firewall-rules/ska.yaml`:

```yaml
network_rule_collections:
  - name: nrc-ska-release
    priority: 200
    action: Allow
    rules:
      # Release jobs (knowledge upload, AI Search definitions, agent deployment, evaluation) → ska private
      # endpoints. Illustrative PE subnets of 10.100.68.0/22 (dev) and 10.100.132.0/22 (prod): use the
      # allocated /22s' third /24, first /25 (snet-ska-<env>-eus2-001-pe).
      - name: devops-to-ska-private-endpoints
        source_addresses: ["@devops"]
        destination_addresses: ["10.100.70.0/25", "10.100.134.0/25"]
        destination_ports: ["443"]
        protocols: [TCP]
```

Also needed, if the gateway pipelines have not added it already: `@devops` → the gateway's private-endpoint
subnet (`snet-aigw-<env>-eus2-001-pe`, illustratively `10.100.67.0/26` dev / `10.100.131.0/26` prod) on 443, for
the gateway Key Vault. The existing `rcg-ska` application rule (Entra, Graph from the spokes) is **not** needed
by the SharePoint indexer (it runs inside AI Search); keep or drop it. PyPI, Entra, ARM and Graph egress for the
pool already exist in `platform.yaml`. Private DNS records for the endpoints come from policy (platform: under
DoNotEnforce they are not created).

## 5. Gateway app role for the Foundry project (zava-platform/identity/assignments)

In the admin-run `assignments.auto.tfvars`, after the first ska apply of each environment (values from
`terraform output principals_for_gateway_app_roles` of `infra/`):

```hcl
gateway_role_assignments = {
  ska-dev-project  = { environment = "dev",  role = "Model.Invoke", principal_object_id = "<foundry_projects.assistant of ska dev>" }
  ska-prod-project = { environment = "prod", role = "Model.Invoke", principal_object_id = "<foundry_projects.assistant of ska prod>" }
}
```

The **Search identity needs Model.Invoke too** (item 1, ska ADR-0121: its custom Web API skill and vectorizer send a
token for the gateway app): add `ska-dev-search` / `ska-prod-search` with `principals_for_gateway_app_roles.search`, as in
`assignments.tfvars.example`.

## 6. SharePoint indexer app registration and test identities (zava-platform/identity — platform ADR-0110)

Needed only to switch `sharepoint.enabled` on (ska ADR-0109).

- App `app-ska-spo-indexer-<env>` (single tenant), **no client secret**.
- Microsoft Graph **application** permissions `Files.Read.All` and `Sites.Selected`, admin consent. (SharePoint
  API permissions are only needed for SharePoint site groups, which the seed sites do not use.)
- Federated identity credential on the app: issuer `https://login.microsoftonline.com/<tenant-id>/v2.0`, subject =
  object (principal) ID of the `srch-ska-<env>-eus2-<sfx>` system-assigned identity (`terraform output
  search_principal_id` of `infra/`), audience `api://AzureADTokenExchange`.
- Per-site read grant for the app (Sites.Selected): `POST https://graph.microsoft.com/v1.0/sites/{site-id}/permissions`
  with `roles: ["read"]` for `/sites/ska-all-staff` and `/sites/ska-nursing-leadership` (sites created by the
  owner, see `knowledge/sharepoint-seed/README.md`).
- Values back to this repository (`knowledge/settings.json` → `sharepoint`): the app's client ID, the tenant ID, and
  the **application (client) ID** of the Search system identity (`FederatedCredentialApplicationId`).
- Test identities for permission-trimming checks: group `ska-test-nursing-leaders`; synthetic users
  `ska-test-staff` (member of `Agent-Portal-Users`) and `ska-test-leader` (`Agent-Portal-Users` +
  `ska-test-nursing-leaders`). The tenant must not use Conditional Access for this preview (Security Defaults
  only — to verify).

## 7. Agent landing zone template fixes (zava-ai-platform/agent-landing-zone)

1. **Foundry soft delete blocks a next-day rebuild.** A destroyed `aif-<wl>-<env>-eus2-<sfx>` stays soft-deleted
   for 48 hours and a create with the same name fails. Purge it on destroy (e.g. an `azapi_resource_action`
   `DELETE` on `Microsoft.CognitiveServices/locations/<region>/resourceGroups/<rg>/deletedAccounts/<name>` run at
   destroy time) or set `properties.restore = true` when a deleted account exists — as the gateway does with
   `purge_soft_delete_on_destroy`. Same check for App Configuration Standard (prod) with purge protection.
2. Output the Foundry **account** principal: add `account_principal_id = azapi_resource.foundry_account.identity[0].principal_id`
   to `output "foundry"`; this repository then drops its `data.azapi_resource.foundry_account` (ska ADR-0101).
3. `examples/ska/README.md`: point to this repository's `infra/` as the real instance.
4. Tag the template (`agent-landing-zone/v1.0.0`) so `infra/main.tf` can switch to the git source (ska ADR-0100).

## 8. Pipeline definitions and authorisations (owner, Azure DevOps — platform ADR-0121)

Create on `zava-staff-knowledge-assistant` with default branch `main`:

| Definition name | YAML |
|---|---|
| `ska-ci` | `pipelines/ci.yml` |
| `ska-infra` | `pipelines/infra.yml` — **this exact name**: `release.yml` triggers on it |
| `ska-release` | `pipelines/release.yml` |

Permit on first run: repositories `zava-platform` and `zava-ai-platform`; variable groups
`vg-ska-dev|prod`; service connections `sc-ska-<env>-plan` (plan jobs and `AzureKeyVault@2`) and
`sc-ska-<env>-apply`; environments `ska-dev|prod` (approval on prod); pool `mdp-devops-eus2-001`. Branch policies
on `develop`/`main`: build validation with `ska-ci` (and `ska-infra` for a dev plan on PRs, path filter `/infra/*`).

## 9. Runbook and drift (zava-platform)

- `docs/runbook-lab-lifecycle.md` steps 9–10: after `ska-infra`, `ska-release` runs automatically (knowledge,
  agent, evaluation); the Model.Invoke assignment (item 5) must exist before the release's evaluation can pass.
  Teardown: `ska-infra` with `action: destroy`, `allowProtectedDeletes: true` **before** the gateway.
- `pipelines/drift.yml`: add `ska-dev/infra` and `ska-prod/infra` (state key `infra.tfstate`); the root needs
  `zava-platform` and `zava-ai-platform` checked out beside it and some value for
  `TF_VAR_ai_gateway_subscription_key` — a dummy should do for a plan, because the key only reaches write-only
  arguments that change with `ai_gateway_subscription_key_version` (ai-platform ADR-0154; to verify).

## 10. Contract quota (zava-ai-gateway-config — optional)

A full evaluation is an estimated 200–250k gpt-5-nano tokens; dev's `ska-assistant` contract allows 1M a month,
so dev runs the 12-question smoke scope. Raise the dev monthly quota only if full runs in dev are wanted.

## 11. Publishing the agent through the gateway (later, with the portal)

The release enables the agent endpoint's A2A protocol and agent card. The gateway's agent API (Agent.Invoke)
for the portal still has to point at the agent endpoint
`https://aif-ska-<env>-eus2-<sfx>.services.ai.azure.com/api/projects/proj-ska-assistant-<env>-eus2-001/agents/ska-staff-knowledge-assistant/endpoint/protocols/a2a`
(path to verify) — gateway-config `agent_apis` work for the portal session.
