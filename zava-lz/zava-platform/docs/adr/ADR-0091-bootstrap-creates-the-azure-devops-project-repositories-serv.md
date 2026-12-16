# ADR-0091: Bootstrap creates the Azure DevOps project, repositories, service connections, environments and pipelines

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0113: Shared pipeline templates in zava-platform/pipelines](ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0065: Our bootstrap serves every layer; the accelerator only generates platform code](ADR-0065-our-bootstrap-serves-every-layer-the-accelerator-only-genera.md) |

## Context and problem statement

Bootstrap needed a defined Azure DevOps scope.

## Considered options

- **Project, repos, pipelines** (chosen)
- **Org + project exist already**
- **Azure side only**

## Decision outcome

Chosen option: **Project, repos, pipelines**.

The Azure DevOps organization is created by hand. Bootstrap creates the project, the five repositories, the workload-identity-federation service connections and environments (with approvals) of the platform layers, and the platform pipelines.

### Consequences

- Good: Like the ALZ accelerator: one run sets up the delivery system.
- Bad: Bootstrap needs Azure DevOps credentials (see the PAT decision).
