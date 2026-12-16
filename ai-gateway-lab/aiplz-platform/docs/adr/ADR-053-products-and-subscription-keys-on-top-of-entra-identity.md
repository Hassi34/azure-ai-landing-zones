# ADR-053: Products and subscription keys on top of Entra identity

- Status: Accepted (2026-12-09; spec approved by the owner 2026-12-08)
- Repository: aiplz-platform (`bootstrap/rbac-gateway-keys.tf` custom roles and constrained delegation,
  `modules/agent-landing-zone/key-vault.tf` one Key Vault per landing zone, `modules/naming` the vault, its private
  endpoint and `privatelink.vaultcore.azure.net`, `stacks/network` the zone and gateway-config's right on it,
  `modules/apim-gateway` key masking in diagnostics, `functions/usage-ledger` usage schema,
  `scripts/t2_public_refused.py`);
  aiplz-gateway-config (`modules/apim-api` keys required, `modules/app-onboarding/gateway-key.tf` product,
  subscription, rotation, delivery, `modules/landing-zone-attachment` the vault's DNS record, `stacks/apis` products
  linked to APIs and the all-access subscription suspended, `policies/` binding check and key errors, onboarding
  schema `key_generation`); agent-staff-assistant (`staff_assistant/gateway.py` key read and `api-key` transport,
  `smoke/` T14, `infra/` `GATEWAY_KEY_SECRET_URI`)
- Builds on: ADR-008 (keyless calls), ADR-027 (audience and limit responses), ADR-049 (tracing), ADR-050 (Foundry
  prompt agents), ADR-051 (usage events), ADR-052 (one landing zone per workload); aiplz-gateway-config ADR-037
  (one state per onboarding file), ADR-038 (caller registry), ADR-040 (uniform errors)
- Amends: ADR-050 (the Foundry entrance is no longer identity-only; the project's gateway connection moves to the
  onboarding state and carries the key); aiplz-gateway-config ADR-037 (onboarding creates the key; "keyless" now means
  no key for Azure, not no key for the gateway), ADR-038 (the registry binds each caller to its subscription), ADR-040
  (three new error codes); agent-staff-assistant ADR-042 (the agent injects its own client to add the key)

## Context

Until now the gateway let a caller in on one credential: an Entra token for `api://app-aigw-<env>` whose object ID is
in the caller registry. That is strong, but it is one lock. The owner asked for a second one on every API, as AI
Citadel does, while keeping identity as the real test.

What the references say (checked 2026-12-09):

- Microsoft, API Management authentication overview (learn.microsoft.com/azure/api-management/
  authentication-authorization-overview): "On its own, a subscription key isn't a strong form of authentication."
  A key says which product a call is for, not who is calling.
- Microsoft, subscriptions in API Management (…/api-management-subscriptions): keys are scoped to a product, an API or
  all APIs; every instance has a built-in all-access subscription; a key "is by default passed to the backend".
- Microsoft, error handling (…/api-management-error-handling-policies): a missing or invalid key is refused by APIM's
  own `authorization` step with 401 and reason `SubscriptionKeyNotFound` or `SubscriptionKeyInvalid`, and `on-error`
  runs, so the body can be reshaped.
- Microsoft, Key Vault network security (learn.microsoft.com/azure/key-vault/general/network-security): the firewall
  applies to the data plane; management-plane operations, including "deployment of secrets … through ARM templates",
  are not blocked by it.
- AI Citadel (local `terraform-ai-gateway-landing-zone`, `docs/ACCESS_CONTRACTS_GUIDE.md`,
  `modules/access-contract`): an access contract is one APIM product per service (subscription required, no
  approval, published) and one subscription scoped to it (an azapi resource, so its keys never enter state). The key
  is read by an ephemeral `listSecrets` and written only to write-only arguments: a Key Vault secret's `value_wo` and
  a Foundry connection's `sensitive_body`. A `time_rotating` clock (`secret_rotation_days` 60) rewrites the secret
  with a new expiry (`secret_validity_days` 90); the key itself changes only when someone regenerates it. A JWT check
  is optional per service.

