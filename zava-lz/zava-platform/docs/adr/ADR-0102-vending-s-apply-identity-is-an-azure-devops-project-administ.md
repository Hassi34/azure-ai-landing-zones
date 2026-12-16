# ADR-0102: Vending's apply identity is an Azure DevOps project administrator

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md) |

## Context and problem statement

Vending creates service connections and environments for landing zones.

## Considered options

- **Add its identity to ADO** (chosen)
- **Azure side only**

## Decision outcome

Chosen option: **Add its identity to ADO**.

Bootstrap adds the vending apply managed identities (canary, prod) to the Azure DevOps organization as service principals and to the project's Project Administrators group.

### Consequences

- Good: Vending onboards a landing zone end to end.
- Bad: Project-admin rights for a pipeline identity; uses Azure DevOps user licences.
