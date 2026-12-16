# ADR-0096: DevOps spoke uses static 10.100.4.0/22

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0067: AVNM in Connectivity with platform, non-prod and prod IP pools](ADR-0067-avnm-in-connectivity-with-platform-non-prod-and-prod-ip-pool.md) |

## Context and problem statement

The DevOps spoke is created before AVNM exists.

## Considered options

- **Static 10.100.4.0/22** (chosen)
- **Create it in phase 2**

## Decision outcome

Chosen option: **Static 10.100.4.0/22**.

The DevOps spoke gets `10.100.4.0/22` (right after the hub) — agent pool subnet `10.100.4.0/24` delegated to `Microsoft.DevOpsInfrastructure/pools`, private endpoint subnet `10.100.5.0/26`. It is recorded as a static allocation when the AVNM platform pool is created.

### Consequences

- Good: Address known before AVNM exists.
- Bad: Must be registered in AVNM later to avoid overlap.
