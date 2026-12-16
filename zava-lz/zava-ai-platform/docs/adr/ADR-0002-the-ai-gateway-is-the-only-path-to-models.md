# ADR-0002: The AI gateway is the only path to models

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0029: How agents and AI Search reach gateway-hosted models](ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0020: One Foundry account per application landing zone](ADR-0020-one-foundry-account-per-application-landing-zone.md)<br>[ai-platform ADR-0008: One Foundry account per environment in East US 2](ADR-0008-one-foundry-account-per-environment-in-east-us-2.md) |

## Context and problem statement

Workloads could call models only through the gateway, or also deploy their own models.

## Considered options

- **Gateway only** (chosen) — all model calls go through APIM; direct Foundry model endpoints blocked by network and RBAC
- **Gateway + local models**

## Decision outcome

Chosen option: **Gateway only**.

Every model call from every landing zone goes through the gateway. Model deployments live only in the
gateway's Foundry accounts; landing zones get no model RBAC on them and no network path except through
APIM. (At decision time, local embeddings in dev were noted as a possible exception.)

### Consequences

- Good: PHI controls, quotas, tracing and showback apply to all model traffic.
- Bad: Foundry Agent Service and AI Search indexing in agent landing zones must work with gateway-hosted models.

## Open follow-ups (not decided here)

- Resolved: Verify managed and Hosted agents can use models through a gateway connection, and how AI Search gets embeddings — OD-12. (OD-12 → [ai-platform ADR-0029: How agents and AI Search reach gateway-hosted models](ADR-0029-how-agents-and-ai-search-reach-gateway-hosted-models.md))
