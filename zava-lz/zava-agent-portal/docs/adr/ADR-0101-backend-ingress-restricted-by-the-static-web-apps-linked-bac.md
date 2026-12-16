# ADR-0101: Backend ingress restricted by the Static Web Apps linked backend

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — network |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0007: Portal backend in Container Apps inside a vended portal spoke](ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md)<br>[portal ADR-0002: Static Web Apps for the SPA with a backend API](ADR-0002-static-web-apps-for-the-spa-with-a-backend-api.md)<br>[portal ADR-0003: Public portal through Static Web Apps with Entra sign-in](ADR-0003-public-portal-through-static-web-apps-with-entra-sign-in.md)<br>[platform ADR-0041: Internal-only workloads, except the public agent portal](../../../zava-platform/docs/adr/ADR-0041-internal-only-workloads-except-the-public-agent-portal.md) |

## Context and problem statement

portal ADR-0007 gives the backend public ingress "restricted to the Static Web App and Entra-authenticated
callers" and leaves the mechanism open. Static Web Apps has no fixed outbound addresses, so IP restrictions
can't name it; CORS only constrains browsers.

## Considered options

- **Static Web Apps "bring your own API": the container app as linked backend** (chosen)
- **Direct calls from the SPA with CORS + Container Apps authentication**
- **Front Door Premium + Private Link (production design, portal ADR-0003)**

## Decision outcome

Chosen option: **Static Web Apps "bring your own API": the container app as linked backend**.

- `azapi_resource.linked_backend` (`Microsoft.Web/staticSites/linkedBackends@2024-11-01`) links the
  container app to the Static Web App (Standard). Requests to `/api/*` on the Static Web App are proxied to
  the same path on the container app, and Azure adds the identity provider *Azure Static Web Apps (Linked)*
  to the container app, which admits only traffic proxied by that Static Web App. The link owns the container
  app's `authConfigs`; Terraform doesn't manage them.
- Every route of the backend is under `/api` (health: `/healthz`, used by probes only).
- The "Entra" half is in the code: the backend validates the user's v2 access token for `app-portal-<env>`
  (signature, issuer, audience, tenant, expiry, `access_as_user` scope) on every request.
- Static Web Apps uses the `Authorization` header for its own token to the linked backend, so the SPA sends
  the user's token in `X-Portal-Authorization` (configurable; the backend falls back to `Authorization`).
- The SPA calls `/api` on its own origin: no CORS configuration anywhere.
- The Container Apps environment is external (Static Web Apps can't reach network-isolated backends); its
  subnet NSG allows HTTPS 443/31443 from Internet as Microsoft's NSG table requires (portal ADR-0117).

### Consequences

- Good: Microsoft's documented way to put an API behind a Static Web App; no extra cost on Standard.
- Good: Two independent checks: the platform's linked identity provider and the app's own token validation.
- Bad: **Unverified:** whether Static Web Apps forwards the custom `X-Portal-Authorization` header unchanged (Microsoft's pages don't say). First check after the first deployment; fallback: SPA → backend directly with CORS and Container Apps authentication (a new ADR).
- Bad: Static Web Apps ends proxied requests after 45 seconds (portal ADR-0102 works around it).
- Bad: Unlinking leaves the identity provider on the container app; remove it by hand if the link is ever removed.
