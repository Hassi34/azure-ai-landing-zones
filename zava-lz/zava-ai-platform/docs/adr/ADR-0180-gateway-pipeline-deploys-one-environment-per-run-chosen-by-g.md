# ADR-0180: Gateway pipeline deploys one environment per run, chosen by GitFlow branch

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0017: GitFlow branching](../../../zava-platform/docs/adr/ADR-0017-gitflow-branching.md)<br>[platform ADR-0056: GitFlow branches map to environments: develop → dev, main → prod](../../../zava-platform/docs/adr/ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md)<br>[platform ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job](../../../zava-platform/docs/adr/ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md)<br>[platform ADR-0121: Platform and vending pipelines, one stage pair per Terraform root](../../../zava-platform/docs/adr/ADR-0121-platform-and-vending-pipelines-and-the-grants-they-need.md)<br>[platform ADR-0122: Build the whole lab, then tear down the cost layers within a day](../../../zava-platform/docs/adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md)<br>[ai-platform ADR-0030: Fork keeps network, app-hosting, platform, gateway-config, llm-backend-onboarding, access-contracts](ADR-0030-fork-keeps-network-app-hosting-platform-gateway-config-llm-b.md)<br>[ai-platform ADR-0107: Fork scope beyond ADR-0030](ADR-0107-fork-scope-beyond-adr-0030-what-was-removed-and-how-environm.md) |

## Context and problem statement

The gateway has five stacks per environment (app-hosting is absent in the lab profile, ADR-0030), each
with its own state, applied in order and destroyed in reverse. Platform ADR-0056 maps `develop` to dev
and `main` to prod, with `release/*` and `hotfix/*` planning prod. The platform layer's pipeline plans
every environment on every run (canary and prod share code). The lab tears the gateway down within a day
and rebuilds it on demand (platform ADR-0122), so destroy has to be a normal run.

## Considered options

- **One environment per run, chosen by branch at compile time** (chosen)
- **Plan both environments on every run, apply by branch** (as `zava-platform/pipelines/platform.yml`)
- **Environment as a runtime parameter**

## Decision outcome

Chosen option: **One environment per run, chosen by branch at compile time**.

- `pipelines/gateway.yml` picks the environment from `Build.SourceBranch` (available at compile time):
  `main`, `release/*`, `hotfix/*` → prod; every other branch and PR builds → dev. The branch trigger is
  `develop`, `main`, `release/*`, `hotfix/*` with path filters `gateway/`, `pipelines/`.
- Each stack is a stage pair from the shared `terraform-layer.yml` with `layer: aigw`, so the stages use
  `vg-aigw-<env>`, `sc-aigw-<env>-plan|apply` and the environment `aigw-<env>` that vending creates.
  Apply runs only on the environment's branch (`develop` for dev, `main` for prod, after approval on
  `aigw-prod`) and only when the plan has changes; `release/*`, `hotfix/*`, feature branches and PRs
  only plan.
- Order (apply): validate → network → platform → gateway-config → llm-backend-onboarding → access
  contracts. Each plan waits for the previous stack's apply and still runs when that apply was skipped
  for having no changes.
- Runtime parameters: `action` (`apply` | `destroy`) and `allowProtectedDeletes` (default false).
  Destroy runs the same stages in reverse (contracts first, network last) with saved `-destroy` plans,
  the same approval and the protected-delete guard, and without the validate stage, so teardown never
  waits on, or is blocked by, repository checks. Teardown is two runs: `main` (prod), then `develop` (dev).
- app-hosting has no stage; adding the production profile means adding one stage pair after network.

### Consequences

- Good: A run touches one environment, so a config push to `develop` never waits on prod plans, and a
  run takes half the agent time of planning both (cheapest).
- Good: Teardown and rebuild are ordinary runs of the same pipeline on the environment's branch.
- Bad: A PR into `main` plans dev, not prod (`System.PullRequest.TargetBranch` isn't available at compile
  time); the `release/*` branch push plans prod before the merge.
- Bad: A failed destroy apply can't re-apply its saved plan; re-run the pipeline, and stacks already
  destroyed plan no changes and skip.
