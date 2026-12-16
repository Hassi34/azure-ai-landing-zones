# ADR-0069: Identity and Security subscriptions are governed placeholders

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-05 (open decisions in docs/architecture.md) |

## Context and problem statement

No domain controllers and no Sentinel leave little to host there.

## Considered options

- **Governed placeholders** (chosen)
- **Drop them**
- **Give Security a job**

## Decision outcome

Chosen option: **Governed placeholders**.

Both subscriptions exist with policy, RBAC and budgets but no resources, mirroring the hospital structure at zero cost.

### Consequences

- Good: Structure is ready for DCs or Sentinel later.
- Bad: Two empty subscriptions to manage.
