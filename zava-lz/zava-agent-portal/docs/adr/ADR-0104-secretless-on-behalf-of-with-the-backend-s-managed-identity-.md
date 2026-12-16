# ADR-0104: Secretless on-behalf-of with the backend's managed identity as federated credential

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0006: Portal calls agents through the AI gateway with the user's token](ADR-0006-portal-calls-agents-through-the-ai-gateway-with-the-user-s-t.md)<br>[platform ADR-0109: One agent portal app registration per environment, secretless backend](../../../zava-platform/docs/adr/ADR-0109-one-agent-portal-app-registration-per-environment-secretless.md)<br>[ai-platform ADR-0022: User delegation (OBO) for PHI; managed identity for non-sensitive data](../../../zava-ai-platform/docs/adr/ADR-0022-user-delegation-obo-for-phi-managed-identity-for-non-sensiti.md) |

## Context and problem statement

The backend exchanges the user's token for a gateway token (on-behalf-of), which needs a confidential client.
`zava-platform/identity` already trusts a managed identity of the backend as a federated credential of
`app-portal-<env>` (platform ADR-0109); the backend has to present it.

## Considered options

- **User-assigned identity; MSAL client assertion = its token for `api://AzureADTokenExchange`** (chosen)
- **Client secret in Key Vault**
- **Certificate**

## Decision outcome

Chosen option: **User-assigned identity; MSAL client assertion = its token for `api://AzureADTokenExchange`**.

- Terraform creates `id-portal-backend-<env>-eus2-001` (user-assigned, survives image deployments) and
  attaches it to the container app (`AZURE_CLIENT_ID`).
- `msal.ConfidentialClientApplication(client_id=app-portal-<env>, client_credential={"client_assertion":
  callable})`; the callable returns the identity's token for `api://AzureADTokenExchange` (azure-identity caches
  it). The application object is created on first use and kept for the process, so its cache holds OBO tokens.
- The same identity pulls the image, reads Cosmos DB, sends telemetry, reads API Center and the contract key.
- The identity layer needs its principal ID in `portal_backend_identities` (hand-over).

### Consequences

- Good: No secret anywhere: nothing to rotate or leak.
- Good: One identity to audit.
- Bad: The federated credential can only be added after the first infrastructure apply (principal ID known then).
- Bad: One identity holds all the backend's rights; a second identity per concern would be stricter.
