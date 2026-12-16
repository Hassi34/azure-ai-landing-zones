# app/backend

FastAPI backend of the agent portal (portal ADR-0010, ADR-0101–0107, ADR-0118). Runs on Container Apps with a
user-assigned managed identity; every route is under `/api` (Static Web Apps linked backend), plus `/healthz`.

| Module | Role |
|---|---|
| `portal_api/settings.py` | Settings from environment variables (`PORTAL_*`, `AZURE_CLIENT_ID`, `APPLICATIONINSIGHTS_CONNECTION_STRING`) |
| `portal_api/auth.py` | Validates the user's v2 token for `app-portal-<env>` (`X-Portal-Authorization`, fallback `Authorization`) |
| `portal_api/obo.py`, `credentials.py` | On-behalf-of token for the gateway; client assertion from the managed identity |
| `portal_api/catalogue.py` | Agents from API Center (ARM), filtered by roles, endpoints only on the gateway host |
| `portal_api/gateway_key.py` | Contract key from the gateway Key Vault (cached, re-read after a 401) |
| `portal_api/a2a.py` | A2A 1.0 JSON-RPC client: `SendMessage`, `GetTask`, `ListTasks` |
| `portal_api/conversations.py` | Per-user conversation index (Cosmos DB, or in memory for tests) |
| `portal_api/routes.py`, `main.py`, `services.py`, `telemetry.py` | API, app factory, wiring, OpenTelemetry |

Dependencies: `requirements.in` (direct, exact) → `requirements.txt` (compiled, hashed, releases at least two
weeks old); `requirements-dev.in` → `requirements-dev.txt` (pytest, ruff).

```bash
python3.13 -m venv <outside OneDrive> && . <venv>/bin/activate
pip install --require-hashes -r requirements.txt -r requirements-dev.txt
ruff check . && ruff format --check . && pytest      # 61 tests, no network
```

The tests use fakes for Entra (locally signed tokens), the OBO client, API Center and an A2A agent
(`httpx.MockTransport`). A local run needs `PORTAL_CONVERSATION_STORE=memory`,
`PORTAL_GATEWAY_SUBSCRIPTION_KEY` and the other `PORTAL_*` values; real agent calls need Azure (the on-behalf-of
exchange requires the managed identity).
