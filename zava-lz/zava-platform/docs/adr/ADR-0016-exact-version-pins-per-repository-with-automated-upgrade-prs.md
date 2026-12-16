# ADR-0016: Exact version pins per repository with automated upgrade PRs

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0060: azurerm 4.x floor now; move to 5.x together later](ADR-0060-azurerm-4-x-floor-now-move-to-5-x-together-later.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0024: Monthly review of upstream releases](ADR-0024-monthly-review-of-upstream-releases.md) |

## Context and problem statement

Both AI reference repositories pin azurerm 4.81 and azapi 2.12–2.13; AzureRM 5.x is available; ALZ
pattern modules publish their own constraints.

## Considered options

- **Pin per repo + bot updates** (chosen) — exact pins, committed lock files, Renovate PRs, agreed minimum floor
- **One version everywhere** — all repos move together

## Decision outcome

Chosen option: **Pin per repo + bot updates**.

Each repository pins exact Terraform, provider and module versions and commits `.terraform.lock.hcl`.
Renovate (scheduled as an Azure DevOps pipeline) raises upgrade PRs. An organisation-wide minimum
version floor is maintained in `docs`.

### Consequences

- Good: Layers upgrade independently; reproducible builds.
- Bad: Layers can drift apart in provider versions.

## Open follow-ups (not decided here)

- Resolved: The initial floor (for example azurerm 4.x vs 5.x) once the accelerator's generated code is known — OD-32. (OD-32 → [platform ADR-0060: azurerm 4.x floor now; move to 5.x together later](ADR-0060-azurerm-4-x-floor-now-move-to-5-x-together-later.md))
