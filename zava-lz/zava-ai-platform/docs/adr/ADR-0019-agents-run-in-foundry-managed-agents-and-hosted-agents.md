# ADR-0019: Agents run in Foundry: managed agents and Hosted Agents

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0034: Durable Task Scheduler and Container Apps are an optional pair](ADR-0034-durable-task-scheduler-and-container-apps-are-an-optional-pa.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0018: Default components of the agent landing zone template](ADR-0018-default-components-of-the-agent-landing-zone-template.md)<br>[ai-platform ADR-0025: Private container registry per landing zone](ADR-0025-private-container-registry-per-landing-zone.md) |

## Context and problem statement

Agents could run in Foundry (managed or Hosted Agents) or as containers in Azure Container Apps.

## Considered options

- **Foundry managed agents** (chosen) — declarative/prompt agents run by Foundry Agent Service
- **Foundry Hosted Agents** (chosen) — own agent code in containers, run by Foundry
- **Azure Container Apps**

## Decision outcome

Chosen option: **Foundry managed agents + Foundry Hosted Agents**.

The template supports both Foundry hosting options; each workload picks per agent. The Container Apps environment is an optional toggle, off by default, for workloads that need custom containers (e.g. MCP servers).

### Consequences

- Good: No agent compute to operate.
- Bad: Hosted Agents feature maturity and private-network support must be tracked.
