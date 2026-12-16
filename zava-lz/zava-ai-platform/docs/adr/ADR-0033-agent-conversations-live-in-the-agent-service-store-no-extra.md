# ADR-0033: Agent conversations live in the Agent Service store; no extra conversation Cosmos DB

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Resolves | OD-24 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0018: Default components of the agent landing zone template](ADR-0018-default-components-of-the-agent-landing-zone-template.md) |

## Context and problem statement

Agent Service standard setup already stores conversations in its BYO Cosmos DB.

## Considered options

- **Rely on Agent Service store** (chosen)
- **Same account, separate DB**
- **Separate account**

## Decision outcome

Chosen option: **Rely on Agent Service store**.

The template drops the separate conversation-history Cosmos DB. Agent conversations live in the Agent Service store; the agent portal keeps its own small per-user conversation index.

### Consequences

- Good: One Cosmos DB account per landing zone.
- Bad: The portal needs its own store for the cross-agent conversation list.
