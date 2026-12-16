# ADR-0020: One Foundry account per application landing zone

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0002: The AI gateway is the only path to models](ADR-0002-the-ai-gateway-is-the-only-path-to-models.md) |

## Context and problem statement

A Foundry account per application, or a shared account with a project per team.

## Considered options

- **One per app LZ** (chosen) — isolated RBAC, agent data and network; models via gateway
- **Shared account**

## Decision outcome

Chosen option: **One per app LZ**.

Each application landing zone has its own Foundry account and project(s), with Agent Service data in its own BYO stores. It holds no model deployments of its own (models come through the gateway).

### Consequences

- Good: Strong isolation of agent state and permissions.
- Bad: More Foundry accounts to govern.
