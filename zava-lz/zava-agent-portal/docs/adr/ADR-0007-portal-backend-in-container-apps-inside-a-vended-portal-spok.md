# ADR-0007: Portal backend in Container Apps inside a vended portal spoke

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0086: Portal subscription gets two spokes: dev from non-prod, prod from prod](../../../zava-platform/docs/adr/ADR-0086-portal-subscription-gets-two-spokes-dev-from-non-prod-prod-f.md) |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Resolves | OD-13 (open decisions in docs/architecture.md) |
| Amends | [portal ADR-0002: Static Web Apps for the SPA with a backend API](ADR-0002-static-web-apps-for-the-spa-with-a-backend-api.md)<br>[platform ADR-0041: Internal-only workloads, except the public agent portal](../../../zava-platform/docs/adr/ADR-0041-internal-only-workloads-except-the-public-agent-portal.md) |

## Context and problem statement

Static Web Apps can't join a VNet, but the gateway is internal-only.

## Considered options

- **Backend ACA in a portal spoke** (chosen)
- **Front Door Premium + Private Link**
- **Public gateway endpoint for portal**

## Decision outcome

Chosen option: **Backend ACA in a portal spoke**.

The portal subscription gets a vended spoke. The backend runs in a VNet-integrated Container Apps environment with public ingress restricted to the Static Web App and Entra-authenticated callers; its egress goes through the hub firewall to the internal gateway.

### Consequences

- Good: Gateway stays internal; no Front Door cost.
- Bad: The backend has a public ingress endpoint (restricted).
