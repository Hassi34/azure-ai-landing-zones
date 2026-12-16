# ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0056: GitFlow branches map to environments: develop → dev, main → prod](ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md) |

## Context and problem statement

ADR-0056 maps branches to environments; ADR-0013 splits plan and apply identities.

## Considered options

- **Plan stage + approval-gated apply stage** (chosen)
- **Single job plan+apply**

## Decision outcome

Chosen option: **Plan stage + approval-gated apply stage**.

- **Validate** (every run): `terraform fmt`, `validate`, `tflint`, `terraform test`, checkov, gitleaks.
- **Plan** (plan identity, `-lock=false`): saved plan, JSON plan for the protected-delete guard, run
  summary; the plan file is published as a pipeline artifact.
- **Apply** (deployment job on the Azure DevOps environment, apply identity): applies the saved plan;
  runs only on the layer's apply branch and only when the plan has changes; prod environments wait for
  approval.
- Identity (prod only): PRs and `develop` plan; `main` applies. Platform and vending (later): `develop`
  applies canary, `main` applies prod.
- PR validation runs through Azure Repos branch policies (YAML `pr:` triggers don't apply to Azure Repos).

### Consequences

- Good: The applied change is exactly the reviewed plan.
- Bad: A plan that goes stale (state changed meanwhile) fails and must be re-run.