The core fact: **two credentials, one caller.** The key is the door code for one door (one product, one API); the
token is the staff badge. The guard opens only when both are valid **and** belong to the same person: a door code
someone else learned does not lend them your badge, and your badge does not open a door you have no code for.

## Decision

```
caller ──► APIM key check (built in, before any policy) ── no key / wrong key ──► 401 subscription_key_missing|invalid
             │ the key of product aiplz-<app>, linked to the API of the app's kind only
             ▼
           API policy: private source (/openai) ─► token audience ─► caller registry (oid) ─► binding:
             the accepted key's subscription is this caller's own ── else ──► 403 subscription_mismatch
             ▼
           model allow-list, limits, PII, content safety … unchanged; the key is removed before the backend call
```

1. **Keys on every API.** Both entrances (`/openai`, `/foundry/openai`) set `subscription_required`; the key is the
   `api-key` header (as in Citadel's LLM APIs and the Azure OpenAI SDKs) or the `api-key` query parameter. The API
   policy deletes both at the end of inbound, so the key never reaches Foundry.
2. **One product and one subscription per onboarded agent**, created by the agent's onboarding state (one state per
   file, ADR-037): product `aiplz-<app>` (subscription required, no approval, published), subscription `aiplz-<app>`
   scoped to it (azapi: state `active`, which ARM would otherwise leave `submitted`; `allowTracing` false). The
   `apis` stack links each product to the API of the agent's kind (`app` → `azure-openai`, `foundry-project` →
   `azure-openai-foundry`) and checks the products exist. No subscription is scoped to all APIs; the built-in
   all-access subscription (`master`) is set to `suspended` by the `apis` stack.
3. **Binding in the app fragment.** The API policy records the accepted key's subscription and product
   (`aiplz-subscription`, `aiplz-product`, last segment of the IDs). The app's fragment, after its caller match and
   before the model check, refuses any other subscription: 403 `subscription_mismatch`. A valid key with another
   agent's token, or the all-access key, is refused.
4. **Uniform errors.** `aiplz-errors` maps APIM's own key refusals (401, source `authorization`) to
   `subscription_key_missing` and `subscription_key_invalid`; the binding adds `subscription_mismatch`.
5. **Delivery through a Key Vault per workload landing zone.** The template creates `kvagent<code><env><sfx>`
   (Standard, RBAC, public access off, purge protection, 7-day soft delete, firewall Deny with no bypass) and its
   private endpoint in `snet-pe`, without a DNS zone group; `privatelink.vaultcore.azure.net` lives in the hub and
   gateway-config's landing-zone attachment links it and writes the vault's A record, like the gateway's own.
   The onboarding state (kind `app`) reads the key with an ephemeral `listSecrets` and writes secret
   `aiplz-gateway-key-<app>` with an `azapi_resource_action` PUT on the **management plane**
   (`Microsoft.KeyVault/vaults/secrets`), the value in `sensitive_body`: the vault stays private, the Microsoft-hosted
   pipeline needs no line of sight, and the key is in neither plan nor state. Each caller gets Key Vault Secrets User
   on its own secret only.
6. **Rotation that changes the key.** A `time_rotating` clock (60 days) or a higher `key_generation` in the
   onboarding file replaces `terraform_data.key_roll`, which runs `regeneratePrimaryKey`; the state then rewrites the
   secret (or the Foundry connection) with the new key. The secret's `exp` is the clock's last turn plus 90 days, so
   a `key_generation` roll keeps the expiry it had: still 30 days after the next scheduled roll. In the lab, lab-down
   destroys every onboarding state (product and subscription), so each lab-up issues new keys and overwrites the
   secrets; the 60-day clock matters where an environment stays up.
