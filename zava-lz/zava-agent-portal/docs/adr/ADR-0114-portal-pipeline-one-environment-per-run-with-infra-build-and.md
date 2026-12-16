# ADR-0114: Portal pipeline: one environment per run with infra, build and deploy stages

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0056: GitFlow branches map to environments: develop → dev, main → prod](../../../zava-platform/docs/adr/ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md)<br>[platform ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job](../../../zava-platform/docs/adr/ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md)<br>[platform ADR-0130: Stage template takes optional multi-repository parameters](../../../zava-platform/docs/adr/ADR-0130-stage-template-takes-optional-multi-repository-parameters.md)<br>[platform ADR-0122: Build the whole lab, then tear down the cost layers within a day; rebuild on demand](../../../zava-platform/docs/adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md)<br>[platform ADR-0131: Delete guard protects the AI services that hold state](../../../zava-platform/docs/adr/ADR-0131-delete-guard-protects-the-ai-services-that-hold-state.md) |

## Context and problem statement

The task needs infrastructure plan/apply/destroy, application build and deployment, and GitFlow branching
(develop → dev, main → prod after approval). The gateway's pipeline sets the pattern for repositories that
reuse `zava-platform/pipelines/templates`.

## Considered options

- **`portal.yml`: environment by branch; validate → infra (shared stage template) ‖ build → deploy** (chosen)
- **Separate infra and app pipelines**
- **Both environments in every run**

## Decision outcome

Chosen option: **`portal.yml`: environment by branch; validate → infra (shared stage template) ‖ build → deploy**.

- `develop` → dev (apply + deploy, no approval); `main` → prod (approval on `portal-prod`); `release/*`,
  `hotfix/*` → prod plan only; other branches → dev plan only.
- Stages: `validate`, `build` (both no Azure access), `plan_/apply_portal_<env>_infra` from
  `terraform-layer.yml@zava-platform` (layer `portal`, stack `infra`, var file `environments/<env>.tfvars`,
  state key `infra.tfstate`, two checkouts), and `deploy_portal_<env>` after the build and the apply (or a plan
  without changes), on the environment's branch only.
- `action: destroy` runs only the infrastructure stage pair with `-destroy`; Cosmos DB and the identity are
  protected by the delete guard, so a teardown sets `allowProtectedDeletes`.
- Names come from vending: `vg-portal-<env>`, `sc-portal-<env>-plan|apply`, environment `portal-<env>`;
  pool `mdp-devops-eus2-001`.

### Consequences

- Good: Same branch model and stage names as every other layer.
- Good: Infrastructure and app ship together.
- Bad: On prod both the infra apply and the deploy wait for an approval on `portal-prod`.
