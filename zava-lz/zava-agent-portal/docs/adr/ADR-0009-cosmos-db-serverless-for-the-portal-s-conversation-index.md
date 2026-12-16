# ADR-0009: Cosmos DB serverless for the portal's conversation index

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Resolves | OD-38 (open decisions in docs/architecture.md) |

## Context and problem statement

The portal keeps a per-user index of agent conversations.

## Considered options

- **Cosmos DB serverless** (chosen)
- **Table Storage**
- **PostgreSQL Flexible**

## Decision outcome

Chosen option: **Cosmos DB serverless**.

Each portal environment has a Cosmos DB (NoSQL, serverless) account with local auth disabled and a private endpoint in its spoke.

### Consequences

- Good: Near-zero cost at lab volume; Entra-only access.
- Bad: One more data store holding user activity metadata.
