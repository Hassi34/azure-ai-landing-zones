# ADR-0066: Shared DevOps spoke and agent pool in the Management subscription

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0094: Phase 1 runs the Managed DevOps Pool without a VNet](ADR-0094-phase-1-runs-the-managed-devops-pool-without-a-vnet.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Resolves | OD-02 (open decisions in docs/architecture.md) |

## Context and problem statement

Managed DevOps Pools need a subnet with private access to every layer.

## Considered options

- **Shared DevOps spoke** (chosen)
- **Subnet in the hub**
- **Pool per layer**

## Decision outcome

Chosen option: **Shared DevOps spoke**.

A DevOps spoke VNet in the Management subscription (from the platform IP pool), peered to the hub with 0.0.0.0/0 → firewall, hosts the delegated subnet of one shared Managed DevOps Pool used by all layers.

### Consequences

- Good: One pool to run and secure; private reach to every spoke through the hub.
- Bad: All pipelines share one agent network; layer isolation relies on identities and firewall rules.
