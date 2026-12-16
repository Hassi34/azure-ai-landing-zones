# ADR-0095: Managed DevOps Pool: Standard_D2ads_v5, up to 2 agents, no standby

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Pool size and cost.

## Considered options

- **D2 x max 2** (chosen)
- **D4 x max 4**
- **D2 x max 1**

## Decision outcome

Chosen option: **D2 x max 2**.

SKU `Standard_D2ads_v5`, maximum concurrency 2, standby (resource prediction) off, Azure Pipelines image `ubuntu-24.04`.

### Consequences

- Good: Pay only while jobs run.
- Bad: Cold start for each job.
