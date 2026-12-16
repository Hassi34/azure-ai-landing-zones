# ADR-0152: Agent landing zone subnets inside the vended /22 via subnet-baseline

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | platform ADR-0082: standard subnet sizes<br>platform ADR-0088: shared subnet-baseline module<br>ai-platform ADR-0021: template creates subnets in the vended spoke |

## Context and problem statement

The template adds its subnets to the vended spoke (ai-platform ADR-0021). `zava-platform/modules/subnet-baseline` (subnet + own NSG + route table association, AVM-based) became available while the template was written.

## Considered options

- **subnet-baseline module, layout computed from the VNet address space** (chosen)
- **Own subnet and NSG resources in the template**
- **Address prefixes always passed in**

## Decision outcome

Chosen option: **subnet-baseline module, layout computed from the VNet address space**.

The template reads the spoke's first address prefix and carves the platform ADR-0082 layout from a /22
`x.y.z.0/22`:

| Subnet | Range | Delegation | Created |
|---|---|---|---|
| `snet-<wl>-<env>-eus2-001-agent` | z.0/24 | Microsoft.App/environments (Agent Service network injection) | always |
| `snet-…-aca` | z+1.0/24 | Microsoft.App/environments | Container Apps on (range reserved otherwise) |
| `snet-…-pe` | z+2.0/25 | — | always |
| `snet-…-acr` | z+2.128/27 | — | ACR Tasks pool on |

Each subnet gets its NSG `nsg-…` in the **workload** resource group (the apply identity needs only Network
Contributor on the VNet), the vended route table, default outbound access off and Azure's default NSG rules
(internet inbound denied; egress allow-lists stay in the platform firewall policy, platform ADR-0038).
Private endpoint network policies are `Enabled` on the PE subnet. A non-/22 spoke must pass all four
ranges; a spoke in another region fails the plan.

### Consequences

- Good: Same subnet/NSG pattern as every other spoke; no addresses to maintain per landing zone.
- Bad: The template depends on the shared module's interface; extra NSG rules need a template change.
