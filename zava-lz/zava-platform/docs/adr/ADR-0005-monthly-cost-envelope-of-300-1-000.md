# ADR-0005: Monthly cost envelope of $300–$1,000

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md)<br>[platform ADR-0002: Zava is both a reusable blueprint and a lab](ADR-0002-zava-is-both-a-reusable-blueprint-and-a-lab.md) |

## Context and problem statement

Several production components have high fixed monthly costs (approximate list prices: Azure Firewall
Premium ~$1.3k, DDoS Network Protection ~$2.9k, APIM Premium ~$2.8k per unit, APIM StandardV2 ~$0.7k,
App Service Environment v3 several hundred or more, Bastion ~$0.2k).

## Considered options

- **Under $300/mo** — expensive parts only on demand
- **$300–$1,000/mo** (chosen) — some always-on platform pieces, expensive AI pieces on demand
- **$1,000–$3,000/mo** — most platform pieces always on
- **Credits / more** — larger budget

## Decision outcome

Chosen option: **$300–$1,000/mo**.

The lab profile must fit $300–$1,000 per month. This is a design constraint for every SKU decision;
production-grade SKUs that don't fit are documented in the production profile instead.

### Consequences

- Good: Forces explicit lab/production SKU decisions.
- Bad: Some production behaviours (zone redundancy, Premium features, DDoS) are not exercised in the lab.
