# Contributing

## Local quality checks

`../pipelines/ci.yml` runs the same checks on every push to `develop`/`main` and as PR build validation
(ai-platform ADR-0183). Run them from this folder, with `zava-platform` and
`zava-ai-gateway-config` checked out next to `zava-ai-platform`.

| Check | Command | Config |
|---|---|---|
| Formatting, lint and repository rules | `task lint`: `terraform fmt -check -recursive`, `scripts/ci/check-{common-vars,module-depth,avm-versions,no-remote-state,policy-assets}.sh`, tflint in every folder from `scripts/ci/tf-dirs.sh` | `.tflint.hcl` |
| Unit tests (mocked, no Azure access) | `task test`, or `terraform -chdir=<dir> init -backend=false && terraform -chdir=<dir> test -filter=tests/unit.tftest.hcl` | `tests/unit.tftest.hcl` |
| The committed values of zava-ai-gateway-config plan against their stacks | `task check-config` (`scripts/ci/check-config.sh [env]` after `init` in every stack) | `stacks/*/tests/examples.tftest.hcl` |
| Security scan (new findings only) | from the repository root: `checkov -d . --framework terraform --skip-path /tests/ --baseline .checkov.baseline` | `/.checkov.baseline` (ADR-0184) |
| Secrets | from the repository root: `gitleaks git --config .gitleaks.toml --redact .` | `/.gitleaks.toml` |
| Module and stack READMEs | `terraform-docs -c .terraform-docs.yml <modules/name or stacks/name>` | `.terraform-docs.yml` |

Tool versions: Terraform from `.terraform-version`; tflint, checkov and gitleaks from
`zava-platform/pipelines/tool-versions.env`. The scripts need bash 4 or later (macOS: `brew install bash`).

## Rules that CI enforces

- **Lock files are committed** for every stack (`stacks/*/.terraform.lock.hcl`). Refresh them with `task lock`.
- **No environment values here.** They live in `zava-ai-gateway-config/<env>/` (ai-platform ADR-0107).
- **Three tiers only:** stack → custom module → AVM module. A custom module never calls another custom
  module (the shared `zava-platform/modules` are not gateway modules, ADR-0100); one version per AVM
  module across the repo.
- **Stacks find each other by name** (modules/naming + data sources), never with
  `terraform_remote_state`. `variables.common.tf` and `naming.tf` are identical in every stack.
- **Every variable and output has a description**, and every variable has a type.
- **No unused variables.** Remove an input when nothing reads it any more.
- **New inputs go into typed objects** of the owning stack, with their defaults in `optional()`, and into
  the config repository's values when relevant.
- **No module-level `depends_on`.** Express ordering through data flow; when a consumer must wait for
  something it doesn't reference (RBAC propagation, an NSG association), add `depends_on` to the producing
  module's output instead.
- **No create-or-lookup inside modules.** Modules receive IDs; the stack decides whether a resource is
  created or looked up (`network-lookup.tf`, BYO Log Analytics).
- **One owner per policy asset.** Shared fragments live in `stacks/gateway-config/fragments/`, model-aware
  ones in `stacks/llm-backend-onboarding/fragments/`; a fragment file must be wired up in its stack's
  `fragments.tf`.
- **No secrets in outputs or state.** Subscription keys are read with an ephemeral action and written to
  write-only arguments; credentials are Key Vault references.
- **Key Vault secrets** set `content_type` and an `expiration_date` of at most 90 days (Azure Landing Zone
  `Enforce-GR-KeyVault`).
- **New checkov findings fail CI.** Fix them, or, if accepted, add an inline skip with a justification or a
  reviewed entry in `/.checkov.baseline` (listed in `../pipelines/README.md`).
