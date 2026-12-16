# ADR-0090: Consolidate into five repositories by owner and release cadence

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0008: Self-contained folders now, one repository per owner later](ADR-0008-self-contained-folders-now-one-repository-per-owner-later.md)<br>[platform ADR-0001: Record decisions as ADRs with a design document per repository](ADR-0001-record-decisions-as-adrs-with-a-design-document-per-reposito.md)<br>[platform ADR-0026: Bootstrap owns state, pipeline identities and build agents for every layer](ADR-0026-bootstrap-owns-state-pipeline-identities-and-build-agents-fo.md)<br>[platform ADR-0015: Environment values: in-repo for platform, separate repo for the gateway](ADR-0015-environment-values-in-repo-for-platform-separate-repo-for-th.md) |

## Context and problem statement

The first layout had ten folders, one per architecture layer, each meant to become its own Azure Repos
repository. Research across Microsoft, HashiCorp and practitioner sources pointed to drawing repository
boundaries by **owner** and **release cadence**, not by layer:
- Microsoft's ALZ accelerator keeps the whole platform landing zone in one code repository (plus a
  pipeline-templates repository).
- Microsoft's subscription vending guidance isolates landing zones by one file and one Terraform state
  each, not by repository.
- HashiCorp recommends splitting by team/domain and by rate of change; shared modules versioned by tags.
- Practitioners most often use a platform repository plus per-team application repositories, with
  required reviewers for ownership inside a repository.
- Team Topologies: each part of the system is owned by exactly one team.

Three tests were applied: one owner per repository; under GitFlow a release branch covers the whole
repository, so independently released parts need their own repository; Azure Repos permissions are per
repository, so areas where app teams open pull requests stay apart from code they shouldn't change.

Sources: [ALZ accelerator](https://azure.github.io/Azure-Landing-Zones/accelerator) ·
[Subscription vending guidance](https://learn.microsoft.com/en-us/azure/architecture/landing-zones/subscription-vending) ·
[HashiCorp: mono vs multi repo](https://www.hashicorp.com/blog/terraform-mono-repo-vs-multi-repo-the-great-debate) ·
[Scalr: structuring Terraform](https://scalr.com/learning-center/structuring-terraform-and-opentofu-a-platform-engineers-four-part-guide-2) ·
[lz-vending YAML example](https://github.com/Azure/terraform-azurerm-lz-vending/wiki/Example-3-YAML-data-files)

## Considered options

- **Five repositories** (chosen) — platform, ai-platform, ai-gateway-config, agent-portal, one per application
- **Four repositories** — portal folded into ai-platform
- **Ten repositories** — one per layer (previous layout)

## Decision outcome

Chosen option: **Five repositories**.

| Repository | Owner | Contains (old folder → new path) |
|---|---|---|
| `zava-platform` | Platform team | `docs` → `docs/`; `bootstrap` → `bootstrap/`; `platform-landing-zone` → `platform/` + `identity/`; `subscription-vending` → `vending/`; `terraform-modules` → `modules/`; shared pipeline templates → `pipelines/` |
| `zava-ai-platform` | AI platform team | `ai-gateway-landing-zone` → `gateway/`; `agent-landing-zone` → `agent-landing-zone/` |
| `zava-ai-gateway-config` | AI platform team (app teams submit) | `ai-gateway-config` |
| `zava-agent-portal` | AI platform team | `agent-portal` |
| `zava-<app>` | App team | `workloads/<app>`; first: `zava-staff-knowledge-assistant` |

- ADRs of components that share a repository are merged into that repository's `docs/adr`, renumbered in
  the order they were decided. Organisation-wide ADRs live in `zava-platform/docs/adr`.
- One design document per repository (`docs/design.md`); the overall architecture is
  `zava-platform/docs/architecture.md`.
- Inside merged repositories, Azure DevOps pipelines use path filters and branch policies add required
  reviewers by path (e.g. Network-Ops for connectivity, Security-Ops for policy).
- Shared modules and the agent landing zone template are consumed through prefixed git tags
  (e.g. `modules/naming/v1.0.0`, `agent-landing-zone/v1.0.0`).
- Unchanged: Terraform state per stack and per landing zone, pipeline identities, environments,
  deterministic-name lookups, build order.

### Consequences

- Good: Five repositories to run instead of ten; each new application adds one.
- Good: Ownership, release trains and contributor access line up with repository boundaries.
- Bad: Merged repositories need path filters and path-based reviewers to keep areas apart.
- Bad: Components in one repository share a GitFlow release train (acceptable within one owner).
- Bad: Earlier ADRs still mention the old folder names; this ADR's table maps them.
