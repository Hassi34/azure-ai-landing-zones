# ADR-0205: Private DNS policies at Landing Zones and AI Platform

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md)<br>[platform ADR-0073: Custom DNS policies for Foundry and zones the ALZ policy misses](ADR-0073-custom-dns-policies-for-foundry-and-zones-the-alz-policy-mis.md) |

## Context and problem statement

ALZ assigns `Deploy-Private-DNS-Zones` at Corp only; the portal (Online) and Corp-PHI also have private endpoints and must not write DNS (platform ADR-0039). The ALZ Cognitive Services rule writes one of the three Foundry zones (platform ADR-0073).

## Considered options

- **Landing Zones + AI Platform** — move the DNS assignments up
- **Corp, Corp-PHI and Online each**

## Decision outcome

Chosen option: **Landing Zones + AI Platform**.

- `Deploy-Private-DNS-Zones` and the custom `Deploy-AIC-Pvt-DNS` are assigned at `zava-landingzones`
  (removed from corp / corp-phi) and at `zava-ai-platform`.
- `Deploy-AIC-Pvt-DNS` (initiative `AIC-Deploy-Private-DNS-AI`): Foundry three-zone zone group (custom
  definition, group ID `account`) + the library's `Deploy-Private-DNS-Generic` for APIM (`Gateway`),
  Container Apps (`managedEnvironments`), Durable Task Scheduler (`scheduler`, `privatelink.durabletask.io`,
  added to the hub zones) and PostgreSQL flexible server (`postgresqlServer`).
- The ALZ `DINE-Private-DNS-Azure-CognitiveServices` reference is disabled by an assignment override.
- Connectivity grants each DNS assignment's identity (both trees) Private DNS Zone Contributor on
  `rg-hub-dns-eus2-001`, because the zones only exist after governance has run.

### Consequences

- Good: Every landing zone gets policy-written DNS; Foundry endpoints get all three records.
- Bad: Online landing zones carry DNS policies even for public workloads (they act only on private endpoints).
