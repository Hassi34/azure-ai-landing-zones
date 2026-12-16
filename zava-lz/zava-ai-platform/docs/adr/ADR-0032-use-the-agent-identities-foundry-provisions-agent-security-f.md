# ADR-0032: Use the agent identities Foundry provisions; agent security features documented

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Resolves | OD-14 (open decisions in docs/architecture.md) |
| Amends | [ai-platform ADR-0023: Use Entra Agent ID where supported](ADR-0023-use-entra-agent-id-where-supported.md) |

## Context and problem statement

Foundry creates Entra agent identities automatically; agent Conditional Access, ID Protection and governance need P1/P2 and possibly Microsoft Agent 365 licences.

## Considered options

- **Base Agent ID only** (chosen)
- **Managed identities only**
- **License to test**

## Decision outcome

Chosen option: **Base Agent ID only**.

Agents use the Entra agent identities Foundry provisions. Conditional Access, ID Protection and governance for agents are documented hospital requirements.

### Consequences

- Good: Agent identities exist from day one at no cost.
- Bad: No policy controls on agent identities in the lab.
