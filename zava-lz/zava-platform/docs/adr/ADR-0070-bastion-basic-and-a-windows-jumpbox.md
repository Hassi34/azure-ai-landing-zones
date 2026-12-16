# ADR-0070: Bastion Basic and a Windows jumpbox

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0084: Hub subnet layout and jumpbox](ADR-0084-hub-subnet-layout-and-jumpbox.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Resolves | OD-07 (open decisions in docs/architecture.md) |

## Context and problem statement

SKU and VM choice for the toggleable admin path.

## Considered options

- **Basic + Windows jumpbox** (chosen)
- **Developer + Windows jumpbox**
- **Standard + Linux jumpbox**

## Decision outcome

Chosen option: **Basic + Windows jumpbox**.

Azure Bastion Basic in the hub and a small Windows VM (browser for private portals) with Entra sign-in and auto-shutdown; both toggleable.

### Consequences

- Good: Lowest-cost Bastion that reaches peered VNets.
- Bad: No native client / tunnelling from a laptop; VM patching.

## Open follow-ups (not decided here)

- Resolved: Jumpbox size and image; subnet within the hub /22 — OD-36. (OD-36 → [platform ADR-0084: Hub subnet layout and jumpbox](ADR-0084-hub-subnet-layout-and-jumpbox.md))
