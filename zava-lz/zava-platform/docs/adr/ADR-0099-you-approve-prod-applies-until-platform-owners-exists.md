# ADR-0099: You approve prod applies until Platform-Owners exists

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |

## Context and problem statement

Entra groups are created by the identity stack, after bootstrap.

## Considered options

- **You, then the group** (chosen)
- **Project Administrators**

## Decision outcome

Chosen option: **You, then the group**.

Prod environments (`identity-prod`, `platform-prod`, `vending-prod`) require approval from the owner's user; switched to the Platform-Owners group once it exists. Canary environments have no approval.

### Consequences

- Good: Real approval gate from day one.
- Bad: One-person approval in the lab.
