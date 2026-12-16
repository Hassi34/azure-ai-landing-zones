# ADR-0092: Bootstrap and platform-layer state accounts live in sub-mgmt, one per layer

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0120: One platform subscription on the free-trial credit](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Amends | [platform ADR-0012: One Terraform state storage account per layer](ADR-0012-one-terraform-state-storage-account-per-layer.md) |

## Context and problem statement

The identity layer has no subscription; the platform layer spans several.

## Considered options

- **All in sub-mgmt** (chosen)
- **One shared account in sub-mgmt**
- **Platform state in sub-hub**

## Decision outcome

Chosen option: **All in sub-mgmt**.

`sub-mgmt` holds one resource group `rg-tfstate-<layer>-eus2-001` and one state storage account per layer: bootstrap, identity, platform, vending. Each layer's plan/apply identities live in the same resource group.

### Consequences

- Good: Per-layer isolation; one subscription to protect.
- Bad: `sub-mgmt` becomes critical for every platform pipeline.
