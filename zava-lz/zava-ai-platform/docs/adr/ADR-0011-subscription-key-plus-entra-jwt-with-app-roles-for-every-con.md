# ADR-0011: Subscription key plus Entra JWT with app roles for every contract

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0051: Entra groups and app registrations in a separate identity stack](../../../zava-platform/docs/adr/ADR-0051-entra-groups-and-app-registrations-in-a-separate-identity-st.md)<br>[ai-platform ADR-0014: Govern MCP tools and A2A agents through the gateway and API Center](ADR-0014-govern-mcp-tools-and-a2a-agents-through-the-gateway-and-api.md) |

## Context and problem statement

The subscription key identifies the access contract; an Entra token can be required in addition.

## Considered options

- **Key + Entra JWT always** (chosen) — every contract requires a token with app roles
- **JWT in prod only**
- **Key only**

## Decision outcome

Chosen option: **Key + Entra JWT always**.

Every product requires both the subscription key and an Entra token for the gateway app registration, carrying the needed app role (`Model.Invoke`, `MCP.Invoke`, `Agent.Invoke`). Roles are assigned directly to the calling service principals or managed identities.

### Consequences

- Good: Caller identity is known and auditable; keys alone are useless.
- Bad: Every client (including Foundry connections) must obtain tokens.
