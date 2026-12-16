# ADR-0027: AI trace workspace per environment in the gateway subscriptions

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Resolves | OD-10 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md)<br>[platform ADR-0044: Central Log Analytics workspace with per-application Application Insights](../../../zava-platform/docs/adr/ADR-0044-central-log-analytics-workspace-with-per-application-applica.md) |

## Context and problem statement

Content-bearing traces must not land in the central workspace.

## Considered options

- **Per env in gateway subs** (chosen)
- **One in Management**
- **Split telemetry**

## Decision outcome

Chosen option: **Per env in gateway subs**.

Each gateway subscription (dev, prod) hosts its environment's AI trace Log Analytics workspace, owned by AI-Platform-Ops. Application Insights of the gateway and of every agent landing zone bind to the trace workspace of their environment. Resource logs still go to the central workspace by policy.

### Consequences

- Good: Dev and prod traces separated; one owner.
- Bad: Agent landing zones depend on a workspace in another subscription.
