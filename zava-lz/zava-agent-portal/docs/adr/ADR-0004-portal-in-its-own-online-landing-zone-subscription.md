# ADR-0004: Portal in its own Online landing zone subscription

| | |
|---|---|
| Status | Accepted — amended by [portal ADR-0008: Portal dev and prod in separate resource groups](ADR-0008-portal-dev-and-prod-in-separate-resource-groups.md) |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0019: Nine subscriptions, created manually under pay-as-you-go billing](../../../zava-platform/docs/adr/ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md)<br>[platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](../../../zava-platform/docs/adr/ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md) |

## Context and problem statement

A public app belongs in the Online landing zone, where public endpoints are allowed.

## Considered options

- **Online landing zone** (chosen)
- **New 'portal' subscription** (chosen) — prod, with a dev environment
- **ai-platform MG**

## Decision outcome

Chosen option: **Online landing zone + New 'portal' subscription**.

The portal has one subscription under `zava-online`, holding production plus a dev environment.

### Consequences

- Good: Public-endpoint policy differences stay out of Corp and AI platform.
- Bad: Dev and prod share a subscription boundary.

## Open follow-ups (not decided here)

- Resolved: How the dev environment is separated (SWA preview environments vs separate resources) — OD-23. (OD-23 → [portal ADR-0008: Portal dev and prod in separate resource groups](ADR-0008-portal-dev-and-prod-in-separate-resource-groups.md))
