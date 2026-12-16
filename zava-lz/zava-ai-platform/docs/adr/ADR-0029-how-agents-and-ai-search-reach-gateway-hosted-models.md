# ADR-0029: How agents and AI Search reach gateway-hosted models

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Resolves | OD-12 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0002: The AI gateway is the only path to models](ADR-0002-the-ai-gateway-is-the-only-path-to-models.md) |

## Context and problem statement

Foundry's "bring your own AI gateway" (APIM connection) for prompt agents became generally available in 2026; Microsoft treats such models as non-Microsoft products and leaves responsible-AI mitigations to the customer.

## Considered options

- **All via gateway** (chosen)
- **Local embeddings exception**
- **Local models where needed**

## Decision outcome

Chosen option: **All via gateway**.

- Foundry managed (prompt) agents: an APIM connection in the Foundry project to the gateway.
- Foundry Hosted Agents: call the gateway from code with their identity (key + token).
- AI Search: embeddings through the gateway's Azure OpenAI-compatible API, using a dedicated access
  contract for the Search service (key + Search managed-identity token with an audience override).
No landing zone deploys its own models.

### Consequences

- Good: Gateway-only holds without exceptions.
- Bad: Gateway safety (content safety, anonymisation) carries the responsible-AI duty for BYO-gateway models.
- Bad: Extra contract per Search service.
