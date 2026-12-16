# zava-ai-gateway-config

Environment values and access contracts for the AI gateway (`zava-ai-platform/gateway`). App teams
submit contracts by pull request; AI-Platform-Ops approve, plus Security-Ops for PHI workloads
(gateway-config ADR-0001, ADR-0003).

**Status: dev and prod values written; they plan against the gateway stacks with mocked providers
(`zava-ai-platform/gateway/scripts/ci/check-config.sh`), which `pipelines/ci.yml` runs on every PR.
Nothing deployed.**

- Design: [docs/design.md](docs/design.md) · Decisions: [docs/adr/README.md](docs/adr/README.md) (ADR-0001–0003, 0100–0102)
- Gateway code and its differences from upstream: [../zava-ai-platform/gateway/README.md](../zava-ai-platform/gateway/README.md)
- Overall architecture: [../zava-platform/docs/architecture.md](../zava-platform/docs/architecture.md)

## Layout (gateway-config ADR-0100)

```text
<env>/                         dev, prod
├── common.tfvars              every stack: workload aigw, environment, eastus2, alz_spoke, healthcare tags
├── network.tfvars             subnets in the vended spoke, APIM VNet mode
├── platform.tfvars            APIM, Foundry + models, Key Vault, usage pipeline, API Center, AI trace workspace
├── gateway-config.tfvars      Entra JWT (app-aigw-<env>), PII + content safety settings
├── llm-backend-onboarding.tfvars  LLM APIs, LLM logging
└── access-contracts/
    ├── <use-case>.tfvars      one contract = one Terraform state (access-contracts/<use-case>.tfstate)
    └── *.tfvars.example       never applied: TEMPLATE, contracts waiting for an API
pipelines/ci.yml               PR and push validation (ADR-0102)
```

`app-hosting.tfvars` (App Service Environment) is absent: it belongs to the production profile.
No subscription IDs are committed: pipelines set `TF_VAR_subscription_id` from the variable group
`vg-aigw-<env>`; everything else is found by name.

## Environments

| | dev | prod |
|---|---|---|
| APIM | Developer, `internal` VNet | StandardV2, VNet integration + private endpoint, public off (run on demand) |
| Models (Data Zone Standard) | gpt-5-nano 50k TPM, text-embedding-3-small 100k TPM | gpt-5-nano 100k TPM, text-embedding-3-small 100k TPM |
| Built-in LLM message log | on (ai-platform ADR-0028 test, synthetic data) | off until that test passes |
| Usage pipeline | Logic App WS1, private endpoint, public off | same |

## Access contracts

| Contract | APIs | Models | Limits | Role |
|---|---|---|---|---|
| `ska-assistant` | Universal LLM, Azure OpenAI | gpt-5-nano | dev 10k TPM / 1M a month; prod 20k / 2M (ska ADR-0004) | Model.Invoke |
| `ska-search-embeddings` | Azure OpenAI | text-embedding-3-small | 50k TPM / 1M a month | Model.Invoke |
| `portal-backend` (`.example`) | the assistant's agent API, once published | — | 60 calls/minute, 100k a month | Agent.Invoke |

A new contract: copy `access-contracts/TEMPLATE.tfvars.example` to `<use-case>.tfvars` in `dev/` (and
later `prod/`). Every contract needs the subscription key **and** an Entra token for `app-aigw-<env>`
with an app role; the default limits are 10,000 tokens per minute and 1,000,000 a month; PII
anonymisation and content safety always apply and can't be changed per contract (ai-platform ADR-0011,
ADR-0031, ADR-0105; gateway-config ADR-0002). The caller's identity gets the app role through
`zava-platform/identity/assignments`.

## Checking a change locally

```bash
cd ../zava-ai-platform/gateway
for s in stacks/*; do terraform -chdir=$s init -backend=false >/dev/null; done
scripts/ci/check-config.sh dev prod
```

## CI (`pipelines/ci.yml`, gateway-config ADR-0102)

On every push to `develop`/`main` and as PR build validation: `terraform fmt -check -recursive`, gitleaks over
the history, and `check-config.sh dev prod` from `zava-ai-platform/gateway` against this checkout (the
three repositories side by side, ai-platform ADR-0182). The gateway code is `zava-ai-platform` **main**
for `main`, `release/*`, `hotfix/*` and PRs into `main`, its **develop** otherwise; only that job runs.
A merged change is then deployed by the gateway pipeline, which this repository's pushes trigger
(ai-platform ADR-0180).

### Wiring it (bootstrap or an admin; nothing here calls Azure DevOps)

1. Pipeline definition `zava-ai-gateway-config-ci` on this repository, `pipelines/ci.yml`, default
   branch `main`; authorized for the agent pool and the `zava-ai-platform` and `zava-platform`
   repositories (or a Project Administrator permits them on the first run).
2. Blocking build-validation policies on `develop` and `main` (valid 12 hours, as bootstrap's), next to the
   reviewer policies: AI-Platform-Ops, plus Security-Ops for PHI contracts (ADR-0001, ADR-0003).

In bootstrap (`zava-platform/bootstrap/main.pipelines.tf`, the pattern of its platform pipelines):

```hcl
resource "azuredevops_build_definition" "gateway_config_ci" {
  project_id = azuredevops_project.this.id
  name       = "zava-ai-gateway-config-ci"
  path       = "\\zava-ai-gateway-config"

  ci_trigger {
    use_yaml = true
  }

  repository {
    repo_type   = "TfsGit"
    repo_id     = azuredevops_git_repository.this["zava-ai-gateway-config"].id
    branch_name = "refs/heads/main"
    yml_path    = "pipelines/ci.yml"
  }
}

resource "azuredevops_branch_policy_build_validation" "gateway_config" {
  for_each = local.protected_branches # refs/heads/main, refs/heads/develop

  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    display_name        = "zava-ai-gateway-config-ci validation"
    build_definition_id = azuredevops_build_definition.gateway_config_ci.id
    valid_duration      = 720

    scope {
      repository_id  = azuredevops_git_repository.this["zava-ai-gateway-config"].id
      repository_ref = each.value
      match_type     = "Exact"
    }
  }
}
```

Plus `azuredevops_pipeline_authorization` for the agent queue (`type = "queue"`) and both repositories
(`type = "repository"`, `resource_id = "<project id>.<repository id>"`).
