# ADR-028: Teardown runs without approval

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`pipelines/lab-down.yml`, `pipelines/templates/jobs/terraform-destroy.yml`);
  agent-staff-assistant (`pipelines/agent-staff-assistant-down.yml`)

## Context

lab-down runs every night at 02:00 UTC for both environments (ADR-021, ADR-025). Its job is to stop the cost of the
two APIM Standard v2 gateways (≈ $0.96/hour each). In Azure DevOps an approval belongs to an *environment*, and only
a *deployment job* that targets that environment waits for it. If teardown used deployment jobs on the `-prod`
environments, the nightly run would stop at 02:00 waiting for a person, and the prod gateway would keep running (and
costing) until someone approved its removal; an approval timeout would fail the run.

## Decision

Teardown jobs are **plain jobs**, not deployment jobs: `jobs/terraform-destroy.yml` destroys (or, for the agent,
applies `runtime_enabled=false`) with the repository's **apply** connection and never targets an environment, so it
never waits. The prod apply connections are protected another way:

- **Branch control** on `sc-<repo>-prod-apply` (bootstrap, `azuredevops_check_branch_control`): only runs of
  `refs/heads/main` may use them; once branch policies are on, main must also be protected. The check verifies every
  repository a run uses, so the gateway-config and agent connections also accept aiplz-platform's protected
  `release/*` branches, where their templates come from (ADR-054).
- **Pipeline authorisation** (bootstrap, `azuredevops_pipeline_authorization`): only the pipelines that need a
  connection may use it; lab-down holds exactly the four apply connections of aiplz-platform and
  aiplz-gateway-config, each agent's `<repo>-down` its own two, and none of them an environment.
- What teardown removes is set in code and reviewed: lab-down destroys the gateway-config states and
  `stacks/gateway`; each agent's `<repo>-down`, in its own project, turns the agent runtime off half an hour before
  (ADR-047). VNets, DNS zones, identities, Foundry and state stay (ADR-025).

## Consequences

- Good: the nightly run always finishes; nothing expensive is left running because nobody was awake to approve.
- Good: about one minute when both environments are already down (ADR-029).
- Bad: a person can remove prod's gateway without a second person agreeing. Accepted: removing it is the normal
  nightly state of the lab, nothing is lost (lab-up rebuilds it from main), and only main can do it.
- Bad: Azure DevOps shows these runs under the pipeline, not in the environments' deployment history.

## Alternatives considered

- Deployment jobs with approvals for teardown: blocks the nightly run (the problem above).
- Approvals with a short timeout that auto-approves: Azure DevOps has no auto-approve; a timeout rejects.
- A separate "teardown" environment without approvals: the same protection as a plain job, with more objects.

## Production alternative

Production environments are not torn down nightly. Decommissioning goes through a change record and an approved
destroy plan; scheduled jobs that change production run under a dedicated identity with its own controls.

## Related

Brief §5.5 · ADR-021 · ADR-025 · ADR-029 · ADR-030 · guide pages 09 and 14.
