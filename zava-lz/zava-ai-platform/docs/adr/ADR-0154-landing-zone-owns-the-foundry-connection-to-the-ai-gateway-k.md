# ADR-0154: Landing zone owns the Foundry connection to the AI gateway; key as a write-only secret header

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0011: subscription key plus Entra JWT with app roles<br>ai-platform ADR-0029: how agents reach gateway-hosted models<br>gateway-config ADR-0001: onboarding by pull request |

## Context and problem statement

Prompt agents reach models through a Foundry 'bring your own AI gateway' connection (category `ApiManagement`, GA 2026). Every gateway call needs the access contract's key plus an Entra token with an app role. The forked gateway's access-contract module can also create this connection on a project.

## Considered options

- **Template creates it: project identity token + key in a companion secret-header connection** (chosen)
- **Template creates it: project identity token + key as a custom header**
- **Gateway access contract creates it on the landing zone's project**
- **Key-only connection**

## Decision outcome

Chosen option: **Template creates it: project identity token + key in a companion secret-header connection**.

- Project connection `ai-gateway` (per project, `accounts/projects/connections@2026-05-01`): category
  `ApiManagement`, `authType = ProjectManagedIdentity`, `audience` = identifier URI of `app-aigw-<env>`
  (the project identity holds `Model.Invoke`), target `<apim>/openai`, metadata `deploymentInPath`,
  `inferenceAPIVersion` and the access contract's static `models` list. Agents use `ai-gateway/<model>`.
- The key goes to a companion `CustomKeys` connection `ai-gateway-secret-headers`
  (`credentials.keys.header0`), referenced by `metadata.secretHeaders = {"api-key": {connection, key}}` —
  Microsoft foundry-samples `01-connections/apim-secret-headers`. The key is an **ephemeral** variable and
  only reaches AzAPI `sensitive_body` (write-only): never in plan or state. `ai_gateway_subscription_key_version`
  rewrites it after rotation.
- Fallback `key_delivery = "custom_header"`: the key is sent as the `api-key` custom header (the forked
  gateway's verified pattern); it is then readable from the connection by project readers.
- `authType ProjectManagedIdentity` is missing from every published schema, so this one resource disables
  AzAPI schema validation.
- Gateway-config access contracts for landing zones built from this template keep `foundry.enabled = false`,
  so each connection has one owner.

### Consequences

- Good: The workload owns its project configuration; key never stored; token + key per ai-platform ADR-0011.
- Bad: Secret headers may need a service-side flag (`admin_connected_secret_headers`) — if dev calls return 401, switch to `custom_header`. Microsoft Learn says connected-model inference leaves from the managed Agent Service plane, not the agent subnet: an internal-only APIM may be unreachable from Foundry; verify in dev. The key must be delivered to the workload pipeline as a secret variable.
