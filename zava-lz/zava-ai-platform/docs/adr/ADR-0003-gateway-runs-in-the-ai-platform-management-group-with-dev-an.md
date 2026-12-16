# ADR-0003: Gateway runs in the AI platform management group with dev and prod subscriptions

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — gateway |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](../../../zava-platform/docs/adr/ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](../../../zava-platform/docs/adr/ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md) |

## Context and problem statement

The gateway is a shared AI platform service owned by the AI platform team.

## Considered options

- **ai-platform MG, dev + prod subscriptions** (chosen)
- **Corp landing zone**

## Decision outcome

Chosen option: **ai-platform MG, dev + prod subscriptions**.

The gateway has two subscriptions (dev, prod) under `zava-ai-platform`, each with a /22 spoke in East US 2.

### Consequences

- Good: Gateway-specific policy (e.g. APIM exemptions) scoped to one management group.
- Bad: The `ai-platform` archetype must be maintained.

## Open follow-ups (not decided here)

- Resolved: Confirm the spoke is vended (upstream `alz_spoke` network mode) rather than created by the gateway — OD-09. (OD-09 → [platform ADR-0077: The AI gateway gets a vended spoke](../../../zava-platform/docs/adr/ADR-0077-the-ai-gateway-gets-a-vended-spoke.md))
