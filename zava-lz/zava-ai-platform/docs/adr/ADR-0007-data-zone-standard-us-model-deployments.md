# ADR-0007: Data Zone Standard (US) model deployments

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0003: Mimic a US hospital under HIPAA / HITRUST](../../../zava-platform/docs/adr/ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md)<br>[ai-platform ADR-0008: One Foundry account per environment in East US 2](ADR-0008-one-foundry-account-per-environment-in-east-us-2.md) |

## Context and problem statement

Global Standard processes anywhere; Data Zone Standard keeps processing in the US data zone; Regional Standard is in-region with less availability.

## Considered options

- **Data Zone Standard (US)** (chosen)
- **Regional Standard**
- **Global Standard**
- **Global for dev, DataZone prod**

## Decision outcome

Chosen option: **Data Zone Standard (US)**.

All model deployments in dev and prod use Data Zone Standard in the US data zone.

### Consequences

- Good: US residency for prompt processing with good model availability and quota.
- Bad: Some models or versions arrive in Data Zone later than Global.
