# pipelines

Azure DevOps pipelines of `zava-ai-platform`: the AI gateway's deployment, its nightly drift check and
the repository CI (ai-platform ADR-0180–0185). They reuse the shared templates and scripts of `zava-platform/pipelines`
(platform ADR-0113, ADR-0116, ADR-0130, ADR-0131).

**Status: written; YAML parsed and expanded offline for every branch, trigger and action (templates,
parameters, stage order, checkouts and every path resolved), script tests pass, and the CI checks were
run locally (rules, tflint, tests, check-config, checkov, gitleaks). Not run in Azure DevOps yet.**

## Layout

| Path | Purpose |
|---|---|
| `gateway.yml` | Gateway deployment: one environment per run, chosen by branch; `action: apply \| destroy` |
| `ci.yml` | Repository validation on `develop`/`main` pushes and as PR build validation |
| `drift.yml` | Nightly plan of every gateway stack and access contract in dev and prod; Azure Boards issue on drift |
| `templates/gateway-environment.yml` | Every stage of one environment, in apply or destroy order |
| `templates/gateway-stack.yml` | One stack: the shared `terraform-layer.yml` with the gateway's checkouts and `TF_VAR_subscription_id` |
| `templates/access-contracts.yml` | One plan + apply stage pair for every access contract (one state each) |
| `templates/validate.yml` | The validate job (CI and the gateway pipeline's first stage) |
| `scripts/contracts.sh` | Plans / applies every `<env>/access-contracts/*.tfvars` with its own state key |
| `scripts/drift.sh` | Plans every stack and contract of one environment; summary and issue on drift |
| `scripts/common.sh` | `backend_init` (state container from `vg-aigw-<env>`) and `list_contracts`, sourced by both |
| `tests/test_scripts.py` | Unit tests for the scripts (`python3 -m unittest discover -s pipelines/tests`) |

Repository root: `/.checkov.baseline` (reviewed findings, below) and `/.gitleaks.toml` (ADR-0184).

## Repositories and checkout layout (ADR-0182)

Every job checks out three repositories side by side under `$(Pipeline.Workspace)/s/`, the same layout
as a laptop, because the stacks call `../../../../zava-platform/modules/{naming,tags}` and the
agent landing zone `../../zava-platform/modules/...` by relative path:

| Folder | Repository resource | Ref |
|---|---|---|
| `s/zava-ai-platform` | `self`; for runs the config repository triggers `ai-platform-develop` / `ai-platform-main` | the run's commit; else the environment's branch |
| `s/zava-platform` | `zava-platform` (templates, scripts, modules) | `refs/heads/main`, later `refs/tags/pipelines/vX.Y.Z` (platform ADR-0113) |
| `s/zava-ai-gateway-config` | `config-develop` (dev) / `config-main` (prod) | `develop` / `main`; the triggering commit when a push there started the run |

Terraform comes from `gateway/.terraform-version`; tflint, gitleaks and checkov from
`zava-platform/pipelines/tool-versions.env`.

## Variable group contract

Created by vending per gateway environment, same names as platform's `vg-<layer>-<env>` (platform ADR-0117,
ADR-0254); the stage templates use `layer: aigw`:

| Thing | dev | prod |
|---|---|---|
| Variable group | `vg-aigw-dev` | `vg-aigw-prod` |
| Service connections | `sc-aigw-dev-plan`, `sc-aigw-dev-apply` | `sc-aigw-prod-plan`, `sc-aigw-prod-apply` |
| Azure DevOps environment (apply jobs) | `aigw-dev` (no approval) | `aigw-prod` (approval) |

Variables: `BACKEND_TENANT_ID`, `BACKEND_SUBSCRIPTION_ID`, `BACKEND_RESOURCE_GROUP_NAME`,
`BACKEND_STORAGE_ACCOUNT_NAME`, `BACKEND_CONTAINER_NAME` (`<env>`), `BACKEND_USE_AZUREAD_AUTH`,
`ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID`, `PLAN_CLIENT_ID`, `APPLY_CLIENT_ID`, `PLAN_SERVICE_CONNECTION`,
`APPLY_SERVICE_CONNECTION`, `PLAN_SERVICE_CONNECTION_ID`, `APPLY_SERVICE_CONNECTION_ID`,
`AZDO_ENVIRONMENT`. Every plan and apply also gets **`TF_VAR_subscription_id=$(ARM_SUBSCRIPTION_ID)`**:
the config repository commits no subscription IDs. State keys are passed by the stages, not stored in
the group: `<stack>.tfstate` and `access-contracts/<use-case>.tfstate`.

