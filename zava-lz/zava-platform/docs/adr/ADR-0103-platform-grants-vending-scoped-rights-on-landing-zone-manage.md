# ADR-0103: Platform grants vending scoped rights on landing-zone management groups

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-48 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0097: Platform identities get custom roles at the Tenant Root Group](ADR-0097-platform-identities-get-custom-roles-at-the-tenant-root-grou.md) |

## Context and problem statement

Vending places new subscriptions into landing-zone management groups, builds spokes (peering to the hub,
a range from the AVNM IP pool), creates state accounts and identities, and assigns roles inside those
subscriptions. The management groups don't exist when bootstrap runs.

## Considered options

- **Platform grants, scoped** (chosen)
- **Bootstrap, at tenant root**
- **Per subscription by hand**

## Decision outcome

Chosen option: **Platform grants, scoped**.

Once the platform layer has created the management groups, it grants (per environment):
- vending prod apply: a custom landing-zone owner role on `zava-landingzones` and
  `zava-ai-platform`; vending canary apply: the same on the canary tree;
- peering rights on the hub VNet (both directions) and use of the AVNM IP pools.
Vending gets nothing at the Tenant Root Group and nothing on platform subscriptions. Bootstrap stays as is.

### Consequences

- Good: Vending can't touch platform subscriptions or the tenant root.
- Bad: Vending can only run after the platform layer has applied once.