7. **Agents read their key at run time.** A container agent gets `GATEWAY_KEY_SECRET_URI` (versionless) and reads
   the secret with its own identity through the private endpoint, keeps it in memory, sends it as `api-key`, and
   after a 401 `subscription_key_invalid` reads it once more and retries (no restart, no new revision). The smoke job
   reads it the same way.
8. **Foundry projects.** A `foundry-project` file now names its `landing_zone` and exactly one caller, the project
   `proj-agent-<lz>-<code>-<env>`. Its onboarding state creates the project's gateway connection (Citadel: the access
   contract creates it), with the project's managed-identity token for our audience and the key as a custom
   `api-key` header in `sensitive_body`, rewritten when the key changes.
9. **Rights, narrow and delegated.** Bootstrap defines *aiplz Gateway Key Writer* (vault and secret read/write,
   Foundry project connection read/write/delete) for `gwcfg-apply-<env>` on each workload's resource group, and lets
   it assign only Key Vault Secrets User there (RBAC Administrator with a condition); *aiplz Deleted Key Vault
   Reader* lets the agent apply identities recover a soft-deleted vault on a rebuild. APIM rights are unchanged:
   gateway-config already holds API Management Service Contributor (products, subscriptions, `listSecrets`,
   regeneration).
10. **Never in logs.** Diagnostics mask the `api-key` header (Azure accepts only `Mask` for headers; `Hide` fails with
    400 ValidationError) and hide the `api-key` query parameter; usage events carry
    `apimSubscriptionId` and `apimProduct`, never the key; the agents never log, print or `repr` it.

## Where we differ from AI Citadel, and why

| Topic | Citadel | Here |
|---|---|---|
| Identity | JWT optional per service | token always required; the key is bound to the token's caller (`subscription_mismatch`) |
| Rotation | the clock rewrites the same key with a new expiry | the clock (or `key_generation`) regenerates the key, then rewrites it: a leaked key dies within 60 days |
| Writing the secret | `azurerm_key_vault_secret` `value_wo` (data plane) | management-plane PUT (`azapi_resource_action`): the vault has no public data plane and the pipelines run outside the VNet |
| Who reads it | the consumer's choice | the agent, at run time, from its landing zone's vault; Secrets User on its own secret only |
| Products | per service of a use case | per onboarded agent, one API each |

## Deviations from the approved spec (2026-12-08)

- **The binding check sits in the app fragment**, not the API policy: the fragment already matches the caller, so
  the check needs no second lookup and ends with the other per-app refusals.
- **Agents read the key at run time, not through a Container Apps Key Vault reference.** An agent is deployed before
  its onboarding file merges, and a reference to a secret that does not exist yet fails the revision; Learn is silent
  on references to a vault with public access off; and a reference refreshes within 30 minutes, while the run-time
  read follows a rotation on the next refused call. The read uses the HTTP library openai already brings (`httpx2`),
  so the image gains no dependency.
- **The Foundry connection moved** from the landing-zone template to the onboarding state (as in Citadel), because
  the key exists only there.
- **No "APIM subscription key reader" role**: gateway-config already holds API Management Service Contributor on the
  gateway, which covers `listSecrets` and regeneration; a second role would add nothing.
- **Rotation regenerates the key** (`key_generation` for an immediate roll) rather than only rewriting it.
- **The secret is not deleted on offboarding.** The Key Vault management plane has no secret DELETE; the data plane
  is private. The dead key expires (`exp`) and opens nothing once its subscription is gone; re-onboarding overwrites
  it.
- **Tests of the ephemeral read use the real azapi provider offline** (a fake OIDC token, no network call during
  plan): mock providers cannot mock ephemeral resources, and `terraform validate` rejects an ephemeral resource on an
  aliased provider.
