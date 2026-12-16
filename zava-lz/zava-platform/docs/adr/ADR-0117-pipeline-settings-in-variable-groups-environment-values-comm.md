# ADR-0117: Pipeline settings in variable groups; environment values committed per layer

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0106: Group membership is managed in code](ADR-0106-group-membership-is-managed-in-code.md) |

## Context and problem statement

Pipelines need backend settings, client IDs and service connection IDs, and the layer's tfvars. ADR-0106 kept group membership UPNs in a gitignored file, which a pipeline can't read.

## Considered options

- **Variable groups + committed environment tfvars** (chosen)
- **Everything in variable groups**
- **Gitignored tfvars**

## Decision outcome

Chosen option: **Variable groups + committed environment tfvars**.

Bootstrap creates a variable group per layer and environment (`vg-<layer>-<env>`: backend settings, tenant and subscription, plan/apply client and service connection IDs — no secrets) and `vg-shared` (agent pool name). Each layer's values live in `<layer>/environments/<env>/<layer>.tfvars`, committed to the private repository — including identity group membership UPNs, so every access change is reviewed in a PR (amends ADR-0106).

### Consequences

- Good: No hidden configuration; reviewable access changes.
- Bad: Work-account UPNs are stored in the private repository.
