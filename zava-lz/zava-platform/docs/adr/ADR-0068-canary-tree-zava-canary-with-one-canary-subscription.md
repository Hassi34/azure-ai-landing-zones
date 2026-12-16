# ADR-0068: Canary tree zava-canary with one canary subscription

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-04 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0014: Canary management group tree for the platform; dev and prod for workloads](ADR-0014-canary-management-group-tree-for-the-platform-dev-and-prod-f.md)<br>[platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md) |

## Context and problem statement

A canary tree without subscriptions only tests that assignments deploy.

## Considered options

- **Tree + 1 canary sub** (chosen)
- **Tree only**
- **Borrow dev subs**

## Decision outcome

Chosen option: **Tree + 1 canary sub**.

A mirror hierarchy under `zava-canary` (same names with a `-canary` suffix) holds one extra pay-as-you-go subscription for test deployments. Zava therefore has **10** subscriptions.

### Consequences

- Good: Policy effects are tested against real resources.
- Bad: One more subscription to create and adopt.
