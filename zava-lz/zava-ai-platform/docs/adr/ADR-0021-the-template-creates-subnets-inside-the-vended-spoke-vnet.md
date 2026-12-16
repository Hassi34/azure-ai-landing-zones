# ADR-0021: The template creates subnets inside the vended spoke VNet

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0055: Vending creates the spoke VNet, peering and route table](../../../zava-platform/docs/adr/ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md) |

## Context and problem statement

Vending creates the VNet, peering and route table.

## Considered options

- **Subnets only** (chosen) — template adds subnets to the vended VNet
- **Own VNet**

## Decision outcome

Chosen option: **Subnets only**.

The template takes the vended VNet ID and creates its subnets (Agent Service injection subnet, private endpoints, optional Container Apps) with NSGs and the vended route table.

### Consequences

- Good: Network ownership stays with the platform.
- Bad: Apply identity needs Network Contributor on the spoke VNet.