## Flow (ADR-0180)

One environment per run, chosen from the branch (platform ADR-0017, ADR-0056):

| Run on | Environment | Apply |
|---|---|---|
| `develop` (push, or a push to the config repository's `develop`) | dev | yes, no approval |
| `main` (push, or a push to the config repository's `main`) | prod | yes, after approval on `aigw-prod` |
| `release/*`, `hotfix/*` | prod | no (plan only) |
| any other branch, PR build validation | dev | no (plan only) |

```text
apply:   validate ─► network ─► platform ─► gateway-config ─► llm-backend-onboarding ─► access contracts
destroy: access contracts ─► llm-backend-onboarding ─► gateway-config ─► platform ─► network
each:    plan (plan identity, -lock=false, delete guard, summary, artifact)
           └─► apply (deployment job on aigw-<env>, apply identity, saved plan)
               only on the environment's branch and only when the plan has changes
```

- Stages are `plan_/apply_aigw_<env>_<stack>` (`network`, `platform`, `gateway_config`,
  `llm_backend_onboarding`, `access_contracts`). A plan waits for the previous stack's apply and still runs
  when that apply was skipped for having no changes.
- **app-hosting is skipped**: the lab profile has no `<env>/app-hosting.tfvars` (ai-platform ADR-0030).
  The production profile would add its stage pair after network.
- Var files: `zava-ai-gateway-config/<env>/common.tfvars` + `<env>/<stack>.tfvars`.
- Trigger paths: `gateway/` and `pipelines/` (not `gateway/docs`, `gateway/validation`); any push to the
  config repository's `develop` or `main`.

## Access contracts (ADR-0181)

Found at run time: every `zava-ai-gateway-config/<env>/access-contracts/<use-case>.tfvars`
(`*.tfvars.example` never), today `ska-assistant` and `ska-search-embeddings` in both environments. One
plan job plans each with state key `access-contracts/<use-case>.tfstate` and var files `common.tfvars` +
the contract file; one apply job applies the saved plans that have changes. Onboarding is a config pull
request only. Offboarding: destroy that contract first
(`task destroy ENV=<env> STACK=access-contracts STATE_KEY=access-contracts/<use-case>.tfstate VAR_FILE=...`),
then remove its file.

## Destroy and rebuild (platform ADR-0122, `zava-platform/docs/runbook-lab-lifecycle.md`)

1. Run **gateway** on `main` with `action: destroy`, `allowProtectedDeletes: true`; approve each prod
   stage. (Agent landing zones first: they use the gateway.)
2. Run **gateway** on `develop` with the same parameters.
3. Rebuild: run on `develop` (dev) and `main` (prod) with `action: apply`.

`allowProtectedDeletes` turns the delete guard's failures into warnings (resource groups, storage, Key
Vaults, workspaces, VNets, identities, APIM, Foundry/Cognitive Services accounts, Cosmos DB, Event Hub,
App Service Environment; platform ADR-0131). Destroy runs have no validate stage. If a destroy apply
fails (transient Azure errors are common), run the pipeline again: destroyed stacks plan no changes and
are skipped.

## Drift (`drift.yml`, ADR-0185)

Nightly at 05:30 UTC on `main`, after the platform layers' drift run (platform ADR-0119). One job per
environment, plan identity only, dev with the `develop` branches of this repository and the config
repository, prod with their `main`. `scripts/drift.sh` plans network → platform → gateway-config →
llm-backend-onboarding and every access contract (`-lock=false -detailed-exitcode`):

- a state with no resources (torn down, or never deployed) is skipped, so a torn-down lab raises nothing;
- drift adds a plan summary to the run and creates or comments on the Azure Boards issue
  `Drift: aigw-<env>/<stack>` or `Drift: aigw-<env>/access-contracts/<use-case>`
  (`zava-platform/pipelines/scripts/plan_summary.py`, `drift_issue.py`);
- a failed plan or issue update fails the run after every other state has been checked.

The values repository has its own CI (`zava-ai-gateway-config/pipelines/ci.yml`, gateway-config
ADR-0102): pull requests there run `check-config.sh` against this repository's matching branch.

## CI (`ci.yml`, ADR-0183)

One job: `terraform fmt -check -recursive`; the gateway's rules (`gateway/scripts/ci`: check-common-vars,
check-module-depth, check-avm-versions, check-no-remote-state, check-policy-assets); tflint with
`gateway/.tflint.hcl` on every gateway folder; checkov against `/.checkov.baseline`; gitleaks over the
history with `/.gitleaks.toml`; `terraform test` in every gateway module and stack (with
`-filter=tests/unit.tftest.hcl` where it exists, as `task test`); `gateway/scripts/ci/check-config.sh dev
prod` against the config repository (its `main` on `main`/`release/*`/`hotfix/*`, else `develop`);
`agent-landing-zone` and `agent-landing-zone/examples/ska` init/validate/test; the script tests. The
gateway pipeline's validate stage runs the same job without the agent landing zone and checks only its
environment's values.

