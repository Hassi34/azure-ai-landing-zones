# ADR-0005: Portal sign-in limited to a group; agents shown by app role

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0107: Direct user assignments instead of group assignment on Entra ID Free](../../../zava-platform/docs/adr/ADR-0107-direct-user-assignments-instead-of-group-assignment-on-entra.md) |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0051: Entra groups and app registrations in a separate identity stack](../../../zava-platform/docs/adr/ADR-0051-entra-groups-and-app-registrations-in-a-separate-identity-st.md) |

## Context and problem statement

Who may sign in to the public portal.

## Considered options

- **Tenant users in a group** (chosen) — Agent-Portal-Users; agents shown by app roles
- **Any tenant user**
- **Also external guests**

## Decision outcome

Chosen option: **Tenant users in a group**.

Only members of the `Agent-Portal-Users` Entra group can sign in (assignment required on the portal's enterprise app). Each agent's visibility and use depend on the user's app roles.

### Consequences

- Good: Explicit access list.
- Bad: Group and app-role administration for every agent.
