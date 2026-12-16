# ADR-0024: Web grounding allowed only for non-PHI agents

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](../../../zava-platform/docs/adr/ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md) |

## Context and problem statement

Grounding with Bing sends queries outside the tenant boundary and outside the BAA.

## Considered options

- **Allowed for non-PHI agents** (chosen) — Corp only, never Corp-PHI
- **Disabled + denied**

## Decision outcome

Chosen option: **Allowed for non-PHI agents**.

Grounding with Bing may be enabled for agents in `zava-corp`. It is denied by policy in `zava-corp-phi`.

### Consequences

- Good: Non-sensitive agents can use web knowledge.
- Bad: Needs a deny policy at Corp-PHI; the first workload (Corp-PHI) can't use it.
