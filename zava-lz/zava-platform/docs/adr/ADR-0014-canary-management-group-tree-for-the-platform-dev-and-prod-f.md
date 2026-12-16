# ADR-0014: Canary management group tree for the platform; dev and prod for workloads

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md)<br>[platform ADR-0093: Identity has one environment; platform and vending have canary and prod](ADR-0093-identity-has-one-environment-platform-and-vending-have-canar.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md) |

## Context and problem statement

Platform changes, especially policy, are risky and global. AI gateway and application layers need
environment separation.

## Considered options

- **Canary + dev/prod** (chosen) — production MG tree plus a small canary MG tree; gateway and apps get dev + prod
- **Full dev/test/prod** — test environment as well
- **Single platform, dev/prod** — no canary tree

## Decision outcome

Chosen option: **Canary + dev/prod**.

- Platform: one production management group hierarchy, plus a small canary hierarchy used to test
  policy and archetype changes before they reach production.
- AI gateway, agent workloads: `dev` and `prod`.

### Consequences

- Good: Policy changes are tested before reaching production management groups.
- Bad: The canary tree must be kept structurally in sync with production.

## Open follow-ups (not decided here)

- Resolved: Canary tree names and whether it gets any subscription (only 9 subscriptions are planned) — OD-04. (OD-04 → [platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md))
