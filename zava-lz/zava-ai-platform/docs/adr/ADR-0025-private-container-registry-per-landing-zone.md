# ADR-0025: Private container registry per landing zone

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0019: Agents run in Foundry: managed agents and Hosted Agents](ADR-0019-agents-run-in-foundry-managed-agents-and-hosted-agents.md) |

## Context and problem statement

Hosted Agents, MCP servers and APIs need container images.

## Considered options

- **ACR per landing zone** (chosen) — private Premium ACR, ACR Tasks agent pool builds
- **Central shared ACR**

## Decision outcome

Chosen option: **ACR per landing zone**.

Each landing zone has its own private Premium ACR. Images are built with an ACR Tasks agent pool inside the network.

### Consequences

- Good: Registry access and images isolated per workload.
- Bad: No central curated base images.

## Open follow-ups (not decided here)

- Resolved: Whether images are scanned in CI — OD-16. (OD-16 → [platform ADR-0057: Add IaC, secret and image scanning to CI](../../../zava-platform/docs/adr/ADR-0057-add-iac-secret-and-image-scanning-to-ci.md))
