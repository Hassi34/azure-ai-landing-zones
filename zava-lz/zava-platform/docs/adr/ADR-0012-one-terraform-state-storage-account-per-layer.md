# ADR-0012: One Terraform state storage account per layer

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0092: Bootstrap and platform-layer state accounts live in sub-mgmt, one per layer](ADR-0092-bootstrap-and-platform-layer-state-accounts-live-in-sub-mgmt.md)<br>[platform ADR-0254: Each landing zone gets state, identities, service connections, an environment and a variable group](ADR-0254-each-landing-zone-gets-state-identities-service-connections.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0026: Bootstrap owns state, pipeline identities and build agents for every layer](ADR-0026-bootstrap-owns-state-pipeline-identities-and-build-agents-fo.md)<br>[platform ADR-0013: Plan and apply identities per layer and environment](ADR-0013-plan-and-apply-identities-per-layer-and-environment.md) |

## Context and problem statement

State can live in one central account or in one account per layer. State files can contain sensitive
values and define each layer's blast radius.

## Considered options

- **Per-layer accounts** (chosen) — private, Entra-auth storage account per layer in that layer's subscription; container per stack/environment
- **One central account** — single account in Management, container per layer

## Decision outcome

Chosen option: **Per-layer accounts**.

Each layer (platform, vending, AI gateway, agent portal, each workload) has its own state storage
account in its own subscription: Entra ID authentication only (no shared keys), private endpoint,
blob versioning and soft delete, one container per stack and environment.

### Consequences

- Good: A layer's pipeline identity can't read or corrupt another layer's state.
- Bad: More accounts to create and protect; created by bootstrap before each layer's first run.
