# ADR-0081: No environment suffix for single-purpose subscriptions

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-47 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0058: Short codes for regions, workloads and subscriptions](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md) |

## Context and problem statement

`sub-<workload>-<env>` didn't cover subscriptions that don't belong to one environment.

## Considered options

- **No env suffix** (chosen)
- **Pseudo-env suffix**

## Decision outcome

Chosen option: **No env suffix**.

`sub-mgmt`, `sub-hub`, `sub-identity`, `sub-security`, `sub-portal`, `sub-canary`. Environment-specific subscriptions keep `sub-<workload>-<env>` (`sub-aigw-dev`, `sub-ska-prod`, …).

### Consequences

- Good: Names say what the subscription is without a misleading environment.
- Bad: Two naming shapes for subscriptions.
