# ADR-0076: Tailored policy content for the ai-platform and corp-phi archetypes

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-30 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md) |

## Context and problem statement

The two custom archetypes needed concrete policy content.

## Considered options

- **Tailored** (chosen)
- **Same for both**
- **Minimal now**

## Decision outcome

Chosen option: **Tailored**.

| Archetype | Policy (in addition to what it inherits) |
|---|---|
| `ai-platform` | Corp rules (deny public endpoints, private DNS, deny public IP on NICs, deny hybrid networking) + guardrails for APIM, OpenAI, Cognitive Services, Event Hub, Cosmos DB, Key Vault, Storage |
| `corp-phi` | Corp rules + all AI and data guardrails (OpenAI, Cognitive Services, Machine Learning, Container Apps, ACR, Cosmos DB, Storage, Key Vault, PostgreSQL) + deny Grounding with Bing + require `DataClassification = PHI` |

### Consequences

- Good: Each scope gets exactly the guardrails its workloads need.
- Bad: Guardrail conflicts (e.g. APIM V2 SKUs) must be handled by exemptions.
