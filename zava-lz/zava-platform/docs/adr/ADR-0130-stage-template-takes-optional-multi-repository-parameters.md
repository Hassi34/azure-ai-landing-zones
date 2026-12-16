# ADR-0130: Stage template takes optional multi-repository parameters

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0113: Shared pipeline templates in zava-platform/pipelines](ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md)<br>[platform ADR-0114: Pipeline tools installed by script at pinned versions](ADR-0114-pipeline-tools-installed-by-script-at-pinned-versions.md)<br>[platform ADR-0016: Exact version pins per repository with automated upgrade PRs](ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md)<br>[platform ADR-0121: Platform and vending pipelines, one stage pair per Terraform root](ADR-0121-platform-and-vending-pipelines-and-the-grants-they-need.md)<br>ai-platform ADR-0182: gateway pipelines check out three repositories side by side |

## Context and problem statement

`templates/stages/terraform-layer.yml` checked out `self` and resolved `workingDirectory` against
`$(Build.SourcesDirectory)`: one repository. The AI gateway needs three repositories side by side (its
stacks call `zava-platform/modules` by relative path and read values from
`zava-ai-gateway-config`), `TF_VAR_subscription_id` from the variable group and its own Terraform pin.
With several checkouts, `$(Build.SourcesDirectory)` is their parent folder, not a repository.

## Considered options

- **Parameters on the one stage template** (chosen)
- **A second stage template for multi-repository pipelines** — two copies of plan/apply

## Decision outcome

Chosen option: **Parameters on the one stage template**.

| Parameter | Default | Use |
|---|---|---|
| `checkoutSteps` | `[]`: `checkout: self` | the plan and apply jobs' checkouts, e.g. three repositories with `path: s/<repository>` |
| `sourceRoot` | `$(Build.SourcesDirectory)` | folder that `workingDirectory` is relative to |
| `env` | `{}` | extra environment variables for `terraform plan` and `terraform apply` |
| `terraformVersionFile` | `""`: this repository's `/.terraform-version` | the deployed repository's `.terraform-version` |

`templates/steps/install-tools.yml` passes `terraformVersionFile` to `install-tools.sh` as
`TERRAFORM_VERSION_FILE`, so each repository keeps its own Terraform pin (ADR-0016); tflint, gitleaks,
checkov and Trivy keep this repository's pins (`tool-versions.env`). Single-repository pipelines
(`identity`, `platform`, `vending`, `drift`, `ci`) pass none of these.

### Consequences

- Good: One plan/apply implementation for every repository.
- Bad: The first `pipelines/vX.Y.Z` tag must include these parameters before consumers move off `main`.
