# gateway

The Zava AI gateway: a fork of Microsoft's
[Azure/terraform-ai-gateway-landing-zone](https://github.com/Azure/terraform-ai-gateway-landing-zone)
(Terraform port of the AI Citadel Governance Hub) at commit `74bddfd`, release 1.0.3 — see
[UPSTREAM.md](UPSTREAM.md). Design: [../docs/design.md](../docs/design.md#part-a--gateway); decisions:
ai-platform ADR-0001–0016, 0027–0031 and the fork's own ADR-0100–0107 ([../docs/adr](../docs/adr)).
Environment values and access contracts: [zava-ai-gateway-config](../../zava-ai-gateway-config/README.md).

**Status: written and tested with mocked providers; nothing deployed.** Every stack and module passes
`terraform fmt -check`, `terraform validate` and its `terraform test` suite, and the committed dev and
prod values of the config repository plan against every stack (`scripts/ci/check-config.sh`).

## Stacks, state and apply order

One Terraform state per stack in the state account subscription vending creates for the gateway
(`rg-tfstate-aigw-<env>-eus2-001`, container `<env>`; platform ADR-0085). Var files are in
`zava-ai-gateway-config/<env>/`; every stack also reads `<env>/common.tfvars`.

| # | Stack | State key | Var file | Creates |
|---|---|---|---|---|
| 1 | `stacks/network` | `network.tfstate` | `network.tfvars` | APIM /24, private endpoint /26, Logic App /26 subnets + NSGs in the vended spoke; the dev APIM route table |
| 2 | `stacks/app-hosting` | `app-hosting.tfstate` | `app-hosting.tfvars` — **absent in the lab** | App Service Environment v3 (production profile only, ai-platform ADR-0030) |
| 3 | `stacks/platform` | `platform.tfstate` | `platform.tfvars` | APIM, Foundry account + models, Key Vault, Event Hub, Cosmos DB, Logic App Standard, API Center, AI trace workspace + App Insights, managed identities |
| 4 | `stacks/gateway-config` | `gateway-config.tfstate` | `gateway-config.tfvars` | named values (JWT, PII, Content Safety), shared policy fragments, Content Safety backend |
| 5 | `stacks/llm-backend-onboarding` | `llm-backend-onboarding.tfstate` | `llm-backend-onboarding.tfvars` | LLM backends/pools from the Foundry deployments, Universal LLM API (`/models`), Azure OpenAI API (`/openai`) |
| 6 | `stacks/access-contracts` (× N) | `access-contracts/<use-case>.tfstate` | `access-contracts/<use-case>.tfvars` | per contract: APIM product, subscription, policy, Key Vault secrets |

Apply order 1 → 6 (destroy in reverse). Prerequisites: vending has created the subscription's workload
resource group `rg-aigw-<env>-eus2-001`, the spoke, route table, state and identities; the identity stack
has created `app-aigw-<env>`; the platform layer has the policy exemptions (`Deny-Apim-Sku-Vnet` for the
prod APIM, `Deny-Storage-Shared-Key` for the Logic App storage) and the gateway's firewall rules.

Pipelines: [`../pipelines/gateway.yml`](../pipelines/README.md) (ai-platform ADR-0180–0182, built on the
shared templates of `zava-platform/pipelines`) deploys one environment per run: `develop` → dev,
`main` → prod after approval on `aigw-prod`, `release/*`/`hotfix/*` plan prod; a push to the config
repository's `develop`/`main` runs it too; `action: destroy` runs the stacks in reverse. Each stack runs
in `stacks/<stack>` with `-var-file=<config>/<env>/common.tfvars -var-file=<config>/<env>/<stack>.tfvars`,
the backend from the variable group `vg-aigw-<env>` plus `-backend-config=key=<state key>`, and
**`TF_VAR_subscription_id` set from the group's `ARM_SUBSCRIPTION_ID`** (the config repository doesn't
commit subscription IDs); the access contracts are found at run time in `<env>/access-contracts/`.
`../pipelines/ci.yml` runs `task lint`'s rules, `task test`, `task check-config`, checkov and gitleaks
(ADR-0183, ADR-0184); `../pipelines/drift.yml` plans every stack and contract nightly and raises an Azure
Boards issue on drift (ADR-0185).

### Rights of the pipeline identities (per environment)

| Stack | apply (`id-aigw-apply-<env>-eus2-001`) | plan (`id-aigw-plan-<env>-eus2-001`) |
|---|---|---|
| network | Contributor on `rg-aigw-<env>-eus2-001` (NSGs, APIM route table); Network Contributor on `rg-aigw-network-<env>-eus2-001` (subnets, route table and NSG joins) | Reader |
| app-hosting | Contributor on the workload RG; Network Contributor on the spoke RG | Reader |
| platform | Contributor + Role Based Access Control Administrator (conditioned: no Owner/UAA/RBAC Admin) on the workload RG — managed-identity, Key Vault, Cognitive Services, Event Hub, Cosmos DB and monitoring role assignments; `subnets/join/action` on the spoke subnets (Network Contributor); it makes itself Key Vault Administrator. Later: `privateLinkScopes/scopedResources/write` on the hub AMPLS `ampls-hub-eus2-001` (sub-platform) | Plan Reader role (below) + Key Vault Secrets User (granted by the platform stack by name) |
| gateway-config | Contributor on the workload RG; **Microsoft Graph `Application.Read.All`** (reads `app-aigw-<env>` by name) | Plan Reader role + **Graph `Application.Read.All`** |
| llm-backend-onboarding | Contributor on the workload RG | Plan Reader role |
| access-contracts | Contributor on the workload RG (incl. `subscriptions/listSecrets/action`); Key Vault data plane (Key Vault Administrator from the platform stack) | Plan Reader role + Key Vault Secrets User |

**Plan Reader role:** plain Reader isn't enough once resources exist: refreshing them calls list
actions. Upstream's bootstrap gave its plan identity a custom role on the workload RG — `*/read` plus
`Microsoft.ApiManagement/service/*/listSecrets/action`, `.../*/listValue/action`,
`Microsoft.CognitiveServices/accounts/listKeys/action`, `Microsoft.DocumentDB/databaseAccounts/listKeys|readonlykeys|listConnectionStrings/action`,
`Microsoft.OperationalInsights/workspaces/sharedKeys/action`, `Microsoft.Storage/storageAccounts/listKeys/action`,
`Microsoft.Web/sites/config/list/action`, data action `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read`.
Vending should create the same for `id-aigw-plan-<env>-eus2-001`. Both identities also need the state
container (Blob Data Contributor / Reader) and network reach to the private endpoints (the Managed
DevOps Pool through the hub).

## Changes from upstream

| Area | Change | ADR |
|---|---|---|
| Removed | `stacks/bootstrap`, `stacks/identity`, `.github/` (GitHub workflows), `examples/`, `environments/`, `modules/gateway-entra-app`, `scripts/entra_id_setup.py`; upstream's CI leftovers `.pre-commit-config.yaml`, `.checkov.yaml`, `.checkov.baseline`, `.gitleaks.toml`, `scripts/ci/changed-stacks.sh`, `scripts/ci/plan-summary.sh` (CI is `../pipelines/ci.yml` with the repository-root configs) | ai-platform 0030, 0107, 0183 |
| Versions | Exact pins azurerm 4.81.0, azapi 2.13.0, azuread 3.10.0, random 3.9.1, time 0.14.2, modtm 0.4.0, archive 2.8.1, null 3.3.2; `required_version = "~> 1.14"`; `.terraform-version` 1.16.5; lock files with linux_amd64, darwin_arm64, darwin_amd64, windows_amd64 hashes | 0107 |
| Backend | `backend "azurerm" {}` in every stack, configured by the pipeline (was a container per stack) | 0107 |
| Naming | `modules/naming` wraps `zava-platform/modules/naming` (relative path `../../../../zava-platform/modules/naming` until modules are consumed by git tag, platform ADR-0089): CAF names, suffix only for globally unique names, `app-aigw-<env>`, `log-aigw-trace-<env>-eus2-001`, `pep-*` private endpoints, NSG/route table names follow their subnet, App Insights `appi-<base>-<purpose>`; new keys `network_resource_group`, `route_table`, `route_table_apim`, `state_resource_group`, `pipeline_plan`, `pipeline_apply`, output `foundry_prefix` | 0100 |
| Tags | `naming.tf` applies `zava-platform/modules/tags` (healthcare set) from the new common variable `tagging`; upstream's `workload/environment/stack/managed-by` tags removed | 0100 |
| Common inputs | `environment` dev/prod, `location` eastus2/centralus, `naming.instance`, `naming.unique_seed` 4 characters, `tagging`, `enable_telemetry` default false | 0100 |
| Network | alz_spoke: vended VNet, address space and route table found by name; subnets use the vended route table; classic APIM subnet gets its own (`ApiManagement → Internet`); `address_space` defaults to the vended /22 | 0101 |
| Platform | alz_spoke without a `network` object finds the subnets by name, DNS zone groups by policy; `pipeline_identities.lookup` (plan identity → Key Vault Secrets User); `apim_logging.frontend_body_bytes` (0); `monitoring.apim_log_categories`, `monitoring.retention_in_days`; Foundry project `proj-aigw-gateway` | 0101, 0102 |
| App hosting | alz_spoke finds the ASE subnet and spoke by name | 0101 |
| Telemetry modules | `apim-telemetry`: frontend body bytes and an explicit category list for the diagnostic setting; `monitoring`: workspace retention variable, CAF component names; `gateway-api`: separate frontend body bytes | 0102 |
| PII + content safety | gateway-config: fragments `llm-safety-settings` and `content-safety`, variable `llm_safety`, PII/content-safety features can't be off; llm-backend-onboarding: both LLM API policies anonymise (fail closed, non-JSON POST → 415), run content safety, de-anonymise and write the PII audit event; the stack requires those fragments; Unified AI, AI Model Inference and Realtime APIs rejected | ai-platform 0031, 0103 |
| LLM logging | llm-backend-onboarding `llm_logging` (built-in LLM messages `all`/`none`, anonymised backend bodies to App Insights, never caller bodies) | 0102 |
| Contracts | `jwt_required` default true and mandatory, `required_roles` from the three app roles (default `Model.Invoke`), default token limit 10k TPM / 1M a month, `policy_xml` rejected, Foundry project default `proj-aigw-gateway` | 0105 |
| Tests | Unit tests adapted (East US 2, new names, healthcare tags) plus new cases for every change; `tests/examples.tftest.hcl` plan the config repository's values (`scripts/ci/check-config.sh` replaces `check-examples.sh`) | 0107 |
| Tooling | Taskfile reads `../../zava-ai-gateway-config/<env>`, backend `.backend/<env>.hcl`, keys `<stack>.tfstate` / `access-contracts/<use-case>.tfstate`, no bootstrap/identity/entra-setup tasks, new `check-config`; `scripts/ci` run from the gateway folder; Python tools and notebooks read the config repository and compute Zava names (`AIGW_CONFIG_DIR`, `TF_VAR_subscription_id`) | 0107 |
| Docs | `docs/` kept as upstream reference with a banner; links to removed folders point to upstream at `74bddfd` | 0107 |

Unchanged: the stack model and deterministic-name lookups, write-only secrets, routing, policy fragments
other than the above, the usage pipeline (`logicapp-src/`), the validation notebooks.

## Cost (lab profile, approximate, per month)

| | dev | prod (when on) |
|---|---|---|
| API Management | Developer ~$50 | StandardV2 1 unit ~$700 |
| Logic App Standard WS1, 1 worker + storage | ~$150 | ~$150 |
| Private endpoints (9 dev, 10 prod) | ~$66 | ~$73 |
| Event Hub Standard 1 TU | ~$22 | ~$22 |
| Cosmos DB serverless, Key Vault, Log Analytics / App Insights (30 days), API Center Free | ~$15 | ~$15 |
| Foundry: gpt-5-nano, embeddings, Language PII, Content Safety | pay per use, a few $ | pay per use |
| **Total** | **~$300** | **~$960** |

Both exceed the subscription budgets in the design (sub-aigw-dev $100, sub-aigw-prod $200): prod is
meant to run only on demand (lab on/off pipeline, platform ADR-0059); dev needs either the same on/off
schedule or a higher budget — an owner decision.

## Running locally

```bash
export TF_VAR_subscription_id=<sub-aigw-dev ID>
mkdir -p .backend && $EDITOR .backend/dev.hcl   # values from vg-aigw-dev; gitignored
task apply STACK=network ENV=dev                 # or: task up ENV=dev / task contract ENV=dev USE_CASE=ska-assistant
task test                                        # mocked unit tests of every module and stack
task check-config                                # plan the committed dev/prod values with mocked providers
```

Without Task: `terraform -chdir=stacks/<stack> init -backend=false && terraform -chdir=stacks/<stack> test -filter=tests/unit.tftest.hcl`.
This folder is inside OneDrive on the owner's laptop: set `TF_DATA_DIR` outside it.

## Known gaps

- The relative paths to `zava-platform/modules/{naming,tags}` need `zava-platform` checked out
  next to `zava-ai-platform` until the modules are referenced by git tag; the pipelines do that
  (ai-platform ADR-0182).
- Rights from the platform layer, now in place: joining the hub AMPLS (`existing_private_link_scope_id`
  set in both `platform.tfvars`; vending grants the AMPLS role from the definition's `access.hub_ampls`), the
  plan identities' list actions (vending assigns "Zava Landing Zone Plan Reader" instead of Reader),
  both platform ADR-0123; Graph `Application.Read.All` from `identity/assignments` (platform ADR-0121);
  `GatewayLlmLogs` kept out of the central workspace by policy (platform ADR-0124).
- Live checks still to do: the ADR-0028 LLM-log test in dev; that Foundry managed agents and AI Search
  can reach the internal dev APIM (the agent landing zone session flagged that model calls from a Foundry
  connection may come from Microsoft's managed network, not the agent subnet).
