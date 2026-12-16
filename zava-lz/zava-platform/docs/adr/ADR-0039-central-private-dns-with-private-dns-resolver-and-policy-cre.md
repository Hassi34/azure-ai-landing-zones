# ADR-0039: Central private DNS with Private DNS Resolver and policy-created records

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0073: Custom DNS policies for Foundry and zones the ALZ policy misses](ADR-0073-custom-dns-policies-for-foundry-and-zones-the-alz-policy-mis.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0034: Hub-and-spoke virtual network topology](ADR-0034-hub-and-spoke-virtual-network-topology.md) |

## Context and problem statement

Private endpoints need their DNS records in central `privatelink.*` zones. The ALZ DeployIfNotExists
policy doesn't cover every AI zone (per the gateway docs: openai, services.ai, azure-api.net,
redis.azure.net).

## Considered options

- **Policy + extended policy** (chosen) — ALZ DINE creates zone groups; custom assignments for zones it misses
- **Terraform in workloads**
- **Mixed**

## Decision outcome

Chosen option: **Policy + extended policy**.

An Azure Private DNS Resolver (inbound and outbound endpoints) runs in the hub. All `privatelink.*`
zones live in Connectivity and are linked to the hub. Spokes use the resolver as DNS. Private endpoint
zone groups are created by Azure Policy: the ALZ assignment plus Zava assignments for zones
the ALZ set misses. Workload pipelines never write DNS records.

### Consequences

- Good: Workloads need no DNS permissions.
- Bad: Records appear asynchronously after policy evaluation; extra custom policy definitions to maintain.

## Open follow-ups (not decided here)

- Resolved: Exact list of missing zones after checking the ALZ Library version in use — OD-19. (OD-19 → [platform ADR-0073: Custom DNS policies for Foundry and zones the ALZ policy misses](ADR-0073-custom-dns-policies-for-foundry-and-zones-the-alz-policy-mis.md))
