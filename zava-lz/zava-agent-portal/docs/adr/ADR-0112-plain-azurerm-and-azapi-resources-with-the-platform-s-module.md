# ADR-0112: Plain azurerm and AzAPI resources with the platform's modules

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — infrastructure |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](../../../zava-platform/docs/adr/ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md)<br>[platform ADR-0016: Exact version pins per repository with automated upgrade PRs](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md)<br>[portal ADR-0100: Repository layout: app, infra and pipelines; platform modules by relative path](ADR-0100-repository-layout-app-infra-and-pipelines-platform-modules-b.md) |

## Context and problem statement

The agent landing zone composes Azure Verified Modules; the portal root has about fifteen resources.

## Considered options

- **azurerm/AzAPI resources directly, plus `modules/subnet-baseline` and `modules/private-endpoint`** (chosen)
- **Azure Verified Modules for each resource**

## Decision outcome

Chosen option: **azurerm/AzAPI resources directly, plus `modules/subnet-baseline` and `modules/private-endpoint`**.

- Resources are written directly with azurerm 4.81.0 (non-deprecated attributes, e.g.
  `local_authentication_enabled`) and AzAPI 2.13.0 where azurerm has no resource (linked backend, AMPLS scoped
  resource, cross-subscription reads).
- Subnets and NSGs come from `modules/subnet-baseline` (AVM inside, so modtm/random/time are pinned too); the
  Cosmos DB endpoint from `modules/private-endpoint`.
- Exact provider pins and a lock file for linux_amd64, darwin_arm64, darwin_amd64 and windows_amd64.

### Consequences

- Good: Small, readable root; fast mocked tests.
- Good: Same platform modules as every landing zone.
- Bad: No AVM interfaces (locks, diagnostic settings) for free; policy provides diagnostics.
