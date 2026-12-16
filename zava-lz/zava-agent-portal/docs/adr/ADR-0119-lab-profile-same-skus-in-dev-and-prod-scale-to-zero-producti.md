# ADR-0119: Lab profile: same SKUs in dev and prod, scale to zero, production changes documented

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — cost |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0122: Build the whole lab, then tear down the cost layers within a day; rebuild on demand](../../../zava-platform/docs/adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md)<br>[portal ADR-0003: Public portal through Static Web Apps with Entra sign-in](ADR-0003-public-portal-through-static-web-apps-with-entra-sign-in.md)<br>[portal ADR-0004: Portal in its own Online landing zone subscription](ADR-0004-portal-in-its-own-online-landing-zone-subscription.md)<br>[portal ADR-0008: Portal dev and prod in separate resource groups](ADR-0008-portal-dev-and-prod-in-separate-resource-groups.md) |

## Context and problem statement

The portal subscription has a $50/month budget for both environments, and the lab is built and torn down within
a day (platform ADR-0122).

## Considered options

- **Identical cheap SKUs in both environments; prod differs only in max replicas** (chosen)
- **Production-grade prod (warm replica, Premium registry, Front Door)**

## Decision outcome

Chosen option: **Identical cheap SKUs in both environments; prod differs only in max replicas**.

- Both environments: Static Web Apps Standard (~$9/month, needed for the linked backend), Container Apps
  Consumption scaled to zero, Cosmos DB serverless, ACR Basic (~$5), one private endpoint (~$7.30), Application
  Insights with a 0.5 GB daily cap. Left running, both environments together cost roughly $45–50/month
  (≈ $1.60/day) before usage; teardown removes all of it.
- prod: `max_replicas = 3`; everything else as dev.
- Production design (not built): Front Door Premium + WAF with Private Link origins (portal ADR-0003), a warm
  replica (`min_replicas = 1`), Premium registry with private endpoint, zone redundancy, continuous backup.

### Consequences

- Good: Fits the budget; dev proves exactly what prod runs.
- Bad: The lab doesn't show production availability or edge protection.
