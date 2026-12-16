# ADR-0260: Vending registers resource providers before it creates anything

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — vending |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md) |

## Context and problem statement

A new subscription doesn't have Microsoft.Network, Microsoft.ManagedIdentity or Microsoft.Storage registered, and AzAPI calls don't register them on the fly. Sub-vending registers providers only after creating its resources.

## Considered options

- **Register first, then create** (chosen)
- **Sub-vending's registration**
- **Register by hand**

## Decision outcome

Chosen option: **Register first, then create**.

Vending registers a baseline (AlertsManagement, Insights, KeyVault, ManagedIdentity, Network,
OperationalInsights, PolicyInsights, Security, Storage) plus each definition's `resource_providers` (e.g.
ApiManagement, CognitiveServices, App, Search) with `azapi_resource_action`, waits 60 seconds and creates
the resource groups — and everything in them — only after that.

### Consequences

- Good: New subscriptions work on the first apply; workload identities never need register rights.
- Bad: A fixed wait on the first apply; a new provider needs a PR.
