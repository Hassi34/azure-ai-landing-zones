# ADR-0155: Private endpoints without DNS zone groups; public access and local auth off

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | platform ADR-0033: Microsoft-managed keys<br>platform ADR-0039 / ADR-0073: DNS by policy<br>platform ADR-0047: diagnostic settings by policy |

## Context and problem statement

Workloads never write DNS; ALZ and custom DeployIfNotExists policies add the private DNS zone group to each private endpoint.

## Considered options

- **Endpoints without zone groups, zone group ignored after policy adds it** (chosen)
- **Zone groups pointing at central zones**
- **Service endpoints**

## Decision outcome

Chosen option: **Endpoints without zone groups, zone group ignored after policy adds it**.

- AVM modules: `private_dns_zone_resource_ids = []` and `private_endpoints_manage_dns_zone_group = false`;
  the template's own endpoints (Foundry, Durable Task Scheduler, Container Apps) ignore `private_dns_zone_group`.
- Public network access disabled on every data plane; local/key auth disabled (Foundry, Storage shared keys,
  Cosmos DB, AI Search, App Configuration, Application Insights); Key Vault RBAC only; ACR admin and anonymous
  pull off, export policy off; PostgreSQL Entra-only.
- Exceptions: Grounding with Bing supports keys only (non-PHI, ai-platform ADR-0157); the Application Insights
  Foundry connection carries the connection string (not a credential; written write-only).
- Microsoft-managed keys everywhere; no diagnostic settings in the template.

### Consequences

- Good: Same DNS behaviour as every other landing zone; no secrets to rotate except the gateway key.
- Bad: The endpoints resolve only after the platform DNS policies have run (remediation can take minutes).
