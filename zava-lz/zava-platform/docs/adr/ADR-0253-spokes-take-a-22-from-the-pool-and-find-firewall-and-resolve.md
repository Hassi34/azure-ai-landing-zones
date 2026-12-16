# ADR-0253: Spokes take a /22 from the pool and find firewall and resolver by subnet

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md)<br>[platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md)<br>[platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md)<br>[platform ADR-0055: Vending creates the spoke VNet, peering and route table](ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md)<br>[platform ADR-0067: AVNM in Connectivity with platform, non-prod and prod IP pools](ADR-0067-avnm-in-connectivity-with-platform-non-prod-and-prod-ip-pool.md)<br>[platform ADR-0077: The AI gateway gets a vended spoke](ADR-0077-the-ai-gateway-gets-a-vended-spoke.md)<br>[platform ADR-0086: Portal subscription gets two spokes: dev from non-prod, prod from prod](ADR-0086-portal-subscription-gets-two-spokes-dev-from-non-prod-prod-f.md) |

## Context and problem statement

Each spoke needs its range, DNS servers and a default route to the hub firewall, without IP addresses in code. The firewall and DNS resolver can be switched off by lab toggles (ADR-0059).

## Considered options

- **Derive from hub subnets** (chosen) — firewall and resolver inbound IP = 4th address of `AzureFirewallSubnet` / `snet-hub-dns-in`
- **Look up the firewall and resolver resources** — fails while they are toggled off
- **IPs in tfvars**

## Decision outcome

Chosen option: **Derive from hub subnets**.

The hub subscription is found by display name (`sub-platform`, ADR-0120), the hub VNet and IPAM pools by
name. Each spoke takes a /22 from its environment's AVNM IPAM pool (`ipamPoolPrefixAllocations`); a
static range is allowed only as a fallback. DNS servers = 4th address of `snet-hub-dns-in` (platform gives
the resolver that static address); route table: `0.0.0.0/0` → 4th address of `AzureFirewallSubnet`, BGP
route propagation off. Peering both ways with forwarded traffic, no gateway transit or remote gateways
(the hub has no gateway). Vending creates no subnets; templates add them with `modules/subnet-baseline` and
associate the vended route table. The canary spoke uses the non-prod pool and the one hub (the AVNM scope
includes `zava-canary`). `hub.firewall_private_ip` / `hub.dns_servers` override the derived values.

### Consequences

- Good: No addresses in code; plans work while the firewall or resolver is off (traffic then stops, as ADR-0059 expects).
- Bad: Relies on Azure giving the firewall the subnet's 4th address and on platform keeping the resolver's static address.
