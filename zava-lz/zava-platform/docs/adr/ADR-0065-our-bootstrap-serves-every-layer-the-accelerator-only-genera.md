# ADR-0065: Our bootstrap serves every layer; the accelerator only generates platform code

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0085: Vending creates each landing zone's state, identities and service connections](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md)<br>[platform ADR-0091: Bootstrap creates the Azure DevOps project, repositories, service connections, environments and pipelines](ADR-0091-bootstrap-creates-the-azure-devops-project-repositories-serv.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — bootstrap |
| Decided by | Zava owner (planning session) |
| Resolves | OD-03 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0026: Bootstrap owns state, pipeline identities and build agents for every layer](ADR-0026-bootstrap-owns-state-pipeline-identities-and-build-agents-fo.md) |

## Context and problem statement

The ALZ accelerator bootstraps the platform layer itself; we also have one shared agent pool.

## Considered options

- **Our bootstrap for all** (chosen)
- **Accelerator for platform only**
- **Extend accelerator output**

## Decision outcome

Chosen option: **Our bootstrap for all**.

The ALZ accelerator is run in local mode only to generate the platform Terraform code. `bootstrap/` creates state, identities, service connections and the shared agent pool for every layer, including the platform.

### Consequences

- Good: One bootstrap pattern and one agent pool for all layers.
- Bad: We don't use the accelerator's bootstrap, so its upgrades to bootstrap logic don't help us.
