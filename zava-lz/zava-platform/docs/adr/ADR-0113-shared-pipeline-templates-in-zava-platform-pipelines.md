# ADR-0113: Shared pipeline templates in zava-platform/pipelines

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0091: Bootstrap creates the Azure DevOps project, repositories, service connections, environments and pipelines](ADR-0091-bootstrap-creates-the-azure-devops-project-repositories-serv.md) |

## Context and problem statement

Every repository needs the same Terraform validate/plan/apply/drift steps. The ALZ accelerator keeps pipeline templates in their own repository; our layout (ADR-0090) put them in `pipelines/`.

## Considered options

- **Templates in pipelines/, consumed as a repository resource** (chosen)
- **Separate templates repository**
- **Copy per repository**

## Decision outcome

Chosen option: **Templates in pipelines/, consumed as a repository resource**.

`pipelines/templates/` holds step, job and stage templates; this repository's pipelines use them directly, other repositories reference `zava-platform` as a repository resource pinned to a `pipelines/vX.Y.Z` tag. Bootstrap creates the pipeline definitions, variable groups, pipeline authorizations and (once branches exist) branch policies.

### Consequences

- Good: One implementation of plan/apply/drift for every repository.
- Bad: Other repositories depend on the platform repository's tags.
