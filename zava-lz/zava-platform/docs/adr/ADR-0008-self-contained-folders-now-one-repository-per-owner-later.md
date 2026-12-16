# ADR-0008: Self-contained folders now, one repository per owner later

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0090: Consolidate into five repositories by owner and release cadence](ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0009: Azure Repos and Azure DevOps Pipelines](ADR-0009-azure-repos-and-azure-devops-pipelines.md)<br>[platform ADR-0012: One Terraform state storage account per layer](ADR-0012-one-terraform-state-storage-account-per-layer.md)<br>[platform ADR-0051: Entra groups and app registrations in a separate identity stack](ADR-0051-entra-groups-and-app-registrations-in-a-separate-identity-st.md) |

## Context and problem statement

Mono-repos are simple but weaken ownership boundaries and pipeline least privilege. One repository
per owning team matches CODEOWNERS, scoped pipeline identities and blast radius, and is what both AI
reference repositories assume.

## Considered options

- **Folders → repo per owner** (chosen) — self-contained folders in `zava-lz` (own state, pipeline, README), split into repos later
- **Mono-repo forever** — one repo with path-filtered pipelines
- **Hybrid** — platform mono-repo plus separate workload repos

## Decision outcome

Chosen option: **Folders → repo per owner**.

Folders (each becomes an Azure Repos repository):

| Folder | Owner (persona) | Contents |
|---|---|---|
| `docs/` | Platform | organisation-wide ADRs, architecture, discovery |
| `bootstrap/` | Platform | per-layer state storage, plan/apply identities, build agents |
| `platform-landing-zone/` | Platform | management groups, policy, management, connectivity, and the Entra identity stack |
| `subscription-vending/` | Platform | adoption and configuration of landing-zone subscriptions |
| `ai-gateway-landing-zone/` | AI platform | forked AI gateway (Citadel) stacks |
| `ai-gateway-config/` | AI platform | gateway environment values and access contracts |
| `agent-landing-zone/` | AI platform | reusable agent/application landing zone template |
| `agent-portal/` | AI platform | shared public agent portal |
| `workloads/<app>/` | App team | instances of the template (first: `staff-knowledge-assistant`) |
| `terraform-modules/` | Platform | shared private modules (first: naming) |

Each folder is self-contained so it can be split out without code changes.

### Consequences

- Good: Least-privilege pipelines and clear ownership from day one.
- Bad: Cross-repo changes need coordinated PRs and versioned contracts.
