# ADR-0105: Entra security groups use the persona names

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

The RBAC persona groups (platform ADR-0053) need display names and a type. CAF's identity design area recommends assigning Azure RBAC to groups, not users.

## Considered options

- **Exact persona names** (chosen)
- **AIC- prefix**
- **CAF-style sg- names**

## Decision outcome

Chosen option: **Exact persona names**.

Groups are named exactly as the personas (`Platform-Owners`, `Network-Ops`, …, `App-ska-Owners`, `App-ska-Devs`, `Agent-Portal-Users`). Security groups, not mail-enabled, not role-assignable (role-assignable groups need Entra ID P1).

### Consequences

- Good: Names match every document and ADR.
- Bad: No prefix to tell them apart from other tenant groups.
