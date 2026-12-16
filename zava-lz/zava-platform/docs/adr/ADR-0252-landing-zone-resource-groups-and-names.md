# ADR-0252: Landing-zone resource groups and names

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0020: CAF naming with a short suffix only where uniqueness requires](ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md)<br>[platform ADR-0058: Short codes for regions, workloads and subscriptions](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md)<br>[platform ADR-0080: Layers find each other by deterministic names and data lookups](ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md)<br>[platform ADR-0081: No environment suffix for single-purpose subscriptions](ADR-0081-no-environment-suffix-for-single-purpose-subscriptions.md) |

## Context and problem statement

Landing-zone stacks look up what vending creates by name (ADR-0080), and the gateway and the agent landing zone template disagreed on who creates the workload resource group.

## Considered options

- **Vending creates the workload resource group** (chosen)
- **Each landing zone creates its own**

## Decision outcome

Chosen option: **Vending creates the workload resource group**.

Names come from `modules/naming` (`<abbr>-<workload>[-<env>]-eus2-001`):

| Scope | Created by vending |
|---|---|
| Subscription | `rg-tfstate-<wl>[-<env>]-eus2-001` with `sttf<wl>[<env>]eus2<sfx>` and identities `id-<wl>-plan/apply-<env>-eus2-001`; `NetworkWatcherRG` when there is a spoke; budget `budget-<sub>`, anomaly alert `anomaly-<sub>` |
| Each environment | workload RG `rg-<wl>-<env>-eus2-001`; spoke RG `rg-<wl>-network-<env>-eus2-001` with `vnet-<wl>-<env>-eus2-001` and `rt-<wl>-<env>-eus2-001`; peerings `peer-to-<remote VNet>` |
| Azure DevOps | `sc-<wl>-<env>-plan/apply`, environment `<wl>-<env>`, variable group `vg-<wl>-<env>` |

A subscription with several environments (the portal) has no environment in its subscription-level names
(ADR-0081).

### Consequences

- Good: Every consumer can find its resource groups, spoke and route table without inputs; gateway and template agree.
- Bad: Landing zones deploy into a resource group they don't own; extra resource groups need subscription-scope rights (single-environment subscriptions have them).
