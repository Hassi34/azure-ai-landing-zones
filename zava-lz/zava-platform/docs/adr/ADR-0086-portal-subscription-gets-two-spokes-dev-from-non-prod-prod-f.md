# ADR-0086: Portal subscription gets two spokes: dev from non-prod, prod from prod

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — vending |
| Decided by | Zava owner (planning session) |
| Amends | [portal ADR-0007: Portal backend in Container Apps inside a vended portal spoke](../../../zava-agent-portal/docs/adr/ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md) |

## Context and problem statement

The portal subscription holds dev and prod resource groups; its network had no pool yet (part of OD-47).

## Considered options

- **Two spokes** (chosen)
- **One spoke, prod pool**
- **One spoke, platform pool**

## Decision outcome

Chosen option: **Two spokes**.

Vending creates two spokes in the portal subscription: dev from the non-prod pool, prod from the prod pool. Each environment's Container Apps environment sits in its own spoke.

### Consequences

- Good: Environment stays visible from the address, so firewall rules can separate dev and prod.
- Bad: Two VNets and peerings in one subscription.
