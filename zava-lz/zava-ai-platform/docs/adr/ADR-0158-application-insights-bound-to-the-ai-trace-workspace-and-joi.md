# ADR-0158: Application Insights bound to the AI trace workspace and joined to the hub AMPLS

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0010: anonymised traces 30 days<br>ai-platform ADR-0027: AI trace workspace per environment<br>platform ADR-0071: AMPLS Open first |

## Context and problem statement

Agent traces carry (anonymised) content and must go to the environment's AI trace workspace, not the central workspace.

## Considered options

- **Workspace-based App Insights on the trace workspace, AMPLS scoped resource, Foundry connection** (chosen)
- **App Insights on the central workspace**

## Decision outcome

Chosen option: **Workspace-based App Insights on the trace workspace, AMPLS scoped resource, Foundry connection**.

`appi-<wl>-<env>-eus2-001` (AVM) uses the AI trace workspace of its environment, local auth off (senders use
Entra; project and workload identities get Monitoring Metrics Publisher), 30-day retention, 1 GB/day cap, and
joins the hub AMPLS as a scoped resource. Internet ingestion and query stay on while the AMPLS is in Open
mode (platform ADR-0071) and because Foundry emits prompt-agent traces from its managed plane. An account-level
`AppInsights` connection (shared to all projects) enables Foundry tracing.

### Consequences

- Good: Traces stay out of the central workspace and are readable by AI-Platform-Ops and Auditors.
- Bad: The apply identity needs rights on the trace workspace (link) and the AMPLS (scoped resource) in other subscriptions.
