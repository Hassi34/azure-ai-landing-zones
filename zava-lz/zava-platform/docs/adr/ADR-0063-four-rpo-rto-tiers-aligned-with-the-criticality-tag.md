# ADR-0063: Four RPO/RTO tiers aligned with the Criticality tag

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-20 (open decisions in docs/architecture.md) |

## Context and problem statement

Backup and DR tiers needed target values.

## Considered options

- **Four tiers** (chosen)
- **Two tiers**

## Decision outcome

Chosen option: **Four tiers**.

| Criticality | Scope | RPO | RTO |
|---|---|---|---|
| Tier0 | platform (identity, connectivity, management) | rebuilt from IaC | 4 h |
| Tier1 | prod PHI workload, AI gateway prod | 1 h | 4 h |
| Tier2 | agent portal, non-prod | 24 h | 24 h |
| Tier3 | sandbox | best effort | best effort |

Targets are designed; failover is not built in the lab.

### Consequences

- Good: Backup policies and the Criticality tag share one definition.
- Bad: Tier1 targets are not tested in the lab.
