# ADR-0073: Custom DNS policies for Foundry and zones the ALZ policy misses

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-19 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md) |

## Context and problem statement

The ALZ private DNS policy covers cognitiveservices, search, Cosmos, storage, Key Vault, App
Configuration, ACR, azurewebsites, servicebus and the monitoring zones. It misses openai, services.ai,
azure-api.net, Container Apps, Durable Task Scheduler and PostgreSQL, and its Cognitive Services rule
writes only one of the three zones a Foundry private endpoint needs.

## Considered options

- **Custom policies** (chosen)
- **Terraform for Foundry**
- **Terraform for all AI zones**

## Decision outcome

Chosen option: **Custom policies**.

- A custom DeployIfNotExists policy writes all three Foundry zones (`cognitiveservices`, `openai`,
  `services.ai`) into one zone group for AIServices accounts, replacing ALZ's Cognitive Services rule
  for that kind.
- Custom DeployIfNotExists policies for `privatelink.azure-api.net`, Container Apps, Durable Task
  Scheduler and PostgreSQL zones.
- The dev APIM (Developer, internal VNet mode — not a private endpoint) gets per-FQDN `azure-api.net`
  records managed in this repository.

### Consequences

- Good: Workloads still never write DNS.
- Bad: Custom policy definitions to maintain alongside ALZ releases.
