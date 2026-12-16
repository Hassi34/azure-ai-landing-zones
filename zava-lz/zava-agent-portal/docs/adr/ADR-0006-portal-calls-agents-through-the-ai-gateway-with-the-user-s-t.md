# ADR-0006: Portal calls agents through the AI gateway with the user's token

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0014: Govern MCP tools and A2A agents through the gateway and API Center](../../../zava-ai-platform/docs/adr/ADR-0014-govern-mcp-tools-and-a2a-agents-through-the-gateway-and-api.md)<br>[ai-platform ADR-0022: User delegation (OBO) for PHI; managed identity for non-sensitive data](../../../zava-ai-platform/docs/adr/ADR-0022-user-delegation-obo-for-phi-managed-identity-for-non-sensiti.md) |

## Context and problem statement

The portal can call agents directly in Foundry or through the gateway.

## Considered options

- **Through the AI gateway** (chosen) — agents published as A2A/APIs in APIM; user's Entra token (OBO)
- **Directly to Foundry**

## Decision outcome

Chosen option: **Through the AI gateway**.

The portal backend calls agents via APIM (agents published as A2A/agent APIs), using an on-behalf-of token for the signed-in user so agents can apply user-level data trimming.

### Consequences

- Good: One governed, logged path; user identity flows end to end.
- Bad: Every agent must be published in APIM before the portal can use it.
