# ADR-0004: APIM Developer (internal) in dev, StandardV2 with private endpoint in prod

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0032: Resolve policy conflicts with narrow exemptions managed as code](../../../zava-platform/docs/adr/ADR-0032-resolve-policy-conflicts-with-narrow-exemptions-managed-as-c.md)<br>[ai-platform ADR-0015: Use the default azure-api.net hostname](ADR-0015-use-the-default-azure-api-net-hostname.md) |

## Context and problem statement

Developer is cheap (~$50/mo) with no SLA or zones. V2 SKUs need an exemption from ALZ
`Deny-Apim-Sku-Vnet`. Classic Premium needs no exemption but costs ~$2.8k per unit.

## Considered options

- **Dev Developer, prod StandardV2** (chosen) — dev: Developer internal; prod: StandardV2 VNet integration + private endpoint, toggled on demand
- **Developer for both**
- **StandardV2 for both**

## Decision outcome

Chosen option: **Dev Developer, prod StandardV2**.

- dev: APIM **Developer**, `internal` VNet mode (private VIP in the APIM subnet).
- prod: APIM **StandardV2**, outbound VNet integration plus an inbound private endpoint, public access
  off; toggleable to control cost. Needs a resource-scoped exemption from `Deny-Apim-Sku-Vnet`.
- Hospital production profile (documented): Premium (classic, internal, zones) or PremiumV2.

### Consequences

- Good: Both environments private; prod uses the faster-provisioning, cheaper v2 SKU.
- Bad: Dev and prod use different network models, so dev doesn't fully test prod.
- Bad: Developer `internal` needs its classic subnet rules and a route for the `ApiManagement` service tag despite 0.0.0.0/0 → firewall.
- Bad: StandardV2 is created public and closed on a second apply.

## Lab and production profiles

Lab: Developer (dev), StandardV2 (prod, toggleable). Production: Premium/PremiumV2 with zones.
