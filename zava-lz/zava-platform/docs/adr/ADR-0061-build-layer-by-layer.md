# ADR-0061: Build layer by layer

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-33 (open decisions in docs/architecture.md) |

## Context and problem statement

Build order and phases for Zava.

## Considered options

- **Layer by layer** (chosen)
- **Thin slice first**

## Decision outcome

Chosen option: **Layer by layer**.

1. bootstrap (state, identities, service connections, DevOps spoke and agent pool)
2. identity stack (groups, app registrations)
3. management groups + policy in DoNotEnforce
4. management (workspaces, AMBA, Defender)
5. connectivity (hub, firewall, DNS, Bastion, AMPLS, AVNM)
6. subscription vending
7. enforce policy
8. AI gateway dev
9. agent landing zone template + staff knowledge assistant dev
10. agent portal
11. prod environments

### Consequences

- Good: Each layer is complete before the next depends on it.
- Bad: First end-to-end request comes late.
