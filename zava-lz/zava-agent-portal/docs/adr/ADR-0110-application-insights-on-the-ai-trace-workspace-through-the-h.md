# ADR-0110: Application Insights on the AI trace workspace through the hub AMPLS

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — monitoring |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0027: AI trace workspace per environment in the gateway subscriptions](../../../zava-ai-platform/docs/adr/ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md)<br>[ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](../../../zava-ai-platform/docs/adr/ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md)<br>[platform ADR-0046: Hub Azure Monitor Private Link Scope with private ingestion](../../../zava-platform/docs/adr/ADR-0046-hub-azure-monitor-private-link-scope-with-private-ingestion.md)<br>[platform ADR-0123: Rights outside a landing zone's subscription are declared in its definition and granted by vending](../../../zava-platform/docs/adr/ADR-0123-cross-landing-zone-access-granted-by-vending.md) |

## Context and problem statement

The backend needs request and dependency telemetry. Anything that could carry prompt content belongs in the
environment's 30-day AI trace workspace (ai-platform ADR-0027); landing zones ingest privately through the hub
AMPLS (platform ADR-0046), as the agent landing zone does.

## Considered options

- **Workspace-based App Insights on `log-aigw-trace-<env>-eus2-001`, joined to the hub AMPLS** (chosen)
- **App Insights on the central workspace**
- **A portal workspace**

## Decision outcome

Chosen option: **Workspace-based App Insights on `log-aigw-trace-<env>-eus2-001`, joined to the hub AMPLS**.

- `appi-portal-<env>-eus2-001`: workspace `log-aigw-trace-<env>-eus2-001` (gateway subscription, found by name),
  local authentication off, internet ingestion off, internet query on, 30 days, 0.5 GB daily cap.
- Scoped resource in `ampls-hub-eus2-001` (sub-platform) via AzAPI; needs vending `access.hub_ampls` and
  `access.trace_workspace: aigw` for the portal (hand-over).
- The backend exports with OpenTelemetry (azure-monitor-opentelemetry) and its identity (*Monitoring Metrics
  Publisher*); FastAPI is instrumented explicitly, `/healthz` excluded; no bodies or headers recorded.
- No browser telemetry in the SPA (public ingestion is off, and it keeps client data out).

### Consequences

- Good: Same pattern as the agent landing zone; 30-day retention for anything sensitive.
- Good: Entra-only, private ingestion.
- Bad: No front-end telemetry.
- Bad: Telemetry stops if the AMPLS is torn down while the portal runs.
