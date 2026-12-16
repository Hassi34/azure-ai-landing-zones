# ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — modules |
| Decided by | Zava owner (planning session) |
| Resolves | OD-43 (open decisions in docs/architecture.md) |

## Context and problem statement

Which shared modules exist besides naming.

## Considered options

- **tags** (chosen) — mandatory healthcare tag set
- **private-endpoint** (chosen) — without zone group (DNS from policy)
- **subnet-baseline** (chosen) — subnet + NSG + route table
- **budget** (chosen) — subscription budget with standard alerts

## Decision outcome

Chosen option: **tags + private-endpoint + subnet-baseline + budget**.

`terraform-modules` provides `naming`, `tags`, `private-endpoint`, `subnet-baseline` and `budget`.

### Consequences

- Good: Standards implemented once.
- Bad: Module changes ripple to every repository.
