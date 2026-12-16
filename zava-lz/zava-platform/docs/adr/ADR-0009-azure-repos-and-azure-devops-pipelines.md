# ADR-0009: Azure Repos and Azure DevOps Pipelines

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0010: Run Terraform with the plain CLI in pipelines](ADR-0010-run-terraform-with-the-plain-cli-in-pipelines.md)<br>[platform ADR-0011: Managed DevOps Pools as build agents](ADR-0011-managed-devops-pools-as-build-agents.md)<br>[platform ADR-0013: Plan and apply identities per layer and environment](ADR-0013-plan-and-apply-identities-per-layer-and-environment.md) |

## Context and problem statement

Hospitals often run Azure DevOps; both AI reference repositories ship GitHub Actions workflows.

## Considered options

- **Azure DevOps (Azure Repos)** (chosen) — repos, pipelines, environments and approvals in one Azure DevOps project
- **GitHub + ADO Pipelines** — code on GitHub, pipelines in Azure DevOps
- **GitHub Actions** — matches the reference repos

## Decision outcome

Chosen option: **Azure DevOps (Azure Repos)**.

All repositories live in Azure Repos and deploy with Azure DevOps YAML pipelines, environments and
approval checks. Workflows in the forked AI gateway are re-implemented as Azure DevOps pipelines.

### Consequences

- Good: Matches the likely hospital toolchain.
- Bad: Upstream GitHub workflows can't be reused directly; Renovate must run as a pipeline (no hosted app for Azure Repos).
