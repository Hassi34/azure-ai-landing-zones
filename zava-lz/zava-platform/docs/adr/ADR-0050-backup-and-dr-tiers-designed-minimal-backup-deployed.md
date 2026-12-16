# ADR-0050: Backup and DR tiers designed, minimal backup deployed

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0022: East US 2 primary, Central US for DR (designed now, deployed later)](ADR-0022-east-us-2-primary-central-us-for-dr-designed-now-deployed-la.md) |

## Context and problem statement

RPO/RTO targets and backup policies vs the lab budget.

## Considered options

- **Design tiers, minimal backup** (chosen) — RPO/RTO per tier and backup policies as code; no failover built
- **Build DR for gateway**
- **Skip**

## Decision outcome

Chosen option: **Design tiers, minimal backup**.

RPO/RTO tiers are defined (aligned with the `Criticality` tag) and backup policies exist as code. Cross-region failover is designed but not built in the lab.

### Consequences

- Good: DR design is ready for the hospital.
- Bad: Failover is never tested in the lab.

## Open follow-ups (not decided here)

- Resolved: Tier targets (RPO/RTO values) per Criticality tier — OD-20. (OD-20 → [platform ADR-0063: Four RPO/RTO tiers aligned with the Criticality tag](ADR-0063-four-rpo-rto-tiers-aligned-with-the-criticality-tag.md))
