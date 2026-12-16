# ADR-0183: Repository CI runs the gateway's own checks with the shared install step

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [ai-platform ADR-0107: Fork scope beyond ADR-0030](ADR-0107-fork-scope-beyond-adr-0030-what-was-removed-and-how-environm.md) — pipelines live in this repository's `pipelines/`; upstream's CI leftovers are removed |
| Related | [platform ADR-0018: PR quality gates](../../../zava-platform/docs/adr/ADR-0018-pr-quality-gates-lint-validate-test-drift-and-delete-guard.md)<br>[platform ADR-0114: Pipeline tools installed by script at pinned versions](../../../zava-platform/docs/adr/ADR-0114-pipeline-tools-installed-by-script-at-pinned-versions.md)<br>[platform ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job](../../../zava-platform/docs/adr/ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md)<br>[ai-platform ADR-0100: Gateway names come from a wrapper over the shared naming module](ADR-0100-gateway-names-come-from-a-wrapper-over-the-shared-naming-mod.md)<br>[ai-platform ADR-0182: Gateway pipelines check out three repositories side by side](ADR-0182-gateway-pipelines-check-out-three-repositories-side-by-side.md)<br>[ai-platform ADR-0184: checkov baseline and gitleaks allowlist at the repository root](ADR-0184-checkov-baseline-and-gitleaks-allowlist-at-the-repository-ro.md) |

## Context and problem statement

The shared validate job (`zava-platform/pipelines/templates/jobs/validate.yml`) checks out one
repository, uses one root `.tflint.hcl` and runs every test file. The gateway brings its own checks from
upstream (Taskfile `lint`, `test`, `check-config`; `scripts/ci/*.sh`; `gateway/.tflint.hcl` with the
azurerm ruleset), its unit tests are selected by `-filter=tests/unit.tftest.hcl` because
`tests/examples.tftest.hcl` needs the config repository's var files, and both the gateway and the agent
landing zone need `zava-platform/modules` next to them. Upstream's GitHub-only CI files were still in
the gateway folder.

## Considered options

- **Own validate job in this repository, built from the shared install step** (chosen)
- **Extend the shared validate job** (checkouts, per-root tflint configs and filters, extra steps)
- **Several parallel jobs**

## Decision outcome

Chosen option: **Own validate job**: `pipelines/templates/validate.yml`, used by `pipelines/ci.yml` and as
the first stage of `pipelines/gateway.yml` (apply runs only, that environment's values only). One job, in
this order:

1. checkouts (ADR-0182) and `templates/steps/install-tools.yml@zava-platform` (Terraform from
   `gateway/.terraform-version`; tflint, gitleaks, checkov at the platform's pins);
2. `terraform fmt -check -recursive` over the repository;
3. the gateway's repository rules: `check-common-vars`, `check-module-depth`, `check-avm-versions`,
   `check-no-remote-state`, `check-policy-assets` (`gateway/scripts/ci`). `check-module-depth` accepts
   sources under `zava-platform/modules/`: they are shared modules, not gateway modules (ADR-0100);
4. tflint with `gateway/.tflint.hcl` on every gateway Terraform folder (`scripts/ci/tf-dirs.sh`);
5. checkov against `/.checkov.baseline` and gitleaks against the history with `/.gitleaks.toml` (ADR-0184);
6. `terraform init -backend=false` + `terraform test` in every `gateway/modules/*` and `gateway/stacks/*`,
   with the unit filter where `tests/unit.tftest.hcl` exists (the Taskfile's `test`);
7. `gateway/scripts/ci/check-config.sh` against the config checkout (ci: dev and prod; gateway.yml: the
   run's environment);
8. `agent-landing-zone` and `agent-landing-zone/examples/ska`: init, validate, test (ci only);
9. the pipeline script tests (`pipelines/tests`).

`ci.yml` runs on pushes to `develop` and `main` and as PR build validation (branch policies); it checks
against the config repository's `main` on `main`/`release/*`/`hotfix/*` and its `develop` otherwise.
Provider downloads share `TF_PLUGIN_CACHE_DIR`; no Azure access.

Removed from `gateway/` as GitHub-only or superseded: `.pre-commit-config.yaml` (pre-commit reads only the
repository root, and its hooks pointed at the files below), `.checkov.yaml` and `.checkov.baseline`
(upstream's findings, since fixed; replaced by `/.checkov.baseline`), `.gitleaks.toml` (replaced by
`/.gitleaks.toml`), `scripts/ci/changed-stacks.sh` (GitHub Actions matrix over the removed `environments/`),
`scripts/ci/plan-summary.sh` (`$GITHUB_STEP_SUMMARY`; the shared plan summary and protected-delete guard
replace it, platform ADR-0131) and `tf-dirs.sh --json`.

### Consequences

- Good: CI runs exactly what a developer runs with `task lint`, `task test` and `task check-config`.
- Good: One job: on a single self-hosted parallel job, more jobs would only repeat checkouts and tool
  installs.
- Bad: Two validate jobs to keep aligned (this one and the platform's); both use the same install script
  and tool pins.
