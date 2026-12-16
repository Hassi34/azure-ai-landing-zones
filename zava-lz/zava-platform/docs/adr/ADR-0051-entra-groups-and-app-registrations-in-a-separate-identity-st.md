# ADR-0051: Entra groups and app registrations in a separate identity stack

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0053: Full RBAC persona model with ALZ custom roles](ADR-0053-full-rbac-persona-model-with-alz-custom-roles.md)<br>[ai-platform ADR-0011: Subscription key plus Entra JWT with app roles for every contract](../../../zava-ai-platform/docs/adr/ADR-0011-subscription-key-plus-entra-jwt-with-app-roles-for-every-con.md) |

## Context and problem statement

The AI gateway needs an app registration with app roles; agents, the portal and RBAC groups need Entra objects. Workload pipelines shouldn't hold Graph rights.

## Considered options

- **Separate identity layer inside platform-landing-zone** (chosen) — own Terraform root (azuread provider), own state and privileged pipeline
- **Inside each workload**
- **Manual / script**

## Decision outcome

Chosen option: **Separate identity layer inside platform-landing-zone**.

`platform-landing-zone/` contains an identity stack (separate Terraform root and state, `azuread`
provider) that creates RBAC groups, the AI gateway app registration (app roles `Model.Invoke`,
`MCP.Invoke`, `Agent.Invoke`), the agent portal app registration and other Entra objects. Its pipeline
identity has the Graph permissions; workload pipelines receive object IDs as inputs.

### Consequences

- Good: Graph permissions confined to one pipeline.
- Bad: New workloads need a PR here before they can deploy.
