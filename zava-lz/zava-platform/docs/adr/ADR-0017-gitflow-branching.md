# ADR-0017: GitFlow branching

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0056: GitFlow branches map to environments: develop → dev, main → prod](ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Branching model for all repositories.

## Considered options

- **GitFlow** (chosen) — develop and release branches
- **Trunk-based** — short-lived branches into main

## Decision outcome

Chosen option: **GitFlow**.

All repositories use GitFlow (`main`, `develop`, `feature/*`, `release/*`, `hotfix/*`).

### Consequences

- Good: Explicit release branches, matching the agent landing zone upstream.
- Bad: More merges and branch management than trunk-based.

## Open follow-ups (not decided here)

- Resolved: Mapping of branches to environments and to plan/apply (for example `develop` → dev, `main` → prod) — OD-08. (OD-08 → [platform ADR-0056: GitFlow branches map to environments: develop → dev, main → prod](ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md))
