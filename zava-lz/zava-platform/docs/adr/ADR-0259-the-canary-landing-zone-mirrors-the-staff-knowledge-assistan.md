# ADR-0259: The canary landing zone mirrors the staff knowledge assistant

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0014: Canary management group tree for the platform; dev and prod for workloads](ADR-0014-canary-management-group-tree-for-the-platform-dev-and-prod-f.md)<br>[platform ADR-0068: Canary tree zava-canary with one canary subscription](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md)<br>[platform ADR-0093: Identity has one environment; platform and vending have canary and prod](ADR-0093-identity-has-one-environment-platform-and-vending-have-canar.md) |

## Context and problem statement

Vending has a canary environment (ADR-0093) and the canary tree has one subscription (ADR-0068); it needed a shape and names.

## Considered options

- **Mirror of ska in Corp-PHI canary** (chosen)
- **Generic `canary` workload** — names like `id-canary-plan-canary-eus2-001`
- **No spoke**

## Decision outcome

Chosen option: **Mirror of ska in Corp-PHI canary**.

`environments/canary/landing-zones/canary.yaml` vends `sub-canary` with workload `ska`, environment
`canary`, management group `zava-corp-phi-canary`, a /22 from the non-prod pool peered to the one hub,
budget $50, Owner Platform-Owners, cost centre platform, `DataClassification = PHI` (the corp-phi rule).
Names: `vnet-ska-canary-eus2-001`, `sc-ska-canary-plan/apply`, `vg-ska-canary`. Vending canary owns the
subscription's placement; platform never places it. Every vending change is applied here first, and the
agent landing zone template's release test can deploy into it.

### Consequences

- Good: Exercises the strictest archetype and every vending feature before prod; names read naturally.
- Bad: The canary subscription isn't tied to one repository; tests must clean up to stay within $50.
