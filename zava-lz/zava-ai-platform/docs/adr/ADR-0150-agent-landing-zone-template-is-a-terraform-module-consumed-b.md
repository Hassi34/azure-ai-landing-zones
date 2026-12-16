# ADR-0150: Agent landing zone template is a Terraform module consumed by prefixed tag

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | platform ADR-0016: exact version pins<br>platform ADR-0089 / ADR-0090: git sources with prefixed semver tags<br>ai-platform ADR-0017: own generic agent landing zone template |

## Context and problem statement

ai-platform ADR-0017 makes `agent-landing-zone/` an infra-only template that every agent workload instantiates. It must be versioned, testable on its own and consumable from `zava-<app>` repositories without copying code.

## Considered options

- **Reusable module + example root** (chosen) — module with provider ranges, consuming root pins exactly
- **Root configuration copied into each workload repository**
- **Module with exact provider pins**

## Decision outcome

Chosen option: **Reusable module + example root**.

`zava-ai-platform/agent-landing-zone/` is a Terraform module. Workload repositories call it as
`git::…/zava-ai-platform//agent-landing-zone?ref=agent-landing-zone/vX.Y.Z` (platform ADR-0090).

- The module declares provider **ranges** whose floors are the repository pins (azurerm `>= 4.81.0, < 5.0.0`,
  azapi `>= 2.13.0, < 3.0.0`, modtm, random, time), like `zava-platform/modules/subnet-baseline`. The
  consuming root pins exactly and commits `.terraform.lock.hcl` (platform ADR-0016, ADR-0060), so Renovate
  can bump a root without waiting for a new template tag.
- `examples/ska` is the reference root (exact pins, lock file for linux_amd64, darwin_arm64, darwin_amd64,
  windows_amd64) and shows how `zava-staff-knowledge-assistant` calls the module.
- Shared modules (`naming`, `tags`, `subnet-baseline`) are referenced by relative path
  `../../zava-platform/modules/<name>` while all repositories live side by side; each becomes a
  `?ref=modules/<name>/vX.Y.Z` git source when `zava-platform` is a repository (platform ADR-0089).
- Every behaviour is covered by `terraform test` with mock providers (module: 23 runs, example: 3 runs).

### Consequences

- Good: One implementation for every agent workload; roots control exact versions.
- Bad: Relative module paths must be rewritten to git sources before the first tag; the module and example are only mock-tested until a dev apply.
