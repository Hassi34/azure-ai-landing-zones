# ADR-0055: Vending creates the spoke VNet, peering and route table

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — vending |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md)<br>[ai-platform ADR-0021: The template creates subnets inside the vended spoke VNet](../../../zava-ai-platform/docs/adr/ADR-0021-the-template-creates-subnets-inside-the-vended-spoke-vnet.md) |

## Context and problem statement

Either vending or the landing zone template creates the spoke VNet.

## Considered options

- **Vending creates VNet** (chosen) — VNet from IPAM + hub peering + route table to the firewall; template adds subnets
- **Template creates VNet**

## Decision outcome

Chosen option: **Vending creates VNet**.

For each landing zone, vending creates the spoke VNet from the AVNM IPAM pool, peers it to the hub, and creates the route table (0.0.0.0/0 → hub firewall) with hub DNS servers. Landing-zone templates create only subnets inside it.

### Consequences

- Good: Workloads can't change peering, address space or DNS.
- Bad: Workload apply identities need Network Contributor on their spoke VNet to add subnets.

## Open follow-ups (not decided here)

- Resolved: Confirm the AI gateway also uses a vended spoke (gateway `alz_spoke` mode) — OD-09. (OD-09 → [platform ADR-0077: The AI gateway gets a vended spoke](ADR-0077-the-ai-gateway-gets-a-vended-spoke.md))
