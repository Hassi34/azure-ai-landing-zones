# ADR-0064: Accept no sign-in logs in the audit trail on Entra ID Free

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-15 (open decisions in docs/architecture.md) |

## Context and problem statement

Entra sign-in log export needs P1/P2; Free tenants export audit logs only.

## Considered options

- **Accept the gap** (chosen)
- **Buy P1 for lab users**
- **P2 trial**

## Decision outcome

Chosen option: **Accept the gap**.

Zava stays on Entra ID Free. The audit trail uses Entra audit logs, gateway caller identity, usage events and traces. Sign-in log export is documented as a hospital requirement (P1/P2).

### Consequences

- Good: No licence cost.
- Bad: No sign-in evidence (who signed in, from where) in the 6-year trail.
