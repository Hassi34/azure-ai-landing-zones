# ADR-0053: Full RBAC persona model with ALZ custom roles

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0051: Entra groups and app registrations in a separate identity stack](ADR-0051-entra-groups-and-app-registrations-in-a-separate-identity-st.md)<br>[platform ADR-0007: Simulate separate teams; assume a greenfield, cloud-only hospital](ADR-0007-simulate-separate-teams-assume-a-greenfield-cloud-only-hospi.md) |

## Context and problem statement

RBAC is designed as if separate teams existed.

## Considered options

- **Accept full model** (chosen) — all groups and ALZ custom roles, created by the identity stack
- **Trim for the lab**

## Decision outcome

Chosen option: **Accept full model**.

Entra groups: `Platform-Owners`, `Platform-Contributors`, `Network-Ops`, `Security-Ops`,
`AI-Platform-Ops`, `App-<name>-Owners`, `App-<name>-Devs`, `FinOps-Readers`, `Auditors`, assigned at
management group or subscription scope. ALZ custom roles (Application Owner, Network Management,
Security Operations, Subscription Owner) are deployed and used where they fit.

### Consequences

- Good: Reusable at the hospital as-is.
- Bad: Many groups for one person; assignments must be tested for each persona.
