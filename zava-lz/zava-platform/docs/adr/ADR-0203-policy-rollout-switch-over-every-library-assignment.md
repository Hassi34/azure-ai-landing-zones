# ADR-0203: Policy rollout switch over every library assignment

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0030: Assign the policy baseline in audit mode first, then enforce](ADR-0030-assign-the-policy-baseline-in-audit-mode-first-then-enforce.md)<br>[platform ADR-0028: Policy as code through the ALZ Terraform path](ADR-0028-policy-as-code-through-the-alz-terraform-path.md) |

## Context and problem statement

platform ADR-0030 deploys every assignment DoNotEnforce first. `avm-ptn-alz` changes an assignment only through `policy_assignments_to_modify` keyed by management group and assignment name, and rejects names that don't exist.

## Considered options

- **Switch from the unmodified architecture** — a second `alz_architecture` data source lists every assignment; a small module builds the modifications
- **Hand-maintained list** of assignment names
- **Edit library JSON**

## Decision outcome

Chosen option: **Switch from the unmodified architecture**.

`policy_enforcement_mode` (governance): `DoNotEnforce` sets every assignment in the tree to DoNotEnforce;
`Default` restores the library's own enforcement modes and enforces the tailored guardrails at
`zava-ai-platform` and `zava-corp-phi` (platform ADR-0204). Parameter and override changes are merged
in, only for assignments that exist. The logic lives in `governance/modules/policy-rollout` and is tested.

### Consequences

- Good: Library upgrades are covered automatically; one variable flips the whole tree, canary first.
- Bad: The architecture is evaluated twice per plan.
