# ADR-0113: SPA: MSAL redirect sign-in, runtime config.json and a locked-down Static Web App

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — frontend |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0010: React + TypeScript SPA with a Python FastAPI backend](ADR-0010-react-typescript-spa-with-a-python-fastapi-backend.md)<br>[portal ADR-0005: Portal sign-in limited to a group; agents shown by app role](ADR-0005-portal-sign-in-limited-to-a-group-agents-shown-by-app-role.md)<br>[portal ADR-0101: Backend ingress restricted by the Static Web Apps linked backend](ADR-0101-backend-ingress-restricted-by-the-static-web-apps-linked-bac.md)<br>[portal ADR-0003: Public portal through Static Web Apps with Entra sign-in](ADR-0003-public-portal-through-static-web-apps-with-entra-sign-in.md) |

## Context and problem statement

portal ADR-0010 chose React + TypeScript (Vite) with MSAL. Open: sign-in flow, how one build gets each
environment's IDs, and the Static Web App configuration.

## Considered options

- **MSAL Browser redirect flow; `/config.json` written at deploy; built-in `/.auth` providers off** (chosen)
- **Static Web Apps built-in authentication**
- **Build-time Vite variables per environment**

## Decision outcome

Chosen option: **MSAL Browser redirect flow; `/config.json` written at deploy; built-in `/.auth` providers off**.

- `@azure/msal-browser` directly (no msal-react): authority `https://login.microsoftonline.com/<tenant>`,
  redirect URI = the site's origin + `/`, `sessionStorage` cache, scope `api://<app-portal client ID>/access_as_user`;
  silent token renewal, redirect on `InteractionRequiredAuthError`. Built-in Static Web Apps authentication can't
  give the backend a token to exchange on-behalf-of.
- `/config.json` (tenant, client ID, scope, API base `/api`, token header) is written by the deploy stage from
  `terraform output spa_config`, so one build serves both environments. A mock API mode exists for UI work and
  is refused anywhere but localhost.
- `staticwebapp.config.json`: `/.auth/login/{aad,github,twitter}` → 404, SPA fallback, `config.json` not cached,
  security headers (CSP `default-src 'self'` with login.microsoftonline.com for connect/frame, `frame-ancestors
  'none'`, nosniff, HSTS, referrer and permissions policies).
- Pages: agents (from the backend), chat (with task polling), history (with delete). A banner reminds users the
  lab holds synthetic data only.

### Consequences

- Good: Build once, deploy many.
- Good: Strict CSP: no inline scripts or styles.
- Bad: The bundle is about 530 kB (150 kB gzipped), mostly MSAL.
