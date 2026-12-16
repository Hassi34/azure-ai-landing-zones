# ADR-0082: Standard subnet sizes inside the /22 spokes

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-37 (open decisions in docs/architecture.md) |

## Context and problem statement

Each /22 spoke needed a subnet layout.

## Considered options

- **Proposed sizes** (chosen)
- **Minimal sizes**

## Decision outcome

Chosen option: **Proposed sizes**.

| Spoke | Subnets |
|---|---|
| AI gateway | APIM /24, private endpoints /26, Logic App VNet integration /26, ASE /24 (reserved for the production profile) |
| Agent landing zone | Agent Service /24, private endpoints /25, Container Apps /24, ACR Tasks /27 |
| Portal (each of dev, prod) | Container Apps /24, private endpoints /26 |
| DevOps | agent pool /24, private endpoints /26 |

Remaining space in each /22 is spare.

### Consequences

- Good: Room to scale APIM, agents and Container Apps without re-addressing.
- Bad: Larger subnets than the lab strictly needs.
