# ADR-0002: Static Web Apps for the SPA with a backend API

| | |
|---|---|
| Status | Accepted — amended by [portal ADR-0007: Portal backend in Container Apps inside a vended portal spoke](ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md) |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Related | [portal ADR-0003: Public portal through Static Web Apps with Entra sign-in](ADR-0003-public-portal-through-static-web-apps-with-entra-sign-in.md) |

## Context and problem statement

Hosting options: Static Web Apps + API, Container Apps, App Service.

## Considered options

- **Static Web Apps + API** (chosen) — SPA on Static Web Apps (Standard); backend API in Container Apps
- **Container Apps**
- **App Service**

## Decision outcome

Chosen option: **Static Web Apps + API**.

The SPA is hosted on Azure Static Web Apps (Standard). A backend API in Container Apps calls agents through the gateway.

### Consequences

- Good: Managed static hosting with built-in auth.
- Bad: The backend in an Online landing zone must reach the internal gateway.

## Open follow-ups (not decided here)

- Resolved: Backend networking to the internal gateway — OD-13. (OD-13 → [portal ADR-0007: Portal backend in Container Apps inside a vended portal spoke](ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md))
