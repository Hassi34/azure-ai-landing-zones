# pipelines

Azure DevOps YAML pipelines and shared templates (platform ADR-0113–0119, ADR-0130, ADR-0131). Design:
[../docs/design.md](../docs/design.md#7-pipelines).

**Status: written; YAML parsed and template references checked, scripts unit-tested, tools installed
and run locally (tflint, gitleaks, checkov). Not run in Azure DevOps yet.**

## Layout

| Path | Purpose |
|---|---|
| `ci.yml` | Repository validation on `develop`/`main` pushes and as PR build validation |
| `identity.yml` | Identity layer: validate → plan (plan identity) → apply on `main` after approval |
| `platform.yml` | Platform layer (ADR-0121): canary governance on `develop`; prod governance → management → connectivity on `main` |
| `vending.yml` | Subscription vending: canary on `develop`, prod on `main` |
| `drift.yml` | Nightly plan of every root in every layer environment; Azure Boards Issue `Drift: <layer>-<env>/<stack>` on drift |
| `templates/steps/install-tools.yml` | Installs pinned tools; optional `terraformVersionFile` (the consuming repository's `.terraform-version`, ADR-0130) |
| `templates/steps/terraform.yml` | Runs a Terraform command as the plan or apply identity (OIDC with token refresh) |
| `templates/steps/terraform-init.yml` | `terraform init` against the layer's state container |
| `templates/jobs/validate.yml` | fmt, validate, tflint, `terraform test`, checkov (baseline), gitleaks, script tests |
| `templates/stages/terraform-layer.yml` | Plan + approval-gated apply stages for one Terraform root (`stack`) in one layer environment; `checkoutSteps`, `sourceRoot`, `env`, `terraformVersionFile` for other repositories (ADR-0130) |
| `scripts/install-tools.sh` | Downloads Terraform (from `$TERRAFORM_VERSION_FILE`, else `/.terraform-version`), tflint, gitleaks, Trivy with SHA-256 verification; checkov in a venv |
| `scripts/delete_guard.py` | Fails a plan that deletes or replaces protected resource types, incl. APIM, Foundry, Cosmos DB, Event Hub (ADR-0131) |
| `scripts/plan_summary.py` | Markdown plan summary for the run page |
| `scripts/drift_issue.py` | Creates or comments on the drift Issue |
| `tool-versions.env` | tflint 0.66.0, gitleaks 8.30.1, checkov 3.4.5, Trivy 0.76.2 |
| `tests/test_scripts.py` | Unit tests for the scripts (`python3 -m unittest discover -s pipelines/tests`) |

## Variable group contract

Each pipeline stage links `vg-<layer>-<env>` (created by bootstrap for platform layers and by vending for
landing zones). Names: `BACKEND_TENANT_ID`, `BACKEND_SUBSCRIPTION_ID`, `BACKEND_RESOURCE_GROUP_NAME`,
`BACKEND_STORAGE_ACCOUNT_NAME`, `BACKEND_CONTAINER_NAME`, `BACKEND_USE_AZUREAD_AUTH`, `ARM_TENANT_ID`,
`ARM_SUBSCRIPTION_ID`, `PLAN_CLIENT_ID`, `APPLY_CLIENT_ID`, `PLAN_SERVICE_CONNECTION_ID`,
`APPLY_SERVICE_CONNECTION_ID`, `PLAN_SERVICE_CONNECTION`, `APPLY_SERVICE_CONNECTION`, `AZDO_ENVIRONMENT`.
The state key is passed by each stage, not stored in the group.

## Flow (platform ADR-0116)

```text
validate ──► plan (plan identity, -lock=false, delete guard, summary, artifact)
                 └─► apply (deployment job on <layer>-<env>; approval on prod; apply identity; saved plan)
                         only on the apply branch and only when the plan has changes
```

Branch mapping (platform ADR-0056): identity — PRs and `develop` plan, `main` applies. Platform and vending
— `develop` applies canary, `main` applies prod; both branches plan everything. Stages are named
`plan_/apply_<layer>_<env>_<stack>`; a plan that depends on an earlier root's apply still runs when that
apply was skipped for having no changes (ADR-0121). PR validation runs through branch policies
created by bootstrap (`enable_branch_policies = true` after `main` and `develop` exist).

## Authentication (platform ADR-0115)

Steps set `ARM_USE_OIDC`, `ARM_CLIENT_ID`, `ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID`, the service connection
ID (`ARM_OIDC_AZURE_SERVICE_CONNECTION_ID` and `ARM_ADO_PIPELINE_SERVICE_CONNECTION_ID`) and
`ARM_OIDC_REQUEST_TOKEN=$(System.AccessToken)`, so azurerm, azapi, azuread and the state backend refresh
their tokens during long applies. Bootstrap authorizes each pipeline for exactly its service connections,
variable groups, environments and the agent pool.

## Accepted checkov findings (`/.checkov.baseline`, platform ADR-0118)

| Check | Where | Why accepted |
|---|---|---|
| CKV_TF_1 (module source commit hash) | AVM module calls in `bootstrap/`, `platform/`, `vending/`, `modules/subnet-baseline` | Registry modules pinned to exact versions + committed lock files (ADR-0016) |
| CKV_AZURE_39 (custom subscription owner role) | `bootstrap/main.roles.tf` | ALZ accelerator pattern, assigned only on platform subscriptions (ADR-0097) |
| CKV_AZURE_39 (custom subscription owner role) | `platform/governance/main.vending.tf` | Vending's landing-zone owner role: `*` minus policy, management group, role definition and hybrid connectivity writes (ADR-0103, ADR-0206) |
| CKV_AZURE_249 (GitHub OIDC trust) | `identity/portal.tf` | False positive: the subject is the portal backend's managed identity |
| CKV2_ADO_1 (two approving reviewers) | `bootstrap/main.azuredevops.tf` | Single-person lab: one reviewer, submitter may approve |

The baseline must be refreshed (reviewed) whenever new roots land.

## Adding a layer pipeline

1. Copy `vending.yml` (one root) or `platform.yml` (several roots), set `layer`, `environment`, `stack`,
   `workingDirectory`, `varFiles` (list), `stateKey`, `applyBranch`, `dependsOn`.
2. Add it to `local.pipelines` in `bootstrap/main.pipelines.tf` with its targets (authorizations follow).
3. Add its targets to `drift.yml`.

## Using the templates from another repository (ADR-0113, ADR-0130)

Declare `zava-platform` as a repository resource (`ref: refs/heads/main` until the first
`refs/tags/pipelines/vX.Y.Z` tag) and reference `pipelines/templates/...@zava-platform`. The stage
template's parameters for that (single-repository pipelines leave them out):

| Parameter | Default | Use |
|---|---|---|
| `checkoutSteps` | `[]` → `checkout: self` | several checkouts, each with `path: s/<repository>` |
| `sourceRoot` | `$(Build.SourcesDirectory)` | the folder `workingDirectory` is relative to, e.g. `$(Pipeline.Workspace)/s/<repository>` (with several checkouts `Build.SourcesDirectory` is their parent) |
| `platformRoot` | `$(Build.SourcesDirectory)` | where `zava-platform` is checked out (scripts, tool pins) |
| `env` | `{}` | extra variables for plan and apply, e.g. `TF_VAR_subscription_id: $(ARM_SUBSCRIPTION_ID)` |
| `terraformVersionFile` | `""` → `/.terraform-version` here | the consuming repository's Terraform pin |

Example: `zava-ai-platform/pipelines/gateway.yml` (three repositories side by side, ai-platform
ADR-0182). Stack names become stage names, so use letters, digits and `_` (`gateway_config`).
