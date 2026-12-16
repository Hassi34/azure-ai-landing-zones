# ADR-0022: East US 2 primary, Central US for DR (designed now, deployed later)

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md)<br>[platform ADR-0003: Mimic a US hospital under HIPAA / HITRUST](ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md) |

## Context and problem statement

US residency is required. Region choice also decides AI model and Foundry feature availability; Agent
Service network injection needs the VNet in the same region as the Foundry account.

## Considered options

- **East US 2 + Central US** (chosen) — broad AI availability, availability zones; Azure region pair
- **East US + West US**
- **West US 3 + East US 2**
- **Central US + East US 2**

## Decision outcome

Chosen option: **East US 2 + Central US**.

East US 2 is the primary region for every layer. Central US is the DR region: the IP plan, DNS and
code support it now; its hub and any DR resources are deployed later (off in the lab profile).

### Consequences

- Good: Best model availability in the US; second region costs nothing until deployed.
- Bad: No real DR in the lab until Central US is deployed.
