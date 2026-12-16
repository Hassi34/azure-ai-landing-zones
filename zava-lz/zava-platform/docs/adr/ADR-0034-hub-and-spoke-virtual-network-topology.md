# ADR-0034: Hub-and-spoke virtual network topology

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md)<br>[platform ADR-0036: Azure Firewall Basic in the lab, Premium in production](ADR-0036-azure-firewall-basic-in-the-lab-premium-in-production.md)<br>[platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md) |

## Context and problem statement

Hub-and-spoke VNets or Virtual WAN. Both AI reference repos assume a hub firewall IP and UDRs.

## Considered options

- **Hub-and-spoke VNet** (chosen) — hub with firewall, DNS resolver, gateways; peered spokes with UDR to firewall
- **Virtual WAN**

## Decision outcome

Chosen option: **Hub-and-spoke VNet**.

Connectivity uses a hub VNet per region (`avm-ptn-alz-connectivity-hub-and-spoke-vnet`); landing zones are peered spokes.

### Consequences

- Good: Full control and visibility; matches the AI reference repos.
- Bad: We own routing and peering at scale.
