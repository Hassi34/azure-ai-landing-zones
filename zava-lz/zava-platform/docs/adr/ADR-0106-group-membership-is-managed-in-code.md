# ADR-0106: Group membership is managed in code

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0117: Pipeline settings in variable groups; environment values committed per layer](ADR-0117-pipeline-settings-in-variable-groups-environment-values-comm.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

Group membership can be managed by Terraform or by hand.

## Considered options

- **In code** (chosen)
- **By hand**

## Decision outcome

Chosen option: **In code**.

Members are listed by user principal name per group in the gitignored tfvars and applied by the identity pipeline. The identity apply identity creates and therefore owns the groups (`Group.Create`).

### Consequences

- Good: Every access change is reviewed and versioned.
- Bad: UPNs (personal data) live in a local, gitignored file and in state.
