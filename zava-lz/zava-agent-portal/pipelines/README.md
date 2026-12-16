# pipelines

Azure DevOps pipelines of `zava-agent-portal` (portal ADR-0114–0116). They reuse
`zava-platform/pipelines/templates` (stage `terraform-layer.yml`, steps `install-tools.yml`,
`terraform-init.yml`, `terraform.yml`) and its scripts (delete guard, plan summary, tool installer).

**Status: written; YAML parsed and expanded offline for every branch and action (`tests/`); not run in Azure
DevOps.**

| Path | Purpose |
|---|---|
| `portal.yml` | One environment per run, by branch: validate → infra plan/apply ‖ build → deploy; `action: apply \| destroy` |
| `ci.yml` | Validate + build on `develop`/`main` pushes and as PR build validation; no Azure access |
| `templates/portal-environment.yml` | The stages of one environment, in apply or destroy form |
| `templates/validate.yml` | Terraform (fmt, validate, tflint, test), checkov baseline, gitleaks, backend ruff + pytest, pipeline tests, frontend typecheck + Vitest |
| `templates/build.yml` | SPA build → artifact `spa`; image build, Trivy, `docker save` → artifact `backend-image` |
| `templates/deploy.yml` | `terraform output`; push image + `az containerapp update`; `config.json` + Static Web Apps CLI deploy |
| `tests/expand.py`, `tests/test_pipelines.py` | Offline template expander and its tests (PyYAML from `tests/requirements.txt`) |

## Branches and environments (platform ADR-0056)

| Run on | Environment | Apply + deploy |
|---|---|---|
| `develop` | dev | yes, no approval |
| `main` | prod | yes, after approval on `portal-prod` |
| `release/*`, `hotfix/*` | prod | plan only |
| other branches | dev | plan only |

Stages: `validate`, `build`, `plan_portal_<env>_infra`, `apply_portal_<env>_infra`, `deploy_portal_<env>`.
`action: destroy` runs only the infra pair with `-destroy`; set `allowProtectedDeletes` (Cosmos DB and the
identity are protected by the delete guard).

## Contract with vending

`vg-portal-<env>` (backend settings, `ARM_*`, plan/apply client and service-connection IDs),
`sc-portal-<env>-plan|apply` (the deploy stage's `AzureCLI@2` uses the apply connection by name),
environments `portal-<env>`, pool `mdp-devops-eus2-001`. Checkouts: `s/zava-agent-portal` and
`s/zava-platform` (`refs/heads/main` until the platform tags its pipelines).

## Agent requirements

Docker, `jq`, Node 24 (`UseNode@1`), Python 3.13 (`UsePythonVersion@0`), and the egress listed in
[../docs/handover-to-platform.md](../docs/handover-to-platform.md) §4.2.

## Accepted checkov findings (`/.checkov.baseline`)

| Check | Where | Why accepted |
|---|---|---|
| CKV_TF_1 ×4 | AVM modules inside `../zava-platform/modules/subnet-baseline` | Registry modules pinned to exact versions + lock files (platform ADR-0016, ADR-0118) |
| CKV_AZURE_139, 163, 164, 165, 166, 167, 233, 237 | `infra/main.registry.tf` | Premium-only registry features; Basic chosen for cost (portal ADR-0109); Trivy scans images in the build |
| CKV_AZURE_100 | `infra/main.data.tf` | Microsoft-managed keys; CMK needs Key Vault + identity per environment (portal ADR-0107) |
| CKV_AZURE_140 | `infra/main.data.tf` | False positive: local auth is off through `local_authentication_enabled = false`, the non-deprecated attribute checkov 3.4.5 doesn't read |
| CKV_DOCKER_2 | `app/backend/Dockerfile` | Container Apps uses its own HTTP probes on `/healthz`; Docker HEALTHCHECK is ignored there |

Refresh the baseline (reviewed, by PR) when resources change.

## Setting up in Azure DevOps (not done)

Hand-over §6: two pipeline definitions with default branch `main`, first-run permissions, branch policies.
