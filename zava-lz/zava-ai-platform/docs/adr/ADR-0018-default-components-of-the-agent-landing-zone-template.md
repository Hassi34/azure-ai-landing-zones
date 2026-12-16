# ADR-0018: Default components of the agent landing zone template

| | |
|---|---|
| Status | Accepted — amended by [ai-platform ADR-0033: Agent conversations live in the Agent Service store; no extra conversation Cosmos DB](ADR-0033-agent-conversations-live-in-the-agent-service-store-no-extra.md)<br>[ai-platform ADR-0034: Durable Task Scheduler and Container Apps are an optional pair](ADR-0034-durable-task-scheduler-and-container-apps-are-an-optional-pa.md) |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0019: Agents run in Foundry: managed agents and Hosted Agents](ADR-0019-agents-run-in-foundry-managed-agents-and-hosted-agents.md)<br>[ai-platform ADR-0020: One Foundry account per application landing zone](ADR-0020-one-foundry-account-per-application-landing-zone.md) |

## Context and problem statement

The template can include Foundry/Agent Service, retrieval, application runtime and workflow/data components.

## Considered options

- **Foundry + Agent Service standard setup** (chosen) — BYO Storage, Cosmos DB, AI Search; network injection into the agent subnet
- **Retrieval stack** (chosen) — AI Search / Foundry IQ + Storage
- **App runtime** (chosen) — private ACR, App Configuration, Key Vault (Container Apps optional)
- **Workflow + data extras** (chosen) — Durable Task Scheduler, Cosmos DB for conversation history, optional PostgreSQL

## Decision outcome

Chosen option: **Foundry + Agent Service standard setup + Retrieval stack + App runtime + Workflow + data extras**.

All four groups are in the template by default: Foundry account and project with Agent Service standard
setup; AI Search / Foundry IQ and document storage; private ACR, App Configuration and Key Vault;
Durable Task Scheduler and Cosmos DB for conversation history. PostgreSQL and the Container Apps
environment are optional and off by default.

### Consequences

- Good: Every workload starts with the full private agent stack.
- Bad: Higher baseline cost per landing zone.

## Open follow-ups (not decided here)

- Resolved: Whether conversation history shares the Agent Service Cosmos DB account — OD-24. (OD-24 → [ai-platform ADR-0033: Agent conversations live in the Agent Service store; no extra conversation Cosmos DB](ADR-0033-agent-conversations-live-in-the-agent-service-store-no-extra.md))
- Resolved: Where Durable Task workers run while Container Apps is off by default — OD-25. (OD-25 → [ai-platform ADR-0034: Durable Task Scheduler and Container Apps are an optional pair](ADR-0034-durable-task-scheduler-and-container-apps-are-an-optional-pa.md))
