# ADR-0202: Canary runs governance only; management and connectivity are shared

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0014: Canary management group tree for the platform; dev and prod for workloads](ADR-0014-canary-management-group-tree-for-the-platform-dev-and-prod-f.md)<br>[platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md)<br>[platform ADR-0093: Identity has one environment; platform and vending have canary and prod](ADR-0093-identity-has-one-environment-platform-and-vending-have-canar.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |

## Context and problem statement

The canary tree tests policy and archetype changes. A second hub, firewall, resolver and workspace in `sub-canary` would double the largest lab costs, and vending already peers the canary spoke to the single hub.

## Considered options

- **Governance-only canary** — canary tree + policy; one hub and one workspace serve both trees
- **Full canary platform** — a second hub and workspace in sub-canary

## Decision outcome

Chosen option: **Governance-only canary**.

- `platform/governance` runs for `canary` (tree `zava-canary`) and `prod`.
- `platform/management` and `platform/connectivity` run for `prod` only (their `environment` variable rejects
  `canary`). Canary policies point at the shared workspace and private DNS zones.
- AVNM's scope covers `zava` and `zava-canary`, so the canary spoke takes a /22 from the non-prod pool.
- `sub-canary` is placed by vending, never by platform.

### Consequences

- Good: No duplicate firewall, resolver or workspace cost.
- Bad: Connectivity and management changes have no canary stage: they are reviewed in the plan and applied on `main`.
