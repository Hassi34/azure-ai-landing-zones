# ADR-0067: AVNM in Connectivity with platform, non-prod and prod IP pools

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0096: DevOps spoke uses static 10.100.4.0/22](ADR-0096-devops-spoke-uses-static-10-100-4-0-22.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-01 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md) |

## Context and problem statement

The address plan needed concrete pools and an owner for Azure Virtual Network Manager.

## Considered options

- **Platform / non-prod / prod pools** (chosen)
- **AVNM in Connectivity** (chosen) — scoped to the zava management group
- **Pool per management group**
- **Fixed table**
- **AVNM in Management**

## Decision outcome

Chosen option: **Platform / non-prod / prod pools + AVNM in Connectivity**.

AVNM lives in the Connectivity subscription, scoped to `zava`, owned by Network-Ops.

| Pool (East US 2) | Range | Contents |
|---|---|---|
| platform | 10.100.0.0/20 | hub /22, DevOps spoke, spare |
| non-prod | 10.100.64.0/18 | dev spokes (/22 each) |
| prod | 10.100.128.0/18 | prod spokes (/22 each) |
| reserved | rest of 10.100.0.0/16 | |

Vending takes the next free /22 from the pool matching the environment. Central US gets the same layout
in 10.101.0.0/16 when deployed.

### Consequences

- Good: Environment is visible from the address; no manual IP bookkeeping.
- Bad: Exact /22 of a spoke is known only after allocation.
