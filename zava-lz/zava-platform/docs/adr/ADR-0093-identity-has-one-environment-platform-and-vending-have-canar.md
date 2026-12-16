# ADR-0093: Identity has one environment; platform and vending have canary and prod

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0014: Canary management group tree for the platform; dev and prod for workloads](ADR-0014-canary-management-group-tree-for-the-platform-dev-and-prod-f.md) |

## Context and problem statement

Each environment means a state container, plan/apply identities and an Azure DevOps environment.

## Considered options

- **Identity prod; platform+vending canary+prod** (chosen)
- **All three canary + prod**
- **Prod only everywhere**

## Decision outcome

Chosen option: **Identity prod; platform+vending canary+prod**.

identity: `prod`. platform: `canary`, `prod`. vending: `canary`, `prod`.

### Consequences

- Good: Matches what can actually be separated (Entra is tenant-wide).
- Bad: Identity changes have no canary stage.
