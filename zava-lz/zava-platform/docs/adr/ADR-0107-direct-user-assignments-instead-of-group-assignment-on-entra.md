# ADR-0107: Direct user assignments instead of group assignment on Entra ID Free

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0112: App role assignments live in an admin-run Terraform root](ADR-0112-app-role-assignments-live-in-an-admin-run-terraform-root.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [portal ADR-0005: Portal sign-in limited to a group; agents shown by app role](../../../zava-agent-portal/docs/adr/ADR-0005-portal-sign-in-limited-to-a-group-agents-shown-by-app-role.md) |

## Context and problem statement

Entra ID Free can't assign groups to enterprise apps or app roles (needs P1/P2). The portal requires assignment for `Agent-Portal-Users`, and gateway app roles only reach users through assignment.

## Considered options

- **Direct user assignments** (chosen)
- **App checks groups**
- **Buy P1 for users**

## Decision outcome

Chosen option: **Direct user assignments**.

The members of `Agent-Portal-Users` (one list in the tfvars) are each assigned directly to the portal app and to the gateway's `Agent.Invoke` role in the same environment. The group stays the single source of the list; switching to group assignment later needs only P1, not a redesign.

### Consequences

- Good: No licence cost; the design stays role-based.
- Bad: One assignment per user per app.
