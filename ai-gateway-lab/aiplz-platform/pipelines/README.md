# pipelines

This repository's four pipelines and the shared templates every repository uses (brief §6). The other repositories
reference the templates on the protected branch `release/v1` (`resources.repositories: platform`,
`name: ai-platform/aiplz-platform`, `ref: refs/heads/release/v1`; not a tag, which prod's branch check refuses,
ADR-054) and keep their own `pipelines/stages/deploy.yml`. Microsoft-hosted `ubuntu-latest`, one
parallel job, 60 minutes per job.

## The pipelines, by Azure DevOps project (ADR-047)

The platform team's project `ai-platform` holds aiplz-platform and aiplz-gateway-config and their six pipelines;
every agent workload has its own project (`agent-<code>`, vended by the bootstrap) with its repository's four pipelines;
a workload repository holds several agents (ADR-052), and its pipelines build, deploy and smoke-test each of them.

| Project | Pipeline | File | Trigger | Stages |
|---|---|---|---|---|
| ai-platform | aiplz-platform-ci | `aiplz-platform-ci.yml` | branch policy (PR) | validate (fmt, validate, tflint, terraform test, checkov; scripts: ruff, pytest, check_pipelines) → plan governance + dev + prod |
| ai-platform | aiplz-platform-cd | `aiplz-platform-cd.yml` | merge to main | governance → gate dev → dev stacks (+ the usage ledger's code after monitoring, ADR-051) → gate prod → prod stacks (approval) |
| ai-platform | lab-up | `lab-up.yml` | manual: `environment` dev\|prod, `platformOnly` | lab-state=up → platform → gateway-config → T2 + T9 (`lab_prove_<env>`, which triggers every agent's `-up`) |
| ai-platform | lab-down | `lab-down.yml` | 02:00 UTC daily (`always: true`) + manual: `environment` both\|dev\|prod, `force` | per env: gate → gateway-config destroyed (apis, then every onboarding state, then every landing-zone state) → gateway destroyed → lab-state=down |
| ai-platform | aiplz-gateway-config-ci | `../../aiplz-gateway-config/pipelines/` | branch policy (PR) | validate + check_onboarding → gate → plan dev → gate → plan prod |
| ai-platform | aiplz-gateway-config-cd | idem | merge to main | gate dev → landing zones → onboarding → apis → removed agents → removed landing zones → gate prod → idem (approval) |
| agent-sta | agent-staff-assistant-ci | `../../agent-staff-assistant/pipelines/` | branch policy (PR) | per container agent unit tests + ruff and docker build (no push), validate → gate → plan dev → gate → plan prod |
| agent-sta | agent-staff-assistant-cd | idem | merge to main | per container agent build + push `:<BuildId>` → gate dev → infra (landing zone + agents, digests) → each agent's smoke → its env-dev → gate prod → infra (same digests, approval) → smoke → env-prod |
| agent-sta | agent-staff-assistant-up | idem | lab-up's `lab_prove_dev` / `lab_prove_prod` (pipeline resources `labUpDev` / `labUpProd`) + manual: `environment` auto\|dev\|prod | gate → each agent's image behind env-<env> (prod falls back to env-dev) → infra (approval in prod) → smoke per agent |
| agent-sta | agent-staff-assistant-down | idem | 01:30 UTC daily (`always: true`) + manual: `environment` both\|dev\|prod, `force` | per env: gate → runtime off (`runtime_enabled=false`) |

Azure Repos ignores YAML `pr:` triggers (`pr: none` everywhere): CI runs because the branch policy adds it as build
validation. CD triggers exclude `docs/`, `README.md` (and `bootstrap/` here).

### Across projects

An agent project's pipelines run with the job authorization scope limited to their project and to the repositories
they reference (the bootstrap sets both, in every project). Their job token, the identity *agent-&lt;code&gt; Build
Service (contoso-healthcare)*, is a Reader of `ai-platform` (bootstrap `devops-cross-project.tf`), which lets it
check out `ai-platform/aiplz-platform` (templates, scripts), fetch the Terraform module sources from it
(`git-auth.yml`) and see lab-up for the pipeline trigger; the repository resource is authorised per pipeline across
projects. Nothing in `ai-platform` references an agent: lab-up triggers the agents only by their own pipeline
resources, and an agent's `-down` runs before lab-down. A new agent workload copies `agent-staff-assistant`'s four
pipelines with its own names; a new agent of an existing workload is one more entry in its agent list; no template
here changes.

## How a stack is deployed (ADR-033, ADR-029, ADR-028)

```
gate stage ──► plan_<id> (plan identity, -lock=false, saved plan artifact, hasChanges)
                  └─► apply_<id> only if hasChanges (deployment job on <repo>-<env>: approval on -prod;
                                  apply identity applies the saved plan, then re-plans up to maxPasses)
```

- **Gate** (`templates/stages/env-gate.yml`): reads `lab-state` on `rg-aiplz-net-<env>-eus2` and sets
  `gate.check.isUp`; plan stages run only when it is `true`, so a down environment is skipped before any approval,
  with a warning. Governance has no gate (subscription-wide); platform CI gates its environment stacks as CD does.
- **Teardown** (`templates/jobs/terraform-destroy.yml`): plain jobs with the apply connection, never an environment.
- **Instances**: one Terraform root can run once per file (`files:onboarding/<env>/*.yaml` for the agents,
  `files:onboarding/<env>/landing-zones/*.yaml` for the landing zones), per orphaned state (`orphans:`) or per
  existing state (`states:`); see `../scripts/terraform_stack.py`.
- **Identity**: every Azure step is `AzureCLI@2` with the connection `sc-<repo>-<env>-<plan|apply>` (compile-time
  name), plus the ADO OIDC variables of brief §5.4 for Terraform (`templates/steps/azure-cli.yml`). The common
  `TF_VAR_subscription_id`, `tenant_id`, `location`, `name_suffix` and `environment` come from the variable groups.
- **Paths**: every job checks out aiplz-platform at `$(Pipeline.Workspace)/s/aiplz-platform` and the deployed
  repository at `$(Pipeline.Workspace)/s/<repository>`, whichever pipeline runs it.

## Templates and their parameters (the contract for the other repositories)

Typed parameters; nothing is assumed beyond them and the layout of brief §5.11. Repository aliases: `platformAlias`
is `self` in this repository's pipelines and `platform` elsewhere; the deployed repository's alias is `self` in its
own pipelines and `gwcfg` in lab-up and lab-down. `repository` is `aiplz-platform`, `aiplz-gateway-config` or any
`agent-<name>`, `identity` is `PLATFORM`, `GWCFG` or any `AGENT_<CODE>`: YAML parameters cannot match a pattern, so
`steps/checkout.yml` and `steps/azure-cli.yml` (through which every job and every Azure step pass) insert a failing
step when a value is outside those forms.

| Template | Kind | Parameters (default) |
|---|---|---|
| `templates/stages/terraform-stack.yml` | stages | `stageId`, `displayName`, `environment` dev\|prod, `repository`, `repositoryAlias` (self), `platformAlias`, `identity` PLATFORM\|GWCFG\|AGENT_&lt;CODE&gt;, `root`, `varFiles` ([]), `stateContainer`, `stateKey`, `instances` (single), `instanceVariable` (""), `destroy` (false), `maxPasses` (1), `fetchDepth` (1), `gitAuth` (false), `apply` (true), `after` (""), `dependsOn` ([]), `gateStage` (""), `condition` ("true"), `env` ({}), `planEnv` ({}), `planVariables` ({}) |
| `templates/stages/env-gate.yml` | stages | `stageName`, `environment`, `repository`, `identity`, `role` (plan), `force` (false), `platformAlias`, `dependsOn` ([]), `condition` ("true", ANDed) |
| `templates/jobs/terraform-plan.yml` | jobs | as the stack plus `artifactName`, `variables` |
| `templates/jobs/terraform-apply.yml` | jobs | `environment`, `repository`, `repositoryAlias`, `platformAlias`, `identity`, `displayName`, `root`, `varFiles`, `stateContainer`, `stateKey`, `instanceVariable`, `maxPasses`, `fetchDepth`, `gitAuth`, `artifactName`, `env` |
| `templates/jobs/terraform-destroy.yml` | jobs | `name` (teardown), `displayName`, `environment`, `repository`, `repositoryAlias`, `platformAlias`, `identity`, `stateContainer`, `units` (list of `{title, command: destroy\|converge, root, stateKey, varFiles, instances, instanceVariable, env}`, every key present), `fetchDepth`, `gitAuth` |
| `templates/jobs/env-gate.yml` | jobs | `environment`, `repository`, `identity`, `role`, `force`, `platformAlias` |
| `templates/jobs/lab-state.yml` | jobs | `environment`, `state` up\|down, `platformAlias` |
| `templates/jobs/container-app-job.yml` | jobs | `name` (smoke), `displayName`, `environment`, `workloadCode`, `agent` (`<name>:<code>`), `stateContainer` ("" = `tfstate-agent-<workloadCode>`), `stateKey` ("" = `<env>/infra.tfstate`), `repository` (`agent-<name>`), `identity` ("" = `AGENT_<WORKLOADCODE>`), `platformAlias`, `timeoutMinutes` (15), `condition` (succeeded()) |
| `templates/jobs/validate.yml` | jobs | `repository`, `repositoryAlias`, `platformAlias`, `roots` (bash globs), `gitAuth` |
| `templates/steps/checkout.yml` | steps | `platformAlias`, `repository` (aiplz-platform; checked), `repositoryAlias` (self), `fetchDepth` (1) |
| `templates/steps/azure-cli.yml` | steps | `displayName`, `name` (""), `serviceConnection`, `identity` (e.g. PLATFORM_PLAN, AGENT_STA_APPLY; checked), `script`, `workingDirectory`, `terraformVariables` (false), `env` ({}), `condition` |
| `templates/steps/install-terraform.yml` | steps | `repository`, `alsoInstall` ([]: tflint, checkov) |
| `templates/steps/git-auth.yml` | steps | none |

Each repository's `pipelines/stages/deploy.yml` takes `environment`, `mode` up\|down, `apply`, `gateStage`,
`dependsOn`, its own and the platform's alias, plus: platform `includeGovernance`; agent `agents` (the workload's
container agents, `<name>:<code>`), `imageSource` build\|envTag\|current, `imageStage`, `smokeTest`, `promoteTag`,
`condition`. Their last stages, to chain on:

| deploy.yml | mode up | mode down |
|---|---|---|
| aiplz-platform | `plan_platform_<env>_gateway`, `apply_platform_<env>_gateway` | `platform_<env>_down` |
| aiplz-gateway-config | `plan_gwcfg_<env>_landing_zone_orphans`, `apply_gwcfg_<env>_landing_zone_orphans` | `gwcfg_<env>_down` |
| agent-staff-assistant (its own project) | `agent_<env>_smoke` (smokeTest) or `plan_/apply_agent_<env>_infra` | `agent_<env>_down` |

Step outputs other stages read: `gate.check.isUp`, `plan.plan.hasChanges`, `image.image.images` (JSON agent → image
by digest), `image.image.ref_<name>_<code>` (one per agent), `image.image.runtimeEnabled`.

## Scripts (`../scripts/`, Python 3 standard library, `set -euo pipefail` for bash)

| Script | Used by |
|---|---|
| `terraform_stack.py` | plan, apply, destroy, converge one root (all instances) |
| `lab_state.py` | gate (every CD, lab-up, lab-down, each agent's -up and -down) |
| `container_app_job.py` | one agent's smoke test (start, wait ≤ 15 min, logs; job named by the infra state output `agents`) |
| `image_tags.py` | per container agent: build digest, env-tag resolve and move (`docker buildx imagetools`), CI's current image |
| `list_orphan_states.py` | your terminal: which agent onboarding and landing-zone states CD would destroy |
| `t2_public_refused.py`, `t9_gateway_public_access.py` | lab-up's `lab_prove_<env>` (and your terminal) |
| `t7_showback.py`, `t10_policy_denies.py`, `t11_pii_logs.py`, `t12_foundry_agent.py`, `t13_usage_events.py` | your terminal (guide page 13; T11 takes the smoke report's T11 `operation_id`, T13 the T1 `operation_id` where the usage pipeline is on; T12 needs your `az login` with Foundry User on the landing zone's Foundry project and your address in its `allowed_ip_ranges`) |
| `deploy_usage_ledger.py` | CD and lab-up, stage `platform_<env>_usage_ledger` after the monitoring stack (ADR-051): `check` (plan identity) compares the usage ledger function's package with the app's tag, `deploy` (apply identity, deployment job) zip-deploys a changed package; nothing where `usage_pipeline_enabled` is false |
| `check_pipelines.py`, `ado_expand.py` | CI and `make python`: every template reference and parameter (aliases through each pipeline's `resources`, also `<project>/<repository>` names across projects); the expanded stage graph of every pipeline for every parameter value, pipeline resources and their downloads included (`tests/test_pipeline_graph.py`) |
| `install-tools.sh` | pinned Terraform (SHA-256 checked), tflint and checkov (`tool-versions.env`) |

Tool versions: Terraform = `TERRAFORM_VERSION` of `vg-aiplz-common` (from `/.terraform-version`), tflint and checkov in
`tool-versions.env`, Python test tools in `../scripts/requirements-dev.txt`.

## Minutes

A merge that changes one stack: one gate, five plans, one apply per environment that is up (≈ 10–15 min for dev).
lab-up of one environment: ≈ 15–25 jobs, most skipped or short, then each agent's -up (≈ 5 jobs); lab-down of two
down environments: two gate jobs (≈ 1 min), the same for each agent's -down. Approvals in a lab-up of prod: one per
prod stage that has changes, in each project.

## First runs

- A push to a pipeline whose definition the bootstrap created before its YAML existed starts no run: each CD runs by
  hand once (bootstrap README, 2.4; guide 2.6, 2.7).
- `AzureCLI@2` authorises the job for its connection, and the Terraform azurerm provider and backend refresh their
  OIDC token with `ARM_OIDC_AZURE_SERVICE_CONNECTION_ID` + `System.AccessToken`, so long applies keep their token.
- Approvals list the persona groups; the bootstrap authorises every resource per pipeline, so no run asks to
  *Permit*.

## verify on the first deployment

- ADR-047: lab-up's `lab_prove_<env>` triggers the agent's `-up` across projects (stage filter, folder in `source`,
  two resources on one source), `Resources.TriggeringAlias` is set in stage conditions, the agent's apply job
  downloads only its own plan, and the agent project's build identity can read aiplz-platform and lab-up.
- `docker buildx imagetools create --prefer-index=false` keeps the tested digest (the first tag move after a green
  smoke test).
- The prod-only paths: lab-up and the CD pipelines in prod (approvals on `aiplz-platform-prod`,
  `aiplz-gateway-config-prod` and `agent-<name>-prod`, for example `agent-staff-assistant-prod`), `-up`'s fallback from `env-prod` to `env-dev`, and lab-down
  of prod.
