# ADR-0085: Vending creates each landing zone's state, identities and service connections

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0102: Vending's apply identity is an Azure DevOps project administrator](ADR-0102-vending-s-apply-identity-is-an-azure-devops-project-administ.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — vending |
| Decided by | Zava owner (planning session) |
| Resolves | OD-42 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0026: Bootstrap owns state, pipeline identities and build agents for every layer](ADR-0026-bootstrap-owns-state-pipeline-identities-and-build-agents-fo.md)<br>[platform ADR-0065: Our bootstrap serves every layer; the accelerator only generates platform code](ADR-0065-our-bootstrap-serves-every-layer-the-accelerator-only-genera.md) |

## Context and problem statement

A new landing zone needs a state account, plan/apply identities and service connections.

## Considered options

- **Vending does it** (chosen)
- **Vending triggers bootstrap**
- **Two manual PRs**

## Decision outcome

Chosen option: **Vending does it**.

For every landing zone it vends (AI gateway, assistant, portal, canary), vending also creates the state
storage account, the plan and apply managed identities with federated credentials (supported by the AVM
sub-vending module) and the Azure DevOps service connections. `bootstrap/` keeps only the platform
layers (identity stack, platform, vending itself) and the shared DevOps spoke and agent pool.

### Consequences

- Good: One PR onboards a landing zone end to end.
- Bad: Vending's pipeline identity needs rights to create identities, role assignments and service connections.
