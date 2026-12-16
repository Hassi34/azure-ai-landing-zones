# ADR-0058: Short codes for regions, workloads and subscriptions

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0081: No environment suffix for single-purpose subscriptions](ADR-0081-no-environment-suffix-for-single-purpose-subscriptions.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-22 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0020: CAF naming with a short suffix only where uniqueness requires](ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md) |

## Context and problem statement

The naming convention needed region abbreviations, workload short names and subscription display names.

## Considered options

- **Short codes** (chosen)
- **Longer names**

## Decision outcome

Chosen option: **Short codes**.

| Kind | Codes |
|---|---|
| Regions | `eus2` (East US 2), `cus` (Central US) |
| Workloads | `hub`, `mgmt`, `devops`, `aigw` (AI gateway), `ska` (staff knowledge assistant), `portal` |
| Subscriptions | `sub-<workload>-<env>`, e.g. `sub-aigw-prod` |

Names for subscriptions that don't belong to one environment (platform subscriptions, portal, canary)
are not decided here.

### Consequences

- Good: Short names stay within Azure length limits.
- Bad: Codes need a lookup table for newcomers.

## Open follow-ups (not decided here)

- Resolved: Names for the platform, portal and canary subscriptions — OD-47. (OD-47 → [platform ADR-0081: No environment suffix for single-purpose subscriptions](ADR-0081-no-environment-suffix-for-single-purpose-subscriptions.md))
