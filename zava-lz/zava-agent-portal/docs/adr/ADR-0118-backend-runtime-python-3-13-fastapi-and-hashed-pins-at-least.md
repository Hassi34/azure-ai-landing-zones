# ADR-0118: Backend runtime: Python 3.13, FastAPI and hashed pins at least two weeks old

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — backend |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0010: React + TypeScript SPA with a Python FastAPI backend](ADR-0010-react-typescript-spa-with-a-python-fastapi-backend.md)<br>[platform ADR-0016: Exact version pins per repository with automated upgrade PRs](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md) |

## Context and problem statement

portal ADR-0010 chose Python FastAPI. Versions, packaging and settings were open.

## Considered options

- **Python 3.13 slim image, FastAPI + uvicorn, httpx, MSAL, azure SDKs; compiled, hashed requirements** (chosen)
- **Poetry/uv project packaging**

## Decision outcome

Chosen option: **Python 3.13 slim image, FastAPI + uvicorn, httpx, MSAL, azure SDKs; compiled, hashed requirements**.

- `requirements.in` lists direct dependencies at exact versions; `requirements.txt` is compiled with every
  transitive version and hash (`uv pip compile --generate-hashes --exclude-newer <date>`), using only releases at
  least two weeks old; the image installs it with `--require-hashes --no-deps`. Same for `requirements-dev.txt`
  (pytest, ruff) and the frontend (`npm install --before=<date>`, exact versions, `package-lock.json`).
- `aiohttp` is pinned explicitly: it is the transport of the async Azure SDK clients.
- Settings are environment variables (`PORTAL_*`, plus `AZURE_CLIENT_ID` and
  `APPLICATIONINSIGHTS_CONNECTION_STRING`), validated at start by pydantic-settings; none is secret.
- The image runs as UID 10001, uvicorn on port 8000 behind the Container Apps proxy; no OpenAPI or docs
  endpoints on the public route.

### Consequences

- Good: Reproducible, tamper-evident builds; a brand-new compromised release can't slip in.
- Bad: Security fixes newer than two weeks need a deliberate exception (recompile with a later date).
