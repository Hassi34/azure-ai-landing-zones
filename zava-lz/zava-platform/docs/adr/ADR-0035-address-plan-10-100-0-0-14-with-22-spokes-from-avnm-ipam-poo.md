# ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0067: AVNM in Connectivity with platform, non-prod and prod IP pools](ADR-0067-avnm-in-connectivity-with-platform-non-prod-and-prod-ip-pool.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0034: Hub-and-spoke virtual network topology](ADR-0034-hub-and-spoke-virtual-network-topology.md)<br>[platform ADR-0055: Vending creates the spoke VNet, peering and route table](ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md) |

## Context and problem statement

Both AI reference repos default to overlapping ranges; an authoritative plan is required.

## Considered options

- **10.100.0.0/14** (chosen) — East US 2 = 10.100.0.0/16, Central US = 10.101.0.0/16, 10.102–103 reserved
- **Standard sizes: hub /22, gateway /22, agent /22** (chosen)
- **AVNM IPAM pools only** (chosen) — no security admin rules
- **10.0.0.0/12 or 172.16.0.0/12**

## Decision outcome

Chosen option: **10.100.0.0/14 + Standard sizes: hub /22, gateway /22, agent /22 + AVNM IPAM pools only**.

| Block | Use |
|---|---|
| 10.100.0.0/14 | Zava Azure supernet |
| 10.100.0.0/16 | East US 2 |
| 10.101.0.0/16 | Central US (DR, deployed later) |
| 10.102.0.0/15 | reserved |

Within a region: hub /22, AI gateway spoke /22, agent landing zone spoke /22. Spoke ranges are
allocated from Azure Virtual Network Manager IPAM pools; AVNM security admin rules are not used.

### Consequences

- Good: No overlaps; room for many spokes per region.
- Bad: AVNM adds a resource and IPAM pool hierarchy to manage.

## Open follow-ups (not decided here)

- Resolved: Exact allocation of each /22 (hub, gateway dev/prod, app dev/prod, portal, build-agent subnet) and where AVNM lives — OD-01, OD-02. (OD-01 → [platform ADR-0067: AVNM in Connectivity with platform, non-prod and prod IP pools](ADR-0067-avnm-in-connectivity-with-platform-non-prod-and-prod-ip-pool.md); OD-02 → [platform ADR-0066: Shared DevOps spoke and agent pool in the Management subscription](ADR-0066-shared-devops-spoke-and-agent-pool-in-the-management-subscri.md))
