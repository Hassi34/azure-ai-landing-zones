# ADR-0077: The AI gateway gets a vended spoke

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — vending |
| Decided by | Zava owner (planning session) |
| Resolves | OD-09 (open decisions in docs/architecture.md) |

## Context and problem statement

The gateway can build its own VNet (upstream greenfield) or use a vended one (alz_spoke).

## Considered options

- **Yes, vended spoke** (chosen)
- **Gateway creates its own VNet**

## Decision outcome

Chosen option: **Yes, vended spoke**.

Vending creates the gateway's VNet, peering and route table in each gateway subscription; the gateway network stack runs in `alz_spoke` mode and only adds subnets.

### Consequences

- Good: Same network ownership model for every spoke.
- Bad: Gateway apply identity needs Network Contributor on its spoke.
