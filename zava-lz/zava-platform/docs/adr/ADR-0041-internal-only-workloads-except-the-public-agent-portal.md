# ADR-0041: Internal-only workloads, except the public agent portal

| | |
|---|---|
| Status | Accepted — amended by [portal ADR-0007: Portal backend in Container Apps inside a vended portal spoke](../../../zava-agent-portal/docs/adr/ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [portal ADR-0003: Public portal through Static Web Apps with Entra sign-in](../../../zava-agent-portal/docs/adr/ADR-0003-public-portal-through-static-web-apps-with-entra-sign-in.md) |

## Context and problem statement

Apps could be internal-only or internet-facing. A later decision made the agent portal public.

## Considered options

- **Internal only** (chosen) — all apps Corp/private
- **Some public apps**
- **Internal via App Gateway**

## Decision outcome

Chosen option: **Internal only**.

Workloads are internal-only (private endpoints, no public ingress). The single exception is the agent
portal, which is public through Azure Static Web Apps with Entra sign-in and lives in the Online
landing zone (see agent-portal ADRs).

### Consequences

- Good: Minimal attack surface.
- Bad: The public portal must reach an internal gateway — OD-13.
