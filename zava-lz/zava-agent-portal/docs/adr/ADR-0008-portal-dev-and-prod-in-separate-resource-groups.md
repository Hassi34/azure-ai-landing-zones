# ADR-0008: Portal dev and prod in separate resource groups

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Resolves | OD-23 (open decisions in docs/architecture.md) |
| Amends | [portal ADR-0004: Portal in its own Online landing zone subscription](ADR-0004-portal-in-its-own-online-landing-zone-subscription.md) |

## Context and problem statement

Separation of the dev environment inside the single portal subscription.

## Considered options

- **Separate RGs** (chosen)
- **SWA preview environment**

## Decision outcome

Chosen option: **Separate RGs**.

The portal subscription has one resource group per environment, each with its own Static Web App and Container Apps backend; dev calls the dev gateway, prod the prod gateway.

### Consequences

- Good: Clean dev/prod separation matching the gateway.
- Bad: Two of everything in one subscription.

## Open follow-ups (not decided here)

- Resolved: Store for the portal's per-user conversation index — OD-38. (OD-38 → [portal ADR-0009: Cosmos DB serverless for the portal's conversation index](ADR-0009-cosmos-db-serverless-for-the-portal-s-conversation-index.md))
