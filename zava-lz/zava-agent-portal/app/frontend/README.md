# app/frontend

The agent portal SPA (portal ADR-0010, ADR-0113): React 19, TypeScript 7, Vite 8, MSAL Browser 5,
React Router 8. Pages: agents (`/`), chat (`/conversations/:id`, polls long agent tasks), history (`/history`).

- `src/config.ts` — `/config.json` at start (written per environment at deploy time; `mockApi` only on localhost).
- `src/auth.ts` — MSAL redirect sign-in to `app-portal-<env>`, silent token renewal.
- `src/api/client.ts` — API client (token in `X-Portal-Authorization`); `src/api/mockApi.ts` — in-browser fake.
- `public/staticwebapp.config.json` — SPA fallback, built-in `/.auth` providers off, CSP and security headers.

Versions are exact, from releases at least two weeks old (`npm install --before=<date>`); `package-lock.json`
is committed. Install and build in a copy outside OneDrive:

```bash
npm ci && npm run typecheck && npm test && npm run build    # 29 Vitest tests
```

Local UI work without Azure: set `"mockApi": true` in `public/config.json` (not committed that way) and run
`npm run dev`.
