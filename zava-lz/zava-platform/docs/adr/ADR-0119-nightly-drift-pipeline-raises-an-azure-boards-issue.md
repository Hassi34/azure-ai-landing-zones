# ADR-0119: Nightly drift pipeline raises an Azure Boards issue

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

ADR-0018 requires nightly drift detection with a work item.

## Considered options

- **Scheduled plan -detailed-exitcode + work item** (chosen)
- **Manual drift checks**

## Decision outcome

Chosen option: **Scheduled plan -detailed-exitcode + work item**.

`pipelines/drift.yml` runs nightly on `main`, plans each layer environment with its plan identity, and creates (or comments on) one open Azure Boards *Issue* per drifted environment, titled `Drift: <layer>-<env>`.

### Consequences

- Good: Drift is visible without anyone looking.
- Bad: The build service needs permission to create work items.
