# ADR-0089: Modules referenced by Azure Repos git source with semver tags

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — modules |
| Decided by | Zava owner (planning session) |

## Context and problem statement

How repositories reference the shared modules (part of OD-43).

## Considered options

- **Git source + semver tags** (chosen)
- **Git source + commit SHA**
- **Vendored copies**

## Decision outcome

Chosen option: **Git source + semver tags**.

Consumers use the Azure Repos git URL with `?ref=vX.Y.Z`. Renovate raises bump PRs. Modules follow semantic versioning.

### Consequences

- Good: Readable, reviewable upgrades.
- Bad: Tags are mutable in git; protect them with branch/tag policies.
