# ADR-0116: Repository CI: checkov baseline, gitleaks, tflint and every test suite

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0118: checkov runs against a reviewed baseline](../../../zava-platform/docs/adr/ADR-0118-checkov-runs-against-a-reviewed-baseline.md)<br>[platform ADR-0113: Shared pipeline templates in zava-platform/pipelines](../../../zava-platform/docs/adr/ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md)<br>[portal ADR-0114: Portal pipeline: one environment per run with infra, build and deploy stages](ADR-0114-portal-pipeline-one-environment-per-run-with-infra-build-and.md) |

## Context and problem statement

Pull requests need the same checks as the platform: Terraform quality, security scanning against a reviewed
baseline, secrets scanning, plus the application's own tests.

## Considered options

- **`ci.yml`: one validate job (Terraform, checkov, gitleaks, backend, pipelines, frontend) + build job** (chosen)
- **The platform's `jobs/validate.yml`**

## Decision outcome

Chosen option: **`ci.yml`: one validate job (Terraform, checkov, gitleaks, backend, pipelines, frontend) + build job**.

- `templates/validate.yml`: `terraform fmt`, `init -backend=false`, `validate`, tflint (`.tflint.hcl`: platform
  rule sets; `azurerm_resources_missing_prevent_destroy` off because `prevent_destroy` would block the daily
  teardown — the delete guard protects data instead), `terraform test` (mocked); checkov (terraform + dockerfile)
  against `/.checkov.baseline`; gitleaks over the history with `/.gitleaks.toml`; backend `ruff` + pytest from
  hashed requirements; pipeline tests (YAML expansion); frontend `npm ci`, typecheck, Vitest.
- The platform's validate job can't be reused: it checks out only `self`, and the portal's modules sit in
  `zava-platform`.
- Accepted checkov findings (15): CKV_TF_1 ×4 (AVM inside subnet-baseline, pinned by version), CKV_AZURE_139,
  163, 164, 165, 166, 167, 233, 237 (Basic registry), CKV_AZURE_100 (no CMK), CKV_AZURE_140 (false positive on the
  new attribute), CKV_DOCKER_2 (Container Apps probes instead of HEALTHCHECK).
- `pipelines/tests/expand.py` expands `portal.yml` and `ci.yml` offline for every branch and action against
  `zava-platform`'s templates: references, parameters, stage dependencies, names per environment.

### Consequences

- Good: One job finds every problem a PR can introduce without Azure access.
- Bad: The baseline must be refreshed (by PR) when resources change.
