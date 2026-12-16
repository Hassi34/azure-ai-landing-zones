# ADR-0001: One shared agent portal, owned by the AI platform team

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Related | [portal ADR-0006: Portal calls agents through the AI gateway with the user's token](ADR-0006-portal-calls-agents-through-the-ai-gateway-with-the-user-s-t.md) |

## Context and problem statement

Users need a web app to consume agents. It can be one portal or one UI per app.

## Considered options

- **Shared agent portal** (chosen) — one portal listing the agents a user is entitled to
- **Per-application UI**

## Decision outcome

Chosen option: **Shared agent portal**.

A single-page web app (SPWA) in its own repository (`agent-portal/`), owned by `AI-Platform-Ops`, lists and opens the agents a user may use. Each agent stays in its own landing zone.

### Consequences

- Good: One user experience; app teams don't build UIs.
- Bad: The portal becomes a shared dependency for every agent team.
