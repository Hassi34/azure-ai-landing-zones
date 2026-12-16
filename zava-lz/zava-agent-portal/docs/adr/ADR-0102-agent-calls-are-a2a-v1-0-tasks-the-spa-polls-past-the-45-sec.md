# ADR-0102: Agent calls are A2A v1.0 tasks the SPA polls past the 45-second proxy limit

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — agents |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0006: Portal calls agents through the AI gateway with the user's token](ADR-0006-portal-calls-agents-through-the-ai-gateway-with-the-user-s-t.md)<br>[portal ADR-0101: Backend ingress restricted by the Static Web Apps linked backend](ADR-0101-backend-ingress-restricted-by-the-static-web-apps-linked-bac.md)<br>[ai-platform ADR-0014: Govern MCP tools and A2A agents through the gateway and API Center](../../../zava-ai-platform/docs/adr/ADR-0014-govern-mcp-tools-and-a2a-agents-through-the-gateway-and-api.md) |

## Context and problem statement

Agents are published through the gateway as A2A APIs (portal ADR-0006, ai-platform ADR-0014). A2A 1.0
(released March 2026) uses JSON-RPC methods `SendMessage`, `GetTask` and `ListTasks` and an `A2A-Version`
header. An agent answer can take longer than the 45 seconds Static Web Apps allows a proxied request.

## Considered options

- **`SendMessage` with `returnImmediately`, short server-side wait, then SPA polling of `GetTask`** (chosen)
- **Blocking `SendMessage` (fails beyond 45 s)**
- **Streaming (`SendStreamingMessage`, SSE)**

## Decision outcome

Chosen option: **`SendMessage` with `returnImmediately`, short server-side wait, then SPA polling of `GetTask`**.

- The backend sends `SendMessage` (role `ROLE_USER`, text part, the conversation's `contextId`, and the
  `taskId` only while the task is `TASK_STATE_INPUT_REQUIRED`/`AUTH_REQUIRED`) with
  `configuration.returnImmediately = true`, headers `Authorization: Bearer <OBO token>`, `api-key: <contract
  key>`, `A2A-Version: 1.0`.
- It polls `GetTask` for up to `PORTAL_AGENT_WAIT_SECONDS` (25 s) inside the request; a task still running is
  returned as `pending` and the SPA polls `GET /api/conversations/{id}/tasks/{taskId}` every 2 s (up to about
  five minutes). A direct `message` result counts as completed. Each HTTP call has a 40 s timeout.
- Answers are read from the task's status message and artifacts (text parts).
- Errors map to clear HTTP statuses: gateway 401 → 502 (and the cached key is dropped), 403 → 403, 429 → 429,
  timeout → 504, JSON-RPC errors → 502.

### Consequences

- Good: Works for slow agents without holding a connection past the proxy limit.
- Good: Plain JSON over HTTPS: logged and limited by the gateway's per-request policies (ai-platform A2A usage fragment).
- Bad: No token streaming in the UI.
- Bad: **Unverified:** the staff knowledge assistant's agent API isn't published yet; its A2A version and support for `returnImmediately`/`ListTasks` must be checked when it is.
