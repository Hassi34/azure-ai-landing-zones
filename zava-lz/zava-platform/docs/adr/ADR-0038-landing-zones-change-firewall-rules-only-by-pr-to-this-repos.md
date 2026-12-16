# ADR-0038: Landing zones change firewall rules only by PR to this repository

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md) |

## Context and problem statement

The agent landing zone reference writes its own firewall rule group from its deploy scripts; the gateway needs rules too.

## Considered options

- **PR to connectivity repo** (chosen) — platform owns the policy; each landing zone has its own rule collection group
- **Scoped write access**
- **Platform team only**

## Decision outcome

Chosen option: **PR to connectivity repo**.

The firewall policy is owned by `platform-landing-zone`. Each landing zone has its own rule collection
group, defined here and changed only through PRs (raised by the landing zone team, approved by
Network-Ops). Workload pipelines have no write access to the firewall policy.

### Consequences

- Good: Single owner, full review trail.
- Bad: Egress changes need a cross-repo PR; the agent reference's automatic rule reconciliation is not used.
