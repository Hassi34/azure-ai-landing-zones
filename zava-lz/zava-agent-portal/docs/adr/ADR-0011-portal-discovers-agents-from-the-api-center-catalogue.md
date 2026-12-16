# ADR-0011: Portal discovers agents from the API Center catalogue

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |

## Context and problem statement

The portal must know which agents exist and which a user may use (part of OD-39).

## Considered options

- **API Center catalogue** (chosen)
- **Portal configuration**
- **Gateway products**

## Decision outcome

Chosen option: **API Center catalogue**.

Agents are registered as A2A APIs in API Center (gateway ADR-0014). The portal backend reads the catalogue and shows each user only the agents their app roles allow.

### Consequences

- Good: New agents appear without a portal change.
- Bad: API Center entries need the metadata the portal relies on (role, description).
