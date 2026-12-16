# ADR-0214: AVNM for IP address management only

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md)<br>[platform ADR-0067: AVNM in Connectivity with platform, non-prod and prod IP pools](ADR-0067-avnm-in-connectivity-with-platform-non-prod-and-prod-ip-pool.md)<br>[platform ADR-0096: DevOps spoke uses static 10.100.4.0/22](ADR-0096-devops-spoke-uses-static-10-100-4-0-22.md) |

## Context and problem statement

AVNM is used for IPAM pools; connectivity, security admin and routing configurations are not used (platform ADR-0035).

## Considered options

- **IPAM only**, root pool per region with child pools
- **Flat pools**

## Decision outcome

Chosen option: **IPAM only**.

`vnm-hub-eus2-001` with scope `zava` + `zava-canary`; root pool `ipam-eus2` 10.100.0.0/16 with
children `ipam-platform-eus2` 10.100.0.0/20 (static reservations: hub 10.100.0.0/22, DevOps spoke
10.100.4.0/22), `ipam-nonprod-eus2` 10.100.64.0/18, `ipam-prod-eus2` 10.100.128.0/18. AVNM needs
`Microsoft.Network` registered at each scope management group: `register_network_provider_on_management_groups`
does it when the identity has `Microsoft.Network/register/action` there; otherwise an owner runs
`az provider register --namespace Microsoft.Network -m <mg>` once.

### Consequences

- Good: Central US gets its own root pool later (10.101.0.0/16).
- Bad: A one-time provider registration outside the pipeline's current rights.
