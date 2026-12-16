# ADR-0111: Pipelines: CI, infra (plan / apply / destroy) and release; GitFlow; repositories side by side

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0113: Shared pipeline templates](../../../zava-platform/docs/adr/ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md)<br>[platform ADR-0116: Plan with the plan identity, apply the saved plan](../../../zava-platform/docs/adr/ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md)<br>[platform ADR-0130: Stage template multi-repository parameters](../../../zava-platform/docs/adr/ADR-0130-stage-template-takes-optional-multi-repository-parameters.md)<br>[platform ADR-0056: GitFlow branches map to environments](../../../zava-platform/docs/adr/ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md) |

## Context and problem statement

The repository needs validation, landing-zone deployment and application release, reusing the shared templates in `zava-platform/pipelines` and the branch-to-environment mapping of the rest of the estate.

## Considered options

- **Three pipelines: `ci.yml`, `infra.yml` (shared terraform-layer stages), `release.yml` (knowledge → agent → evaluation)** (chosen)
- One pipeline for everything
- Release inside the infra pipeline's apply stage

## Decision outcome

Chosen option: **Three pipelines: `ci.yml`, `infra.yml` (shared terraform-layer stages), `release.yml` (knowledge → agent → evaluation)**.

- `infra.yml`: `action` = plan | apply | destroy; branch → environment as in the gateway (develop → dev, main → prod with approval on `ska-prod`, release/hotfix → prod plan only, others → dev plan only). Stages `plan_ska_<env>_infra` / `apply_ska_<env>_infra` from `terraform-layer.yml@zava-platform`; `plan` maps to an apply branch that never matches.
- `release.yml`: on develop/main pushes to application folders and after each successful infra run; `outputs_ska_<env>` (plan identity, `terraform output -json`) → `release_ska_<env>` deployment job on `ska-<env>` (one approval in prod) with switches for knowledge, agent and evaluation.
- `ci.yml`: fmt, init/validate/tflint/test of `infra/`, checkov against the baseline, gitleaks, all Python unit tests, dry-run rendering of knowledge and agent for both environments.
- Every job checks out this repository at `s/zava-staff-knowledge-assistant` beside `zava-platform` and `zava-ai-platform` (relative module paths). Pool `mdp-devops-eus2-001`.

### Consequences

- Good: Same flow as every other layer; independent knowledge/agent releases without Terraform.
- Good: Templates and parameters checked offline by `pipelines/tests`.
- Bad: Not run in Azure DevOps yet; pipeline definitions and authorisations are an owner step.
