# ADR-0046: Hub Azure Monitor Private Link Scope with private ingestion

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0071: AMPLS ingestion Open first, then PrivateOnly; query Open](ADR-0071-ampls-ingestion-open-first-then-privateonly-query-open.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0044: Central Log Analytics workspace with per-application Application Insights](ADR-0044-central-log-analytics-workspace-with-per-application-applica.md)<br>[platform ADR-0039: Central private DNS with Private DNS Resolver and policy-created records](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md) |

## Context and problem statement

Telemetry can travel privately via AMPLS. The gateway's usage export reads the workspace through Resource Manager, so the workspace must keep public query enabled.

## Considered options

- **Hub AMPLS, private ingestion** (chosen) — one AMPLS in the hub; workloads join it; public query kept
- **Public, Entra-auth only**

## Decision outcome

Chosen option: **Hub AMPLS, private ingestion**.

One AMPLS in the hub serves all landing zones (one scope per DNS). Workspaces and App Insights accept ingestion privately; the central workspace keeps public query enabled for the gateway usage export.

### Consequences

- Good: Telemetry stays on the private network.
- Bad: Query remains public (Entra-authenticated); joining the scope needs Monitoring Contributor for workload apply identities.

## Open follow-ups (not decided here)

- Resolved: AMPLS access mode (Open vs PrivateOnly) and Azure Monitor DNS zones — OD-17. (OD-17 → [platform ADR-0071: AMPLS ingestion Open first, then PrivateOnly; query Open](ADR-0071-ampls-ingestion-open-first-then-privateonly-query-open.md))
