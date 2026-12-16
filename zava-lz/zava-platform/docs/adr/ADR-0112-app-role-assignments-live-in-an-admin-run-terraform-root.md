# ADR-0112: App role assignments live in an admin-run Terraform root

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0104: Identity stack assigns app roles through ownership, not AppRoleAssignment.ReadWrite.All](ADR-0104-identity-stack-assigns-app-roles-through-ownership-not-appro.md)<br>[platform ADR-0107: Direct user assignments instead of group assignment on Entra ID Free](ADR-0107-direct-user-assignments-instead-of-group-assignment-on-entra.md) |

## Context and problem statement

ADR-0104 assumed `Application.ReadWrite.OwnedBy` lets the identity pipeline assign app roles on apps it
owns. Microsoft's page for `POST /servicePrincipals/{id}/appRoleAssignedTo` lists only
`AppRoleAssignment.ReadWrite.All` (with `Application.Read.All`) or `Application.ReadWrite.All` for
application permissions — both allow a pipeline identity to escalate to Global Administrator. The Microsoft
AI gateway repo has a person run `entra-setup` for the same reason.

## Considered options

- **Admin-run Terraform root** (chosen)
- **AppRoleAssignment.ReadWrite.All on the pipeline**
- **Application.ReadWrite.All on the pipeline**

## Decision outcome

Chosen option: **Admin-run Terraform root**.

- `identity/` (pipeline, `Application.ReadWrite.OwnedBy` + `Group.Create` + `User.ReadBasic.All`):
  groups, membership, app registrations, service principals, scopes, pre-authorizations, federated
  credentials.
- `identity/assignments/` (run locally by an administrator with their own Entra sign-in): every app role
  assignment — `Agent-Portal-Users` members to the portal apps and to the gateway `Agent.Invoke` role,
  and service principals (agents, managed identities) to gateway roles. State in the identity state
  account (container `prod`, key `assignments.tfstate`); bootstrap grants the operator access to it.
- Re-run `identity/assignments/` after changing `Agent-Portal-Users` membership or adding an agent.

### Consequences

- Good: No pipeline identity can escalate privileges.
- Good: Assignments are still code, reviewed and repeatable.
- Bad: A manual run is needed for every access change.
