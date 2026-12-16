# ADR-0254: Each landing zone gets state, identities, service connections, an environment and a variable group

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0012: One Terraform state storage account per layer](ADR-0012-one-terraform-state-storage-account-per-layer.md) |
| Related | [platform ADR-0013: Plan and apply identities per layer and environment](ADR-0013-plan-and-apply-identities-per-layer-and-environment.md)<br>[platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md)<br>[platform ADR-0099: You approve prod applies until Platform-Owners exists](ADR-0099-you-approve-prod-applies-until-platform-owners-exists.md)<br>[platform ADR-0102: Vending's apply identity is an Azure DevOps project administrator](ADR-0102-vending-s-apply-identity-is-an-azure-devops-project-administ.md)<br>[platform ADR-0117: Pipeline settings in variable groups; environment values committed per layer](ADR-0117-pipeline-settings-in-variable-groups-environment-values-comm.md) |

## Context and problem statement

ADR-0085 makes vending create every landing zone's pipeline prerequisites; ADR-0012 asks for a container per stack and environment, but the gateway has six stacks that all use the same identity pair.

## Considered options

- **Same shapes as bootstrap, container per environment** (chosen)
- **Container per stack and environment**

## Decision outcome

Chosen option: **Same shapes as bootstrap, container per environment**.

Per subscription: one state account in the landing-zone subscription (Entra ID only, ZRS, versioning,
30-day soft delete; public endpoint Entra-authenticated until bootstrap phase 2 adds private endpoints),
one container per environment, one key per stack chosen by the pipeline. Per environment: plan and apply
managed identities in the state resource group, each with a federated credential for its
workload-identity-federation service connection bound to the landing-zone subscription; an Azure DevOps
environment `<wl>-<env>` (approval on `prod` by the approvers in `vending.tfvars` — the owner until
Platform-Owners, ADR-0099); a variable group `vg-<wl>-<env>` with exactly the variables bootstrap uses for
the platform layers (the contract with `pipelines/`), no secrets and no state key. Pipeline definitions
and pipeline authorizations wait until the landing-zone pipelines exist.

### Consequences

- Good: Landing zones and platform layers look the same to the pipeline templates; one PR onboards a landing zone.
- Bad: Per-stack containers would add no isolation (one identity pair per environment), so stacks share a container.
- Bad: Until pipeline authorizations are added, any pipeline in the project could ask to use a landing zone's service connection (Azure DevOps prompts for permission on first use).
