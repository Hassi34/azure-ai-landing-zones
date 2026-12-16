# ADR-0014: Govern MCP tools and A2A agents through the gateway and API Center

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0011: Subscription key plus Entra JWT with app roles for every contract](ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md)<br>[portal ADR-0006: Portal calls agents through the AI gateway with the user's token](../../../zava-agent-portal/docs/adr/ADR-0006-portal-calls-agents-through-the-ai-gateway-with-the-user-s-t.md) |

## Context and problem statement

Tools and agents can connect directly inside landing zones or be published through APIM.

## Considered options

- **Yes, gateway + API Center** (chosen)
- **Models only**

## Decision outcome

Chosen option: **Yes, gateway + API Center**.

MCP servers and agent-to-agent APIs are published through APIM and registered in Azure API Center. Contracts grant them with call limits; callers need `MCP.Invoke` / `Agent.Invoke`.

### Consequences

- Good: One governed catalogue of models, tools and agents.
- Bad: Every tool or agent must be onboarded to APIM before use.
