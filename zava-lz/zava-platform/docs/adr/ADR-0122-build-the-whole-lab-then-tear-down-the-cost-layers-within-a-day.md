# ADR-0122: Build the whole lab, then tear down the cost layers within a day; rebuild on demand

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (OD-50) |
| Related | [platform ADR-0005: Monthly cost envelope of $300–$1,000](ADR-0005-monthly-cost-envelope-of-300-1-000.md)<br>[platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md)<br>[platform ADR-0059: Lab toggles are enable_* variables applied by a lab on/off pipeline](ADR-0059-lab-toggles-are-enable-variables-applied-by-a-lab-on-off-pip.md)<br>[platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md)<br>[platform ADR-0220: Lab toggle defaults for connectivity](ADR-0220-lab-toggle-defaults-for-connectivity.md)<br>[platform ADR-0121: Platform and vending pipelines](ADR-0121-platform-and-vending-pipelines-and-the-grants-they-need.md) |

## Context and problem statement

With every component on, the lab costs about $575 a month in the hub (Firewall Basic $288, DNS resolver
inbound endpoint $180, zones and logs), about $300 for gateway dev, about $960 for gateway prod and about
$190 for each agent landing zone: about $2,200 a month in all, about $1,065 with only dev running. That is
above the per-subscription budgets and the $300–$1,000 envelope. The $200 trial credit on `sub-platform`
lasts about ten days of the hub.

## Considered options

- **Build everything, learn it, tear down the cost layers within a day, rebuild on demand** (chosen — the
  owner's choice)
- **Pay per session** — only foundations deployed; a lab pipeline builds hub, gateway dev and ska dev per session
- **Dev always on** — about $1,065 a month, budgets raised
- **Leaner dev always on** — no DNS resolver, no usage Logic App in dev; about $730 a month

## Decision outcome

Chosen option: **Build everything, then tear down within a day**. The owner accepts the trial credit
running out in about ten days.

- The code keeps its production-shaped defaults; nothing is redesigned for cost, and budgets stay as
  designed (they are alerts, and a one-day run stays far below them).
- Teardown removes the cost layers and keeps the free or near-free foundations, so a rebuild is quick and
  nothing that other layers look up by name disappears:

  | Layer | Teardown | Stays |
  |---|---|---|
  | Agent landing zones | destroyed | — |
  | AI gateway (all stacks, contracts first) | destroyed | — |
  | Hub (connectivity) | `enable_firewall`, `enable_dns_resolver`, `enable_bastion`, `enable_jumpbox` = false | hub VNet and subnets, private DNS zones, AMPLS, AVNM IP pools |
  | Management, governance, identity, vending, bootstrap | kept | all (about $40–60 a month, mostly zones and log ingestion) |

  The hub is switched off, not destroyed: vended spokes peer with it and vending reads the firewall and
  resolver addresses from its subnets, so destroying it would break vending's plans and leave peerings
  disconnected.
- Rebuilds reuse the same names: the gateway purges soft-deleted APIM and Foundry accounts on destroy
  (`purge_soft_delete_on_destroy = true` in both environments); Key Vaults keep purge protection and are
  recovered on rebuild; Log Analytics workspaces are recovered by name; the agent landing zone's provider
  defaults purge or recover the rest.
- The stage template takes `action: destroy` (a saved `-destroy` plan through the same approval gate and
  protected-delete guard), for the gateway and landing-zone pipelines to use.
- Order: [runbook-lab-lifecycle.md](../runbook-lab-lifecycle.md).

### Consequences

- Good: A full production-shaped estate to learn from, at roughly $35–75 a day while it runs.
- Good: Foundations stay, so a rebuild is the gateway and landing-zone pipelines plus two hub switches.
- Bad: Only `sub-platform` spends trial credit; the gateway, agent landing zone, portal and canary
  subscriptions bill the Customer Agreement directly from the first hour.
- Bad: When the credit is spent or the 30-day trial ends, Azure disables `sub-platform` (state, pipeline
  identities, agent pool, hub) until it is upgraded to pay-as-you-go.
- Bad: While the hub is off, spokes have no egress or private DNS, and drift runs flag the switched-off
  hub only if the switches weren't committed.
