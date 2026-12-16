# ADR-0011: Managed DevOps Pools as build agents

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0009: Azure Repos and Azure DevOps Pipelines](ADR-0009-azure-repos-and-azure-devops-pipelines.md)<br>[platform ADR-0035: Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md) |

## Context and problem statement

Pipelines must reach private endpoints (state storage, Key Vault, APIM, Logic App SCM). Microsoft-hosted
agents can't reach them without IP allow-lists.

## Considered options

- **Managed DevOps Pools** (chosen) — Microsoft-managed Azure DevOps agents injected into our VNet; pay per use
- **Self-hosted VMSS agents** — VM Scale Set pool we patch
- **Container Apps job agents** — self-hosted agents as ACA jobs
- **Microsoft-hosted only** — public agents with temporary allow-lists

## Decision outcome

Chosen option: **Managed DevOps Pools**.

Terraform pipelines run on Managed DevOps Pools whose agents are injected into a subnet with private
reachability to the data planes they deploy.

### Consequences

- Good: No agent VM patching; private data planes reachable.
- Bad: Needs a delegated subnet and private DNS resolution from it.

## Open follow-ups (not decided here)

- Resolved: Where the pool's VNet/subnet lives (hub, a dedicated DevOps spoke, or per layer) — see architecture OD-02. (OD-02 → [platform ADR-0066: Shared DevOps spoke and agent pool in the Management subscription](ADR-0066-shared-devops-spoke-and-agent-pool-in-the-management-subscri.md))
