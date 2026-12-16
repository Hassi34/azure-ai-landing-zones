# ADR-054: Shared pipeline templates on a protected release branch

- Status: Accepted (2026-12-16)
- Repository: aiplz-platform (`bootstrap/devops-branch-policies.tf` every policy of main also on `release/*`,
  `bootstrap/devops-environments-and-checks.tf` branch control on the prod apply connections,
  `scripts/tests/test_pipeline_graph.py`); aiplz-gateway-config and agent-staff-assistant (`pipelines/*.yml`, the
  repository resource `platform`)
- Builds on: ADR-022 (one apply identity per repository and environment), ADR-028 (branch control on the prod apply
  connections), ADR-047 (one Azure DevOps project per agent team, templates read across projects)
- Amends: ADR-047 and the brief (§6.1): the shared pipeline templates and scripts are no longer released by the tag
  `v1.0.0` but on the branch `release/v1`. The Terraform modules keep the tag.

## Context

`agent-staff-assistant-down` failed on 2026-12-15 and 2026-12-16 at the prod stage's gate, "Branch protection check
failed". The check's own log names the cause. It verified two repositories: the run's own (`agent-staff-assistant`,
`refs/heads/main`, protected) and the templates (`aiplz-platform`, `refs/tags/v1.0.0`, protection status False).

What Microsoft says (Learn, "Define approvals and checks", Branch control, read 2026-12-16): when a run uses several
repositories, the check verifies the source of every one of them. A branch counts as protected when at least one
branch policy applies to it. A tag is not a branch, and no branch policy can cover it. So the prod apply connection of
aiplz-gateway-config and of every agent workload refused every run that took the templates at the tag: CD, `-up` and
`-down` alike. Dev was never affected, because only the prod apply connections carry the check.

Think of it as a guard who checks the badge of everyone in the car, not only the driver's. The templates rode in on a
tag, and a tag can't wear a badge.

## Decision

- aiplz-platform's templates and scripts are released on **branches** named `release/v<major>`. `release/v1` starts
  from main as of 2026-12-16: the templates and scripts are unchanged since `v1.0.0` (only a test was added).
- **Every branch policy main has also covers `refs/heads/release*`** in aiplz-platform (scope `Prefix`): one
  reviewer, comments resolved, the CI build, the owner group, and Security on network paths. A change reaches a
  release branch only through a reviewed pull request, usually a cherry-pick or merge from main.
- aiplz-gateway-config and agent-staff-assistant take `ai-platform/aiplz-platform` at `refs/heads/release/v1`.
- **Branch control**: the gateway-config and agent prod apply connections allow `refs/heads/main,refs/heads/release/*`.
  Protection is still verified, and an unknown status still fails. The platform's own prod connection stays
  main-only, because a platform run from a release branch would deploy old platform code.
- The Terraform module sources keep `?ref=v1.0.0`. Terraform fetches them inside a job, so they are not a pipeline
  resource and the check never sees them.
- A breaking template change goes to a new `release/v2`, and each consumer moves to it in its own pull request.

## Consequences

- Prod runs of gateway-config and of the agents pass the branch check once `release/v1` exists and carries the
  policies. Confirm at the first prod run: the check's log lists `aiplz-platform` at `refs/heads/release/v1`,
  protection status True.
- There are two release markers: the branch `release/v1` for templates and scripts, the tag `v1.0.0` for the modules.
  A template fix reaches the consumers through a pull request into `release/v1`, not through a new tag.
- The allowed list can't tell repositories apart. A `release/*` branch in a consumer's own repository is on the list
  but has no policy, so the protection test refuses it.
- Order on a running lab: push `release/v1` first, then apply the bootstrap that protects it, then merge the consumers'
  pipeline changes. Their CI resolves the repository resource, so the branch must exist before their pull requests run.
- Before branch policies are on (the first bootstrap apply, guide step 2.4), protection isn't verified. Nothing runs in
  prod at that point.

## Production alternative

The same model, with the platform team's four-eyes rule on release branches (the author can't approve), and a
release branch per supported major version kept until no consumer uses it.

## Alternatives considered

- **Allow `refs/tags/*` and stop verifying protection** (or allow an unknown status): one line, but it removes the
  control that keeps unreviewed code away from prod. Rejected.
- **Consumers take aiplz-platform from main**: no release boundary. Every platform merge changes every team's prod
  pipeline at once, without their review. Rejected.
- **Copy the templates into each repository**: rejected in ADR-047 (no single, released template).

## Related

ADR-022 · ADR-028 · ADR-047 · Learn: "Define approvals and checks" (Branch control) · Terraform provider
`microsoft/azuredevops`: `azuredevops_check_branch_control`, `azuredevops_branch_policy_*` (scope `match_type`)
