# ADR-0104: Identity stack assigns app roles through ownership, not AppRoleAssignment.ReadWrite.All

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0112: App role assignments live in an admin-run Terraform root](ADR-0112-app-role-assignments-live-in-an-admin-run-terraform-root.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-49 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0098: Bootstrap grants Microsoft Graph permissions to the identity layer](ADR-0098-bootstrap-grants-microsoft-graph-permissions-to-the-identity.md) |

## Context and problem statement

The identity stack must assign app roles (e.g. `Model.Invoke` on the AI gateway app; the portal app to
`Agent-Portal-Users`). `AppRoleAssignment.ReadWrite.All` works for any app but is a documented path to
Global Administrator. Microsoft's Graph documentation lists `Application.ReadWrite.OwnedBy` among the
permissions accepted for assigning app roles on a service principal.

## Considered options

- **Rely on ownership** (chosen)
- **AppRoleAssignment.ReadWrite.All**
- **Assign by hand**

## Decision outcome

Chosen option: **Rely on ownership**.

The identity stack creates the gateway and portal app registrations and their service principals, so it owns them, and assigns their app roles with `Application.ReadWrite.OwnedBy`. No `AppRoleAssignment.ReadWrite.All`. The first real run confirms it; if it fails, the fallback is a decision between the two other options.

### Consequences

- Good: No tenant-wide escalation path for a pipeline identity.
- Bad: Only works for apps the identity stack owns; unconfirmed until the first run.
