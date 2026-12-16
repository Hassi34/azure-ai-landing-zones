# ADR-0044: Central Log Analytics workspace with per-application Application Insights

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0027: AI trace workspace per environment in the gateway subscriptions](../../../zava-ai-platform/docs/adr/ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](../../../zava-ai-platform/docs/adr/ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md)<br>[platform ADR-0045: 90 days interactive retention, 6 years long-term for audit data](ADR-0045-90-days-interactive-retention-6-years-long-term-for-audit-da.md) |

## Context and problem statement

Logs can be centralised or split per workload.

## Considered options

- **Central + per-app App Insights** (chosen) — central workspace in Management; App Insights per workload stored in it
- **Central + per-workload workspaces**
- **Single workspace for all**

## Decision outcome

Chosen option: **Central + per-app App Insights**.

One central Log Analytics workspace in the Management subscription receives platform, security and resource logs. Each workload has its own Application Insights resource stored in that workspace; app teams use resource-context RBAC.

### Consequences

- Good: Single query surface for platform and security.
- Bad: Conflicts with the dedicated AI trace workspace for content-bearing traces.

## Open follow-ups (not decided here)

- Resolved: Which workspace backs agent/gateway App Insights given content traces must go to the dedicated AI trace workspace — OD-10. (OD-10 → [ai-platform ADR-0027: AI trace workspace per environment in the gateway subscriptions](../../../zava-ai-platform/docs/adr/ADR-0027-ai-trace-workspace-per-environment-in-the-gateway-subscripti.md))
