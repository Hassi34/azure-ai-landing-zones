# ADR-0255: Shared modules declare provider ranges; roots pin exactly

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — modules |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0016: Exact version pins per repository with automated upgrade PRs](ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md)<br>[platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md)<br>[platform ADR-0089: Modules referenced by Azure Repos git source with semver tags](ADR-0089-modules-referenced-by-azure-repos-git-source-with-semver-tag.md) |

## Context and problem statement

ADR-0016 pins provider versions exactly per repository. Modules consumed by tag from other repositories (ADR-0089) would then force every consumer onto the same patch release in lockstep.

## Considered options

- **Ranges in modules, exact pins in roots** (chosen) — floor at the repository pin, below the next major
- **Exact pins everywhere**

## Decision outcome

Chosen option: **Ranges in modules, exact pins in roots**.

`modules/budget`, `modules/subnet-baseline` and `vending/modules/landing-zone` declare
`>= <repository pin>, < <next major>` (e.g. azapi `>= 2.13.0, < 3.0.0`); roots keep exact pins and commit lock
files with linux_amd64, darwin_arm64, darwin_amd64 and windows_amd64 hashes. Modules commit a lock file too,
so their own tests are reproducible. Same pattern as the forked gateway modules and Azure Verified Modules.

### Consequences

- Good: Consumers bump providers without waiting for a module release.
- Bad: A module may run with a newer provider than its tests used; Renovate PRs run the module tests.
