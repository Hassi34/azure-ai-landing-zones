# ADR-0117: Subnet layout and NSG rules in the portal spoke

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — network |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0082: Standard subnet sizes inside the /22 spokes](../../../zava-platform/docs/adr/ADR-0082-standard-subnet-sizes-inside-the-22-spokes.md)<br>[platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](../../../zava-platform/docs/adr/ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md)<br>[portal ADR-0101: Backend ingress restricted by the Static Web Apps linked backend](ADR-0101-backend-ingress-restricted-by-the-static-web-apps-linked-bac.md) |

## Context and problem statement

platform ADR-0082 sizes the portal spoke's subnets (Container Apps /24, private endpoints /26) but not their
place in the /22 or their rules.

## Considered options

- **First /24 for Container Apps, the /26 after it for endpoints; minimal allow rules** (chosen)
- **Explicit ranges in tfvars**

## Decision outcome

Chosen option: **First /24 for Container Apps, the /26 after it for endpoints; minimal allow rules**.

- Derived from the vended /22: `snet-portal-<env>-eus2-001-aca` = first /24 (e.g. 10.100.64.0/24),
  `snet-portal-<env>-eus2-001-pe` = x.x.1.0/26; explicit ranges via `subnet_address_prefixes` (required if the spoke
  isn't a /22). Both use the vended route table; default outbound access off.
- NSG `nsg-portal-<env>-eus2-001-aca`: allow TCP 443 and 31443 from Internet (Microsoft's requirement for an
  external workload profiles environment; Static Web Apps' proxy has no fixed addresses).
- NSG `nsg-portal-<env>-eus2-001-pe`: allow TCP 443 from the Container Apps subnet, deny everything else from
  VirtualNetwork (priority 4000).

### Consequences

- Good: Only the backend can reach the portal's data.
- Bad: The HTTPS allow rule can't name the Static Web App; the restriction is the linked identity provider.