- **T2 changed.** Without a key, the internet now gets 401 `subscription_key_missing` from both entrances (the key
  check comes first). The lab-up pipeline runs it that way; a person who read an agent's key can run it with
  `--key-env` to see `/openai` answer 403 `private_access_only` and `/foundry/openai` 401
  `subscription_key_invalid`.
- **T14 added** to the in-VNet smoke test (a token without a key: 401); T3 now sends the key without a token, T4 the
  probe's token with the agent's key.

## Consequences

- A secret exists per container agent, in its workload's vault, never in Terraform state, plan, outputs, pipeline
  logs, App Insights or the usage ledger. Its leak alone opens nothing: the token and the binding still apply.
- Rotation is a duty with a clock: every 60 days the next onboarding apply regenerates the key. Between the
  regeneration and an agent's next call there is one refused call and a retry; an agent that cannot read Key Vault
  fails with `gateway_key_unavailable_<status>` instead of calling without a key.
- Onboarding order matters a little more: the landing zone (and its vault) before the agent's file, the agent's file
  before its first call. Until the file merges, the agent's calls fail with `gateway_key_unavailable_404`.
- Cost: Key Vault Standard (a few cents per 10,000 operations) and one private endpoint per workload landing zone
  (about $7 a month).
- The subscription must register the `Microsoft.KeyVault` resource provider (guide step 1.3). It was missing from that
  list, and the first landing zone stopped with 409 `MissingSubscriptionRegistration` (2026-12-15); the guide now checks
  its list against every resource type in the three repositories.
- The binding has no live test (it needs two agents' keys): the golden-file tests of the app fragment cover it. Its
  expressions, the key errors, the private source and the usage fields were also compiled and run once against
  stubbed APIM types while this was built; that harness is not kept in the repositories.

## Production requirements

- Keep the rotation clock at 60 days or less and the validity at 90 days or less (ALZ's Key Vault guardrail allows 90).
- Alert on 401 `subscription_key_invalid` and 403 `subscription_mismatch` per caller in App Insights: a spike is a
  stale agent or a key used by someone else.
- Purge protection stays on; a vault is never purged by a pipeline.

## To verify on the first deployment

- Confirmed (2026-12-15): the built-in all-access subscription's ID is `master` ("Built-in all-access subscription"),
  and it is `suspended` after lab-up. The `apis` stack suspends it with a PATCH of its state alone: a PUT may not carry
  its service-wide scope (400 on `scope`).
- Key refusals reach `on-error` with the reasons above (the order against inbound is not stated on Learn).
- The management-plane secret PUT succeeds on a vault with public access off, from a Microsoft-hosted agent.
- A secret-scoped role assignment lets the agent read its secret and no other.
- The Foundry connection's `api-key` custom header reaches the gateway from the managed agent inference plane.

## Alternatives considered

- **Entra identity only (as before):** one lock, and the owner asked for Citadel's product model. Rejected.
- **Keys as Container Apps secrets set by Terraform:** the key in state, and a new revision for every rotation.
  Rejected.
- **Writing the secret over the data plane from self-hosted agents in the VNet:** a build agent per network to run
  and patch, for one write per agent every 60 days. Rejected while the management plane can write it.
- **A Container Apps Key Vault reference:** fails the revision while the secret does not exist, and nothing on Learn
  covers private-only vaults. Rejected for now (see deviations).
- **One product for all agents:** one key would open the gateway for every agent's token; the binding would have
  nothing to bind. Rejected.

## Related

- aiplz-gateway-config: `modules/app-onboarding/gateway-key.tf`, `policies/app-fragment.xml.tftpl`,
  `policies/fragments/aiplz-errors.xml`, README "The agent file, field by field" (`key_generation`) and "How APIM
  behaves here".
- agent-staff-assistant: `agents/staff-assistant/staff_assistant/gateway.py`, `smoke/checks.py` (T3, T4, T14).
- Lab guide: pages 05, 06, 07, 08, 11, 12 ("Rotate a gateway key"), 13, 15, 16.
