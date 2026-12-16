# ADR-0213: Firewall rules as one YAML file per landing zone

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0037: Default-deny egress with per-landing-zone allow-lists](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md)<br>[platform ADR-0038: Landing zones change firewall rules only by PR to this repository](ADR-0038-landing-zones-change-firewall-rules-only-by-pr-to-this-repos.md)<br>[platform ADR-0074: Accept Azure Firewall Basic limits in the lab](ADR-0074-accept-azure-firewall-basic-limits-in-the-lab.md) |

## Context and problem statement

Landing zones change egress only by PR (platform ADR-0038); spoke ranges come from IP pools.

## Considered options

- **YAML per landing zone** in `connectivity/firewall-rules/`
- **Rules in tfvars**

## Decision outcome

Chosen option: **YAML per landing zone**.

Each file becomes one rule collection group on the hub policy (platform 200, aigw 300, ska 400, portal 500). Sources may use aliases `@hub`, `@platform`, `@nonprod`, `@prod`, `@jumpbox`, `@devops`. Starting rules cover the jumpbox, the DevOps pool, Entra and APIM dependencies; teams extend their file.

### Consequences

- Good: Reviewable diffs; Network-Ops owns the folder.
- Bad: Pool-wide aliases are broad until rules are narrowed to a spoke's /22.
