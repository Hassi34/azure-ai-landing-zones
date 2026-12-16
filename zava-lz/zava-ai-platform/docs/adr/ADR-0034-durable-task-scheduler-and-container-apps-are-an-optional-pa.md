# ADR-0034: Durable Task Scheduler and Container Apps are an optional pair

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Resolves | OD-25 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0018: Default components of the agent landing zone template](ADR-0018-default-components-of-the-agent-landing-zone-template.md)<br>[ai-platform ADR-0019: Agents run in Foundry: managed agents and Hosted Agents](ADR-0019-agents-run-in-foundry-managed-agents-and-hosted-agents.md) |

## Context and problem statement

Durable Task workers need compute; Container Apps is off by default.

## Considered options

- **Optional pair** (chosen)
- **Both on by default**
- **No DTS**

## Decision outcome

Chosen option: **Optional pair**.

Durable Task Scheduler is off by default. A workload that needs durable workflows (e.g. human approval) enables both Durable Task Scheduler and the Container Apps environment that runs its workers.

### Consequences

- Good: No idle workflow infrastructure in workloads that don't need it.
- Bad: Human-in-the-loop workflows need the extra pair switched on.
