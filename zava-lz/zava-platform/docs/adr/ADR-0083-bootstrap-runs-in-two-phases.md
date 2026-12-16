# ADR-0083: Bootstrap runs in two phases

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0094: Phase 1 runs the Managed DevOps Pool without a VNet](ADR-0094-phase-1-runs-the-managed-devops-pool-without-a-vnet.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Resolves | OD-41 (open decisions in docs/architecture.md) |

## Context and problem statement

Bootstrap runs before connectivity exists, but its state accounts and agent pool are meant to be private and peered to the hub.

## Considered options

- **Two phases** (chosen)
- **Bootstrap pipeline**
- **Connectivity first by hand**

## Decision outcome

Chosen option: **Two phases**.

- **Phase 1**: a Platform-Owner runs bootstrap locally. It creates its own state account and migrates
  its state into it, then creates the platform-layer state accounts, identities and service connections.
  Early platform runs use Entra-authenticated public endpoints.
- **Phase 2** (after connectivity exists): peer the DevOps spoke to the hub, add private endpoints for
  the state accounts, move pipelines to the Managed DevOps Pool, and switch public access off.

### Consequences

- Good: Breaks the chicken-and-egg without hand-built resources.
- Bad: A short window with public (Entra-only) access to state; phase 2 must not be forgotten.
