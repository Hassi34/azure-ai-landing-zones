# ADR-0026: Bootstrap owns state, pipeline identities and build agents for every layer

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0065: Our bootstrap serves every layer; the accelerator only generates platform code](ADR-0065-our-bootstrap-serves-every-layer-the-accelerator-only-genera.md)<br>[platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md)<br>[platform ADR-0090: Consolidate into five repositories by owner and release cadence](ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0012: One Terraform state storage account per layer](ADR-0012-one-terraform-state-storage-account-per-layer.md)<br>[platform ADR-0013: Plan and apply identities per layer and environment](ADR-0013-plan-and-apply-identities-per-layer-and-environment.md)<br>[platform ADR-0011: Managed DevOps Pools as build agents](ADR-0011-managed-devops-pools-as-build-agents.md) |

## Context and problem statement

Each layer needs a state storage account, plan/apply identities with Azure DevOps service connections,
and build agents before its first pipeline run. The ALZ IaC Accelerator also has its own bootstrap for
the platform layer.

## Considered options

- **Separate bootstrap folder** (chosen) — tenant bootstrap: state storage, plan/apply identities per layer, build agents
- **Merge into platform** — bootstrap inside the platform repository, as the accelerator does

## Decision outcome

Chosen option: **Separate bootstrap folder**.

`bootstrap/` is its own folder (future repository). It provisions, per layer and environment, the
state storage account, the plan and apply managed identities, their federated credentials and Azure
DevOps service connections, and the Managed DevOps Pools.

### Consequences

- Good: One place that creates the deployment prerequisites for every layer.
- Bad: Runs with high privilege; overlaps with the accelerator's own bootstrap.

## Open follow-ups (not decided here)

- Resolved: How this relates to the ALZ accelerator's bootstrap for the platform layer (reuse its output, or own everything here) — OD-03. (OD-03 → [platform ADR-0065: Our bootstrap serves every layer; the accelerator only generates platform code](ADR-0065-our-bootstrap-serves-every-layer-the-accelerator-only-genera.md))
