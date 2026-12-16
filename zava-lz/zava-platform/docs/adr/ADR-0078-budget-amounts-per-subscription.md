# ADR-0078: Budget amounts per subscription

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-34 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0062: Budget and alerts per subscription](ADR-0062-budget-and-alerts-per-subscription.md) |

## Context and problem statement

Budgets with 50/80/100% alerts were decided without amounts; the lab envelope is $300–$1,000.

## Considered options

- **Weighted** (chosen)
- **Flat $100 each**
- **Tripwires + total**

## Decision outcome

Chosen option: **Weighted**.

| Subscription | Monthly budget |
|---|---|
| sub-hub (Connectivity) | $300 |
| sub-mgmt (Management) | $100 |
| sub-aigw-dev | $100 |
| sub-aigw-prod | $200 |
| sub-ska-dev | $75 |
| sub-ska-prod | $75 |
| sub-portal | $50 |
| sub-canary | $50 |
| sub-identity | $10 |
| sub-security | $10 |
| **Total** | **~$970** |

### Consequences

- Good: Alerts fire where cost actually lands (firewall, APIM).
- Bad: Amounts need revisiting when components are toggled on for long periods.
