# ADR-0062: Budget and alerts per subscription

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0078: Budget amounts per subscription](ADR-0078-budget-amounts-per-subscription.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-06 (open decisions in docs/architecture.md) |

## Context and problem statement

Budgets and cost alerts were not decided.

## Considered options

- **Per subscription** (chosen)
- **One overall alert**
- **None**

## Decision outcome

Chosen option: **Per subscription**.

Every subscription has a budget set in its tfvars (platform subscriptions in `platform-landing-zone`, others in `subscription-vending`) with alerts at 50/80/100% to Platform-Owners and FinOps-Readers, plus cost anomaly alerts.

### Consequences

- Good: Overspend is visible per layer.
- Bad: Budget amounts must be maintained as the design changes.

## Open follow-ups (not decided here)

- Resolved: Budget amount per subscription — OD-34. (OD-34 → [platform ADR-0078: Budget amounts per subscription](ADR-0078-budget-amounts-per-subscription.md))
