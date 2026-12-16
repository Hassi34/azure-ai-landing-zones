# ADR-033: Saved-plan promotion

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`pipelines/templates/stages/terraform-stack.yml`, `jobs/terraform-plan.yml`,
  `jobs/terraform-apply.yml`, `scripts/terraform_stack.py`)

## Context

Every Terraform root is applied by a pipeline, prod after an approval (ADR-016). An approver should approve exactly
what will happen, the identity that only reads should do the planning, and an unchanged root should not ask anyone
for anything. Azure DevOps evaluates approvals when a stage starts, before its jobs' conditions.

## Decision

Each root in each environment is a pair of stages (`stages/terraform-stack.yml`):

1. `plan_<id>`: a plain job signed in as the **plan identity** runs `terraform plan -detailed-exitcode -lock=false
   -out` (one saved plan per instance: one onboarding state per app, ADR-037), publishes the saved plan(s) and a
   summary (create/update/replace/delete per instance, uploaded to the run summary) as the artifact
   `plan-<id>`, and sets the output `hasChanges`.
2. `apply_<id>`: runs **only when `hasChanges` is true** (a stage condition, so no approval is requested otherwise).
   A **deployment job** on `<repository>-<env>` (approvals on `-prod`) signed in as the **apply identity** applies
   exactly the saved plan. With `maxPasses` > 1 it then re-plans with the apply identity and applies again while
   changes remain (the gateway's pass 2, ADR-035): the approval covers the stack converging, not one plan file.

A plan that deletes or replaces resources writes a warning next to the approval. CI runs the plan stages only.

## Consequences

- Good: the approver sees the plan that is applied; Terraform refuses a saved plan whose state changed since
  ("stale plan"), so nothing else slips in between.
- Good: unchanged roots cost one plan job and no approval; the plan identity can never change anything.
- Bad: two jobs per root (more agent minutes than a single plan-and-apply job; about 1–2 minutes each).
- Bad: a stale plan (another run applied first) fails the apply; rerun the stage pair.
- Bad: a re-plan pass is applied without a second approval; limited to roots with `maxPasses` > 1 (the gateway).

## Alternatives considered

- `terraform apply -auto-approve` after the approval: the approver approves a plan that is computed again later.
- One job with plan and apply in it: the approval would come before the plan exists.
- Plan in the deployment job and pause for manual validation: needs an agentless job per root and holds an agent.

## Production alternative

The same pattern, plus policy checks on the saved plan (OPA/Conftest or Checkov on `terraform show -json`), drift
detection, and plan artifacts retained as change-record evidence.

## Related

Brief §6.1 · ADR-016 · ADR-029 · ADR-035 · ADR-037 · citadel.md §9 · guide page 09.
