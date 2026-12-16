# ADR-0024: Monthly review of upstream releases

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0016: Exact version pins per repository with automated upgrade PRs](ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md) |

## Context and problem statement

ALZ Library/policy releases, the AI gateway upstream and AVM modules change continuously.

## Considered options

- **Monthly review** (chosen) — Renovate PRs continuously; monthly review, tested in canary/dev first
- **Quarterly**

## Decision outcome

Chosen option: **Monthly review**.

Renovate raises PRs continuously. Once a month, ALZ Library, AI gateway upstream and AVM releases are
reviewed; changes go to the canary tree (platform) or dev (gateway, workloads) before production.

### Consequences

- Good: Policy and security fixes arrive within a month.
- Bad: Recurring effort every month.
