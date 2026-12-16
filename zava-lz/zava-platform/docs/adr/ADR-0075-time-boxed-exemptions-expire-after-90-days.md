# ADR-0075: Time-boxed exemptions expire after 90 days

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-26 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0032: Resolve policy conflicts with narrow exemptions managed as code](ADR-0032-resolve-policy-conflicts-with-narrow-exemptions-managed-as-c.md) |

## Context and problem statement

Expiry period for time-boxed exemptions.

## Considered options

- **90 days, renew by PR** (chosen)
- **180 days**
- **1 year**

## Decision outcome

Chosen option: **90 days, renew by PR**.

Time-boxed exemptions (e.g. shared-key storage for the usage Logic App) expire after 90 days and are renewed only by PR.

### Consequences

- Good: Quarterly review of every waiver.
- Bad: Renewal PRs every quarter.
