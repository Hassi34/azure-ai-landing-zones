# ADR-0113: Infra outputs reach the release jobs as a terraform output artifact

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0080: Layers find each other by deterministic names](../../../zava-platform/docs/adr/ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md) |

## Context and problem statement

The release tools need the Foundry project endpoint, Search and storage names, the model prefix and the gateway endpoint for the environment.

## Considered options

- **`terraform output -json` of `infra/` (plan identity) published as an artifact; tools read `release_settings`** (chosen)
- Recompute names in Python (duplicating the naming module's suffix logic)
- App Configuration values written by Terraform

## Decision outcome

Chosen option: **`terraform output -json` of `infra/` (plan identity) published as an artifact; tools read `release_settings`**.

- Output `release_settings` holds every value the tools need and no secrets; the step fails if the file has any sensitive output or infra has not been applied. Tools refuse outputs of another environment.

### Consequences

- Good: One source of truth: the deployed state.
- Bad: The release needs state read access (the plan identity has it).
