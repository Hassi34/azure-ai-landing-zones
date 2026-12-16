# bootstrap

Everything the pipelines need before the first pipeline can run: Terraform state, the pipeline identities and their
rights, the resource groups every stack deploys into (a mini subscription vending), the Azure DevOps project of the
platform team and **one Azure DevOps project per agent workload** (workload vending, [ADR-047](../docs/adr/ADR-047-one-devops-project-per-agent-team.md);
one workload = one owner, one data and compliance scope, one landing zone per environment, several agents:
[ADR-052](../docs/adr/ADR-052-one-landing-zone-per-agent-workload.md)).
**Run from your laptop** (guide steps 2.1–2.4), with your own rights; from then on only pipelines change the estate,
and the bootstrap runs again only to vend or change a workload (a new agent of an existing workload needs no
bootstrap run). Root configuration, not environment-scoped (no
`environment` variable).

| Area | What it creates | Decisions |
|---|---|---|
| Resource groups | `rg-aiplz-tfstate-eus2`, `rg-aiplz-cicd-eus2`; per env `rg-aiplz-{net,mon,ai,gw}-<env>-eus2`; per agent workload `rg-agent-<code>-shared-eus2` and per env `rg-agent-<code>-<env>-eus2`. `rg-aiplz-net-<env>-eus2` starts with `lab-state = down` (changes ignored) | brief §5.1, ADR-029 |
| State | `staiplztf<sfx>`: Entra only (shared keys off), ZRS, TLS 1.2, versioning, 30-day soft delete, public endpoint (lab compromise), `prevent_destroy`; containers `tfstate-bootstrap`, `tfstate-platform`, `tfstate-gateway-config`, per workload `tfstate-agent-<code>` | ADR-011, ADR-030 |
| Registry | per workload `cragent<code><sfx>` (one repository per container agent): ACR Basic, admin user off, anonymous pull off (lab compromise "Container images") | ADR-012 |
| Identities | 4 user-assigned identities per repository `id-<aiplz-platform\|aiplz-gwcfg\|agent-<code>>-<plan\|apply>-<env>` in `rg-aiplz-cicd-eus2` (12 with one workload), each federated with one service connection `sc-<repo>-<env>-<plan\|apply>` (issuer and subject from the connection) | ADR-022 |
| Azure rights | data.py PIPELINE_IDS + ADR-030: Reader on the network RG for all; RBAC Administrator only with an ABAC allow-list; custom role *aiplz Terraform Plan Reader* for plans; *aiplz Gateway Key Writer* for gateway-config on each workload's RG; *aiplz Deleted API Management Reader* (platform apply) and *aiplz Deleted Key Vault Reader* (agent apply) on the subscription, so azurerm recovers a soft-deleted gateway or vault; governance rights for the prod platform apply identity; persona groups' read roles (guide page 06) | ADR-026, ADR-030 |
| Microsoft Graph | Application.Read.All (platform plan + apply), Application.ReadWrite.OwnedBy (platform apply) | ADR-030 |
| Azure DevOps, platform | project `ai-platform`: repositories `aiplz-platform`, `aiplz-gateway-config`; their 8 connections and 4 environments; pipelines `aiplz-platform-ci/-cd`, `lab-up`, `lab-down`, `aiplz-gateway-config-ci/-cd` | ADR-016, ADR-028 |
| Azure DevOps, per agent workload | project `agent-<code>`: repository `agent-<name>` (empty; it holds every agent of the workload), its 4 connections and 2 environments, pipelines `<repo>-ci`, `-cd`, `-up`, `-down`; the team is Contributor, platform engineers and Security are Readers; its pipelines' build identity reads the platform project (`devops-cross-project.tf`) | ADR-047, ADR-052 |
| Azure DevOps, every project | pipeline settings at their strictest (job scope limited to the project and to referenced repositories, no queue-time variables, no public metadata or badges); workload-identity-federation service connections; approvals on the `-prod` environments (persona groups); branch control (main only) on the prod apply connections; variable groups `vg-aiplz-common`, `vg-aiplz-dev`, `vg-aiplz-prod` (the same names everywhere, each with its own project's values); per-pipeline authorisations; persona groups' repository and pipeline rights; branch policies on main when `enable_branch_policies` (and, for a workload, its `branch_policies`) is true | ADR-016, ADR-047 |

The pipeline YAML the definitions point at is in `../pipelines/` and in the other two repositories' `pipelines/`
(see `../pipelines/README.md`).

## Before you start

- Owner on `sub-platform`; Global Administrator or Privileged Role Administrator (the Graph grants).
- Organisation owner (or Project Collection Administrator) in `dev.azure.com/contoso-healthcare`.
- The five persona groups and their object IDs (guide 1.9); the resource providers registered (guide 1.3;
  `Microsoft.HealthDataAIServices` only for the optional de-identification service).
- Terraform 1.14.5 (`../.terraform-version`), Azure CLI, git with Git Credential Manager.

### Personal access token (guide 2.1)

Copy the new token in the browser (copy icon), then run this in the terminal you will use for 2.2–2.4. It reads the
clipboard (no prompt), keeps the token in that terminal only and clears the clipboard. Never paste the token anywhere;
if it is ever visible, revoke it and create a new one.

```bash
AZDO_PERSONAL_ACCESS_TOKEN="$(pbpaste | tr -d "[:space:]")"; pbcopy </dev/null; if printf %s "$AZDO_PERSONAL_ACCESS_TOKEN" | grep -Eq "^[A-Za-z0-9._~+/=-]{40,}$"; then export AZDO_PERSONAL_ACCESS_TOKEN; echo "PAT received (${#AZDO_PERSONAL_ACCESS_TOKEN} characters). Clipboard cleared."; else unset AZDO_PERSONAL_ACCESS_TOKEN; echo "No PAT in the clipboard: copy the token in the browser (copy icon), then run this line again."; fi
```

The Azure DevOps provider signs in with `AZDO_PERSONAL_ACCESS_TOKEN`. **The provider documents no per-resource scope
list** (it only says a Full access token works but grants more than needed). The custom scopes this code needs, as
far as its resources go, with a one-day expiry:

| Scope | Access | For |
|---|---|---|
| Project and Team | Read, write & manage | the projects and their pipeline settings; Entra groups in the organisation (`azuredevops_group`) |
| Code | Read, write & manage | repositories, branch policies |
| Build | Read & execute | the pipeline definitions |
| Pipeline Resources | Use & manage | pipeline authorisations of connections, environments, variable groups, repositories (also across projects), the queues |
| Service Connections | Read, query & manage | the connections, branch control on them |
| Environment | Read & manage | the environments and their approvals |
| Variable Groups | Read, create & manage | the three variable groups of each project |
| Agent Pools | Read | looking up the hosted queue "Azure Pipelines" of each project |
| Graph | Read & manage | materialising the persona groups |
| Identity | Read & manage | group memberships (Contributors, Readers); looking up an agent project's build identity |
| Security | Manage | repository and pipeline permissions of the persona groups |
| Deployment Groups | Read & manage | group memberships (the provider's documented need) |
| Work Items (read), Token Administration (read & manage), Tokens (read & manage) | as stated | the provider needs them for projects and group lookups |

A `401 Unauthorized` names the API that refused: edit the token, add that scope (the token value stays the same),
plan again. If a plan ever wants to replace the project, stop. verify on the first deployment: these scopes let the
provider set the projects' pipeline settings. If it refuses them, the fallback is a **Full access** token with a
one-day expiry, used for that apply only and revoked right after it.

## Run book

```bash
# Terminal with the variables block of guide 1.2 (LAB, TENANT_ID, SUB_ID) and the PAT of 2.1
cd "$LAB/aiplz-platform/bootstrap"
export TF_DATA_DIR=/tmp/tfdata/aiplz-bootstrap TF_PLUGIN_CACHE_DIR=/tmp/tf-plugin-cache
mkdir -p "$TF_PLUGIN_CACHE_DIR"
az login --tenant "$TENANT_ID" && az account set --subscription "$SUB_ID"
```

### 2.2 Bootstrap with local state

```bash
# git-ignored settings file with the five group object IDs (four personas + grp-agent-sta-devs in agent_workloads), looked
# up by name (stops you if one is missing)
cp bootstrap.tfvars.example bootstrap.auto.tfvars && for k in platform_engineers=grp-aiplz-platform-engineers gateway_operators=grp-aiplz-gateway-operators security=grp-aiplz-security finops=grp-aiplz-finops developers_group_object_id=grp-agent-sta-devs; do id=$(az ad group show --group "${k#*=}" --query id -o tsv) && sed -i '' "s|^\( *${k%%=*} *= *\)\"00000000-0000-0000-0000-000000000000\"|\1\"$id\"|" bootstrap.auto.tfvars; done
grep -q "00000000-0000-0000-0000-000000000000" bootstrap.auto.tfvars && echo "STOP: a group ID is missing" || echo "All five group IDs filled in."
cp backend_override.tf.example backend_override.tf     # git-ignored: local state for this first run only
terraform init
terraform plan -out=tfplan
terraform show -no-color tfplan | grep -E "^  # |^Plan:"   # only creates
terraform apply tfplan                                  # ends with a 120 s wait for role propagation
terraform output                                        # name_suffix (export SFX=...), state account, project URL
```

Then add the two test users to Azure DevOps (Organization settings → Users → Basic, projects `ai-platform` and
`agent-sta`). Azure DevOps creates a default repository named after each project, which nothing uses: delete it
(Project settings → Repositories → `ai-platform` / `agent-sta` → … → Delete), so the repository picker opens on the
lab's repositories.

If the apply stops at `data.azuredevops_identity_user.workload_build_service` ("Could not find user"), the agent project's
build identity does not exist yet: apply again a minute later, or add **agent-sta Build Service (contoso-healthcare)**
to the platform project's **Readers** by hand (Project settings → Permissions → Readers → Members → Add) and report it.

### 2.3 Move the state into Azure

```bash
terraform output -raw backend_hcl > bootstrap.backend.hcl   # git-ignored
rm backend_override.tf
terraform init -migrate-state -backend-config=bootstrap.backend.hcl   # answer yes
rm terraform.tfstate terraform.tfstate.backup tfplan
az storage blob list --account-name "staiplztf$SFX" --container-name tfstate-bootstrap --auth-mode login \
  --query "[].name" -o tsv                                   # bootstrap/bootstrap.tfstate
```

`403 AuthorizationPermissionMismatch`: your data role has not propagated yet; wait 5–10 minutes and run the init again.

### 2.4 Push, tag, branch policies, revoke

Push `aiplz-platform` first, **with the tag `v1.0.0` and the branch `release/v1`**: the other repositories' pipelines
take the shared templates from `aiplz-platform@refs/heads/release/v1` (a protected branch: prod's branch check refuses
a tag, ADR-054), and their Terraform takes `modules/naming` and `modules/agent-landing-zone` from
`...//modules/<name>?ref=v1.0.0`. Each repository goes to its own project: `agent-staff-assistant` to
`agent-sta` (`terraform output repository_urls`).

```bash
for r in ai-platform/aiplz-platform ai-platform/aiplz-gateway-config agent-sta/agent-staff-assistant; do
  cd "$LAB/${r#*/}" || break
  git init -b main && git add -A
  if git diff --cached --name-only | grep -E '\.tfstate|\.auto\.tfvars|\.terraform/|backend\.hcl|tfplan|_override\.tf$'; then
    echo "STOP: a local-only file is staged in ${r#*/}"; break
  fi
  git commit -qm "Initial import"
  git remote add origin "https://dev.azure.com/contoso-healthcare/${r%%/*}/_git/${r#*/}"
  git push -u origin main
  if [ "${r#*/}" = aiplz-platform ]; then git tag v1.0.0 && git push origin v1.0.0 main:refs/heads/release/v1; fi
done
```

The pushes start no runs: the bootstrap created the pipeline definitions before their YAML existed, and Azure DevOps
does not trigger such a definition on that first push. Run `aiplz-platform-cd` by hand once (Pipelines →
`aiplz-platform-cd` → Run pipeline, branch `main`): it applies the subscription-wide governance stack (policies,
budget) and **asks for the `aiplz-platform-prod` approval once — approve it**. Both environments are `down`
(ADR-029), so every environment stage is skipped with a warning. The gateway-config and agent CD pipelines run by
hand in 2.6 and 2.7. No run asks to *Permit* a resource: the bootstrap authorises each one per pipeline.

Then switch the branch policies on — in the settings file, so later bootstrap runs keep them:

```bash
cd "$LAB/aiplz-platform/bootstrap"
sed -i '' 's/^enable_branch_policies *= *false/enable_branch_policies = true/' bootstrap.auto.tfvars
terraform plan -out=tfplan        # only branch policies added (main; also release/* in aiplz-platform), and branch control verifies protection
terraform apply tfplan && rm tfplan
```

Each owning group is a required reviewer of its repository, and Security of its paths: a group with nobody in it
blocks every pull request it must review. Give each group a member (guide 1.9) before its first pull request.

Revoke the PAT (User settings → Personal access tokens → Revoke) and close the terminal.

### 2.5 onwards

Dev comes up with **lab-up, environment `dev`, *Platform only* ticked**: it sets `lab-state = up` and applies the
platform (pass 1 + pass 2); the gateway-config CD (2.6) and the agent CD (2.7, in `agent-sta`) then run by hand, one by
one. From then on lab-up / lab-down in `ai-platform`; each agent project's `<repo>-up` follows lab-up on its own
(pipeline trigger on `lab_prove_<env>`), its `<repo>-down` runs at 01:30 UTC (see `../pipelines/README.md`).

## Adding an agent workload (workload vending, ADR-047, ADR-052)

A new **workload** (another owner, another data or compliance scope: HR and Finance are two workloads; PHI and
non-PHI agents never share one) is one entry in `agent_workloads` (git-ignored `bootstrap.auto.tfvars`) and its
repository content — no platform template changes. A new **agent** of an existing workload needs no bootstrap run:
it is an entry in that workload repository's `agents` map (guide page 12, Extend).

```hcl
agent_workloads = {
  sta = { repository_name = "agent-staff-assistant", developers_group_object_id = "<grp-agent-sta-devs>" }
  wrt = { repository_name = "agent-ward-rota", developers_group_object_id = "<grp-agent-wrt-devs>", branch_policies = false }
}
```

The plan only **adds**: project `agent-wrt`, its repository, 4 identities and connections, 2 environments, the
approval and branch control, variable groups, the 4 pipelines `agent-ward-rota-ci/-cd/-up/-down` and their
authorisations, resource groups, registry `cragentwrt<sfx>`, state container `tfstate-agent-wrt`, the team's read
roles and its pull-request rights in `aiplz-gateway-config`. Nothing of the platform project changes. Push the repository
(its pipelines/ follow `agent-staff-assistant`: `-up` triggers on lab-up, `-down` at 01:30 UTC), then drop
`branch_policies = false`.

## Changing it later

Re-run with a fresh PAT and the backend file: `terraform init -backend-config=bootstrap.backend.hcl`, plan, apply.
Full teardown removes the bootstrap last (guide page 14): delete the two `prevent_destroy` blocks in
`state-storage.tf` and the one on `azuredevops_project.workload` in `devops-project.tf` on purpose, then
`terraform destroy`.

## Tests

```bash
export TF_DATA_DIR=/tmp/tfdata/aiplz-bootstrap-test
terraform init -backend=false && terraform test     # mocked providers, no cloud access
```

They check names (naming module), counts (13 resource groups, 4 containers, 12 identities, credentials and
connections, 6 environments, 10 pipelines with one workload), the variable groups against brief §5.4 in every project,
that plan identities only read, that every RBAC Administrator grant carries a condition allowing only its listed
roles, the plan role's actions, approvals (solo and four-eyes), the pipeline authorisations, the branch-policy
toggles, input validation, and workload vending (ADR-047, ADR-052): every project the bootstrap owns gets the strict pipeline
settings, platform pipelines (lab-up and lab-down included) use nothing of an agent, every agent object lands in the
agent project, agent pipelines are authorised on aiplz-platform across projects, and a second workload adds a
second project without changing a platform object.

## verify on the first deployment

- ADR-047: the agent project's build identity exists right after the project is created and the lookup by name
  finds it; as a platform Reader it can check out aiplz-platform, fetch the module sources and see lab-up. Confirmed
  (2026-12-15, agent-staff-assistant-cd): the checkout of aiplz-platform and the module sources at the release tag;
  seeing lab-up waits for the first `-up` run.
- The PAT scopes above let the provider set every project's pipeline settings (fallback: a one-day Full access
  token, revoked right after the apply).

<!-- BEGIN_TF_DOCS -->
<!-- Generated by `make docs` (terraform-docs, .terraform-docs.yml). -->
<!-- END_TF_DOCS -->
