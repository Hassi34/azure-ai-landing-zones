# ADR-0257: Subnet baseline: one NSG per subnet, the vended route table, no default outbound access

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — modules |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md)<br>[platform ADR-0055: Vending creates the spoke VNet, peering and route table](ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md)<br>[platform ADR-0082: Standard subnet sizes inside the /22 spokes](ADR-0082-standard-subnet-sizes-inside-the-22-spokes.md)<br>[platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md) |

## Context and problem statement

Landing-zone templates add subnets to vended spokes (ADR-0055); ALZ policy denies subnets without an NSG and egress must go through the hub firewall.

## Considered options

- **AVM NSG + AVM subnet, one NSG per subnet** (chosen)
- **Shared NSG per VNet**
- **Raw resources**

## Decision outcome

Chosen option: **AVM NSG + AVM subnet, one NSG per subnet**.

`modules/subnet-baseline` wraps `avm-res-network-networksecuritygroup` 0.6.0 and the subnet submodule of
`avm-res-network-virtualnetwork` 0.23.0 (both AzAPI): the subnet is created with its own NSG (name mirrors
the subnet, `snet-` → `nsg-`; optional rules), an optional route table association (normally the vended
`rt-…`), optional delegation and service endpoints, private endpoint network policies `Enabled` and default
outbound access off. The NSG goes into the VNet's resource group unless another is given (e.g. the
workload resource group).

### Consequences

- Good: Policy-compliant subnets in one call; NSG rules per subnet; egress forced to the firewall.
- Bad: More NSGs to manage; flow logs are left to platform policy.
