# ADR-0006: Azure OpenAI models in Foundry are the only model provider

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0003: Mimic a US hospital under HIPAA / HITRUST](../../../zava-platform/docs/adr/ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md)<br>[ai-platform ADR-0007: Data Zone Standard (US) model deployments](ADR-0007-data-zone-standard-us-model-deployments.md) |

## Context and problem statement

Under HIPAA only BAA-covered services should receive PHI. The gateway can also route to other Foundry models, Claude via Foundry and external providers.

## Considered options

- **Azure OpenAI in Foundry** (chosen) — Microsoft BAA in-scope
- **Other Foundry Direct models**
- **Claude via Foundry**
- **External providers**

## Decision outcome

Chosen option: **Azure OpenAI in Foundry**.

The gateway routes only to Azure OpenAI model deployments in its Foundry accounts. No other model families and no external providers are configured.

### Consequences

- Good: Simple BAA story; one provider type in routing.
- Bad: No multi-provider routing or failover across model families.
