# ADR-0103: Agent list from API Center filtered by the user's gateway app roles

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — agents |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0011: Portal discovers agents from the API Center catalogue](ADR-0011-portal-discovers-agents-from-the-api-center-catalogue.md)<br>[portal ADR-0005: Portal sign-in limited to a group; agents shown by app role](ADR-0005-portal-sign-in-limited-to-a-group-agents-shown-by-app-role.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles for every contract](../../../zava-ai-platform/docs/adr/ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md)<br>[ai-platform ADR-0014: Govern MCP tools and A2A agents through the gateway and API Center](../../../zava-ai-platform/docs/adr/ADR-0014-govern-mcp-tools-and-a2a-agents-through-the-gateway-and-api.md) |

## Context and problem statement

portal ADR-0011 reads agents from API Center and ADR-0005 shows each user only the agents their app roles
allow; the metadata and the role source were open. The portal app (`app-portal-<env>`) defines no app roles;
the roles that decide agent access (`Agent.Invoke`, assigned per user by identity/assignments) are on the
gateway app `app-aigw-<env>`.

## Considered options

- **Roles from the on-behalf-of token for the gateway; `requiredRoles` metadata on each agent API** (chosen)
- **New per-agent app roles on `app-portal-<env>`**
- **Microsoft Graph lookups of the user's app role assignments**

## Decision outcome

Chosen option: **Roles from the on-behalf-of token for the gateway; `requiredRoles` metadata on each agent API**.

- The backend lists APIs of kind `a2a` (configurable, `PORTAL_AGENT_API_KINDS`) in the environment's API
  Center through Azure Resource Manager (API version 2024-03-01, workspace `default`) with its managed identity
  (Reader on the API Center, granted on the gateway side), caching the catalogue for 5 minutes.
- An agent's endpoint is its active deployment's `server.runtimeUri`, **accepted only on the gateway's own host**
  (scheme, host and port equal to `PORTAL_GATEWAY_BASE_URL`), so a catalogue entry can never send the user's
  token or the contract key elsewhere.
- Custom property `requiredRoles` (array) lists the gateway app roles that may see the agent; missing or empty
  means `Agent.Invoke`. `Visibility: false` (the gateway's metadata schema) hides it.
- The user's roles are the `roles` claim of the on-behalf-of token Entra just issued for the gateway. Microsoft
  recommends treating other audiences' tokens as opaque; the portal reads only this claim, only to decide what
  to show, and the gateway enforces the roles itself on every call.

### Consequences

- Good: A new agent appears when it is registered in API Center; a per-agent role needs only a gateway app role.
- Good: The list matches exactly what the gateway would allow.
- Bad: Needs a `requiredRoles` metadata schema in the gateway's API Center (hand-over).
- Bad: Reading a claim of a token meant for the gateway couples the portal to Entra's token format (v2, `roles`).
