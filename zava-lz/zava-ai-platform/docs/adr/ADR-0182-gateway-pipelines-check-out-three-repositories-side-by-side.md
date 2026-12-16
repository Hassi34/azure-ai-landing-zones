# ADR-0182: Gateway pipelines check out three repositories side by side

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0113: Shared pipeline templates in zava-platform/pipelines](../../../zava-platform/docs/adr/ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md)<br>[platform ADR-0130: Stage template takes optional multi-repository parameters](../../../zava-platform/docs/adr/ADR-0130-stage-template-takes-optional-multi-repository-parameters.md)<br>[platform ADR-0016: Exact version pins per repository](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md)<br>[platform ADR-0089: Modules referenced by Azure Repos git source with semver tag](../../../zava-platform/docs/adr/ADR-0089-modules-referenced-by-azure-repos-git-source-with-semver-tag.md)<br>[ai-platform ADR-0100: Gateway names come from a wrapper over the shared naming module](ADR-0100-gateway-names-come-from-a-wrapper-over-the-shared-naming-mod.md)<br>[ai-platform ADR-0180: Gateway pipeline deploys one environment per run](ADR-0180-gateway-pipeline-deploys-one-environment-per-run-chosen-by-g.md) |

## Context and problem statement

The stacks call `zava-platform/modules/{naming,tags}` by relative path
(`../../../../zava-platform/modules/...` from `gateway/stacks/<stack>`) until modules are consumed
by git tag (platform ADR-0089), and read their values from `zava-ai-gateway-config`, whose `develop`
holds dev values and `main` prod values. Config pushes must run the pipeline. When a repository resource
triggers a run, Azure Pipelines runs the YAML and `self` from the pipeline's default branch, and sets
`Build.SourceBranch` and `Build.Repository.Name` from the triggering repository.

## Considered options

- **Three checkouts with fixed paths; config and code branch per environment; explicit aliases** (chosen)
- **Default multi-checkout paths and `self` in every run**
- **Copy the shared modules into the gateway**

## Decision outcome

Chosen option: **Three checkouts with fixed paths; config and code branch per environment**.

- Every job checks out `s/zava-ai-platform`, `s/zava-platform` and
  `s/zava-ai-gateway-config` under `$(Pipeline.Workspace)`, the folder layout of a laptop, and uses
  those paths explicitly (`Build.SourcesDirectory` is the parent folder once there are several checkouts).
- `zava-platform` is one repository resource for both the templates (`template: ...@zava-platform`)
  and the modules, pinned to `refs/heads/main` until it tags its pipelines; then both move to the same
  `refs/tags/pipelines/vX.Y.Z`.
- The config repository is declared twice: `config-develop` (`refs/heads/develop`, trigger `develop`) for
  dev and `config-main` (`refs/heads/main`, trigger `main`) for prod. A push to either runs the pipeline
  for that environment, and the triggering commit is checked out.
- Code: `self` for runs that this repository triggers or that are queued by hand. For runs the config
  repository triggers (`Build.Repository.Name` is `zava-ai-gateway-config`), the environment's own
  branch through `ai-platform-develop` / `ai-platform-main`, so a dev config change never applies `main`'s
  gateway code to dev, and a prod run never depends on which branch is the pipeline's default.
- Terraform comes from `gateway/.terraform-version` (the stage and install templates take
  `terraformVersionFile`); the other tools from the pinned `zava-platform` ref.
- `TF_VAR_subscription_id` is set from the variable group's `ARM_SUBSCRIPTION_ID` for every plan and apply.

### Consequences

- Good: The same relative paths work locally (Taskfile) and in the pipeline; config onboarding runs the
  right environment with the right code.
- Bad: Four repository resources point at two repositories; each pipeline needs a one-time permit for
  `zava-platform` and `zava-ai-gateway-config` on its first run.
- Bad: A change to `zava-platform` modules on `main` reaches the gateway only on its next run.