## Accepted checkov findings (`/.checkov.baseline`, ADR-0184)

Generated with checkov 3.4.5 from the repository root with `zava-platform` alongside (as in CI). All
31 are **CKV_TF_1** (module source not pinned to a commit hash) on Terraform Registry module calls. Why
accepted: registry modules can't take a commit hash; they're pinned to exact versions, one version per
module across the repository (`check-avm-versions.sh`; platform ADR-0016, ADR-0118).

| Where | Module calls |
|---|---|
| `agent-landing-zone/main.app.tf` | `key_vault`, `container_registry`, `app_configuration` |
| `agent-landing-zone/main.data.tf` | `agent_storage`, `documents_storage`, `cosmos`, `search` |
| `agent-landing-zone/main.monitoring.tf` | `application_insights` |
| `agent-landing-zone/main.optional.tf` | `workload_identity`, `postgresql` |
| `gateway/modules/apim`, `cosmosdb`, `eventhub`, `foundry`, `key-vault`, `private-dns` | `service`, `cosmos`, `namespace`, `account`, `key_vault`, `zone` |
| `gateway/modules/app-hosting` | `ase`, `dns` |
| `gateway/modules/cognitive-service` | `account` (content safety, language) |
| `gateway/modules/logic-app` | `storage`, `service_plan` |
| `gateway/modules/monitoring` | `log_analytics`, `app_insights` |
| `gateway/modules/networking` | `nsg`, `spoke_subnet`, `vnet` |
| `gateway/stacks/platform/identities.tf` | `identity["apim"]`, `identity["usage"]` |
| `../zava-platform/modules/subnet-baseline` (called by the agent landing zone) | `network_security_group`, `subnet` (also in the platform's baseline) |

Not in the baseline: an inline `#checkov:skip=CKV_AZURE_215` in `gateway/stacks/gateway-config/backends.tf`
(`http` is APIM's backend protocol type; the URL is https). checkov parses every file. Refresh the
baseline (reviewed, by PR) when new Terraform lands.

## Setting up in Azure DevOps (not done; nothing here calls Azure DevOps)

1. Create three YAML pipeline definitions on `zava-ai-platform` with **default branch `main`**:
   `zava-ai-platform-ci` → `pipelines/ci.yml`, `gateway` → `pipelines/gateway.yml`,
   `gateway-drift` → `pipelines/drift.yml` (platform ADR-0121: landing-zone repositories create their own
   definitions).
2. On the first run, a Project Administrator permits the agent pool, the `zava-platform` and
   `zava-ai-gateway-config` repositories, `vg-aigw-<env>`, `sc-aigw-<env>-plan|apply` and the
   `aigw-<env>` environments (`gateway-drift`: the plan connections only). `gateway-drift`'s build identity
   needs permission to create and comment on work items, as the platform drift pipeline's does.
3. Branch policies on `develop` and `main`: build validation with `zava-ai-platform-ci`, and with
   `gateway` (path filter `/gateway/*`, `/pipelines/*`) for a dev plan on PRs.
