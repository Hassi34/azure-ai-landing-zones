# ADR-0215: DNS resolver inbound endpoint only; gateway and outbound subnets reserved

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md)<br>[platform ADR-0084: Hub subnet layout and jumpbox](ADR-0084-hub-subnet-layout-and-jumpbox.md)<br>[platform ADR-0005: Monthly cost envelope of $300–$1,000](ADR-0005-monthly-cost-envelope-of-300-1-000.md) |

## Context and problem statement

Each resolver endpoint is billed hourly. Without on-premises networks no conditional forwarding is needed.

## Considered options

- **Inbound only**
- **Inbound + outbound**

## Decision outcome

Chosen option: **Inbound only**.

The resolver has one inbound endpoint at the static host .4 of `snet-hub-dns-in` (10.100.0.228). `snet-hub-dns-out` (10.100.0.240/28) exists, delegated, without an endpoint. GatewaySubnet's /27 (10.100.0.192/27) is reserved in the layout but not created, so a gateway can be added through the hub module later.

### Consequences

- Good: Saves one endpoint's hourly charge.
- Bad: Forwarding rulesets need the outbound endpoint first.
