# ADR-0105: Contract key read at run time from the gateway Key Vault

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0006: Portal calls agents through the AI gateway with the user's token](ADR-0006-portal-calls-agents-through-the-ai-gateway-with-the-user-s-t.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles for every contract](../../../zava-ai-platform/docs/adr/ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md) |

## Context and problem statement

Every gateway call needs the contract's subscription key next to the Entra token (ai-platform ADR-0011). The
gateway's access-contracts stack writes the `portal-backend` contract's key into the gateway Key Vault
(`PORTAL-AGENT-KEY`). The staff knowledge assistant copies its key through a secret pipeline variable.

## Considered options

- **Backend reads the secret from the gateway Key Vault with its managed identity** (chosen)
- **Secret pipeline variable → Terraform → container app secret**
- **Container Apps Key Vault reference**

## Decision outcome

Chosen option: **Backend reads the secret from the gateway Key Vault with its managed identity**.

- The backend reads `PORTAL_GATEWAY_KEY_SECRET_NAME` from `PORTAL_GATEWAY_KEY_VAULT_URL` (found by name:
  `kv-aigw-<env>-eus2-<sfx>`) with azure-keyvault-secrets, keeps it for 10 minutes, and drops it after a
  gateway 401 so a rotated key is read again.
- The gateway grants *Key Vault Secrets User* to the backend identity (hand-over); the vault's private endpoint is
  reached through the hub firewall (hand-over: firewall rule).
- `PORTAL_GATEWAY_SUBSCRIPTION_KEY` exists for tests and local runs only.

### Consequences

- Good: The key is never in Terraform state, pipeline variables or container settings.
- Good: Rotation needs no deployment.
- Bad: The gateway's `secret_reader_principal_ids` grants the role on the whole vault (every contract's key); a per-secret role assignment would be tighter.
- Bad: A Key Vault outage stops new keys being read (the cached key keeps working for 10 minutes).
