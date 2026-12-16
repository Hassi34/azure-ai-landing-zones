# ADR-0010: Run Terraform with the plain CLI in pipelines

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0012: One Terraform state storage account per layer](ADR-0012-one-terraform-state-storage-account-per-layer.md)<br>[platform ADR-0018: PR quality gates: lint, validate, test, drift and delete guard](ADR-0018-pr-quality-gates-lint-validate-test-drift-and-delete-guard.md) |

## Context and problem statement

The agent landing zone reference uses `azd`, which runs `terraform init -upgrade` and passes
`-lock=false`, disabling state locking. Alternatives are HCP Terraform / Terraform Enterprise and Terragrunt.

## Considered options

- **Plain Terraform CLI** (chosen) — init/plan/apply in Azure DevOps pipeline templates; optional Taskfile for local runs
- **HCP Terraform / TFE** — remote runs and policy; SaaS dependency and licence
- **Terragrunt** — DRY wrapper; extra tool
- **azd** — agent reference default; disables state locking

## Decision outcome

Chosen option: **Plain Terraform CLI**.

Pipelines run `terraform init/plan/apply` directly from shared pipeline templates, with state locking
on. A Taskfile may wrap the same commands for local runs. `azd` is not used for deployment.

### Consequences

- Good: State locking stays on; no extra platform dependency.
- Bad: We maintain our own pipeline templates (plan summary, approvals, drift).
