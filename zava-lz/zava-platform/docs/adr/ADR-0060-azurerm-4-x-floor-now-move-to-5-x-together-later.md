# ADR-0060: azurerm 4.x floor now; move to 5.x together later

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-32 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0016: Exact version pins per repository with automated upgrade PRs](ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md) |

## Context and problem statement

Both AI repos use azurerm 4.81; AzureRM 5.x exists.

## Considered options

- **4.x now, 5.x together** (chosen)
- **5.x from day one**
- **Follow the accelerator**

## Decision outcome

Chosen option: **4.x now, 5.x together**.

All repositories use azurerm `>= 4.81, < 5.0` (azapi per module needs). The move to 5.x happens across repositories together, once the generated platform code and the gateway fork support it.

### Consequences

- Good: No porting work before anything is built.
- Bad: A later coordinated upgrade is needed.
