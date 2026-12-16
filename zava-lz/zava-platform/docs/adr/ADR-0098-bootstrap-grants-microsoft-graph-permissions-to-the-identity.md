# ADR-0098: Bootstrap grants Microsoft Graph permissions to the identity layer

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0104: Identity stack assigns app roles through ownership, not AppRoleAssignment.ReadWrite.All](ADR-0104-identity-stack-assigns-app-roles-through-ownership-not-appro.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |

## Context and problem statement

The identity stack creates groups and app registrations.

## Considered options

- **Bootstrap grants them** (chosen)
- **You grant them by hand**

## Decision outcome

Chosen option: **Bootstrap grants them**.

Bootstrap assigns Graph application permissions: identity apply → `Application.ReadWrite.OwnedBy`, `Group.Create`, `User.ReadBasic.All`; identity plan → `Application.Read.All`, `Group.Read.All`, `User.ReadBasic.All`. Phase 1 is run by a Privileged Role Administrator or Global Administrator.

### Consequences

- Good: No manual consent steps.
- Bad: The person running bootstrap needs a highly privileged Entra role.

## Open follow-ups (not decided here)

- Resolved: Permission for app role assignments (`AppRoleAssignment.ReadWrite.All`) when the identity stack needs it — OD-49. (OD-49 → [platform ADR-0104: Identity stack assigns app roles through ownership, not AppRoleAssignment.ReadWrite.All](ADR-0104-identity-stack-assigns-app-roles-through-ownership-not-appro.md))
