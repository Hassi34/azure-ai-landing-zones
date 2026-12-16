# ADR-0094: Phase 1 runs the Managed DevOps Pool without a VNet

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0083: Bootstrap runs in two phases](ADR-0083-bootstrap-runs-in-two-phases.md)<br>[platform ADR-0066: Shared DevOps spoke and agent pool in the Management subscription](ADR-0066-shared-devops-spoke-and-agent-pool-in-the-management-subscri.md) |

## Context and problem statement

Before the hub firewall exists, new VNets have no default internet outbound access.

## Considered options

- **MDP without VNet first** (chosen)
- **Microsoft-hosted first**
- **MDP in VNet + NAT gateway**

## Decision outcome

Chosen option: **MDP without VNet first**.

Phase 1 creates the Managed DevOps Pool on Microsoft-provided networking (state uses Entra-only public endpoints). Phase 2 attaches the pool to the DevOps spoke subnet.

### Consequences

- Good: No NAT gateway cost; same pool throughout.
- Bad: Phase 1 pipelines reach state over public endpoints.
