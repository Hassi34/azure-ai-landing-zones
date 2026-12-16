# ADR-0008: One Foundry account per environment in East US 2

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0022: East US 2 primary, Central US for DR (designed now, deployed later)](../../../zava-platform/docs/adr/ADR-0022-east-us-2-primary-central-us-for-dr-designed-now-deployed-la.md)<br>[ai-platform ADR-0007: Data Zone Standard (US) model deployments](ADR-0007-data-zone-standard-us-model-deployments.md) |

## Context and problem statement

More accounts allow priority/failover routing and quota pooling.

## Considered options

- **1 per env, East US 2** (chosen) — add a Central US account later
- **2 per env**

## Decision outcome

Chosen option: **1 per env, East US 2**.

Each gateway environment has one Foundry (AIServices) account in East US 2 holding its model deployments. A Central US account can be added later as a second backend.

### Consequences

- Good: Lowest cost and simplest routing.
- Bad: No backend failover; quota limited to one account.
