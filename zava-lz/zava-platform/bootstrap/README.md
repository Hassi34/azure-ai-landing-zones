# bootstrap

Creates what the platform layers need before their first pipeline run, plus the shared build
infrastructure. Design: [../docs/design.md](../docs/design.md#2-bootstrap). Decisions: platform
ADR-0011–0013, 0026, 0065, 0066, 0083, 0085, 0091–0104 ([index](../docs/adr/README.md)).

**Status: phase 1 code written and tested with mocked providers; not yet applied to Azure.** Phase 2
(private networking) is added after connectivity exists.

## What phase 1 creates

| Area | Resources |
|---|---|
| State (`sub-platform`) | `rg-tfstate-<layer>-eus2-001` + one storage account per layer: bootstrap, identity, platform, vending. Entra auth only, ZRS, versioning, 30-day soft delete, containers per environment. The operator also gets write access to the identity `prod` container for `identity/assignments` (ADR-0112) |
| Identities | Plan + apply managed identities: identity (prod), platform (canary, prod), vending (canary, prod) — 10 in total, each with a federated credential for its service connection |
| Azure RBAC | Custom roles at the Tenant Root Group: *Management Group Contributor* (platform apply), *Reader* (platform + vending plan); custom *Subscription Owner* on `sub-platform` (platform prod apply) and `sub-canary` (platform canary apply); blob data roles on state containers |
| Microsoft Graph | identity apply: Application.ReadWrite.OwnedBy, Group.Create, User.ReadBasic.All · identity plan: Application.Read.All, Group.Read.All, User.ReadBasic.All |
| Azure DevOps | Project `zava`, the 5 repositories (empty), 10 workload-identity-federation service connections, environments `identity-prod`, `platform-canary`, `platform-prod`, `vending-canary`, `vending-prod` with approvals on the prod ones, vending apply identities as Project Administrators, variable groups `vg-<layer>-<env>`, pipelines `zava-platform-ci`, `identity`, `drift` with explicit authorizations, and (when `enable_branch_policies = true`) build validation + one-reviewer policies on `main`/`develop` |
| Build agents | Dev Center + project, Managed DevOps Pool `mdp-devops-eus2-001` (Standard_D2ads_v5, max 2, no standby, Ubuntu 24.04, Microsoft-provided network) in `rg-devops-pool-eus2-001` of the subscription `managed_devops_pool.subscription` names — `sub-canary` by default while `sub-platform` is a free trial without Managed DevOps Pools quota (ADR-0126) |
| DevOps spoke (`sub-platform`) | `vnet-devops-eus2-001` 10.100.4.0/22: agents /24 (delegated to Managed DevOps Pools), private endpoints /26, NSGs. Not connected or used until phase 2 |

Not created here: platform and vending pipelines (added to `main.pipelines.tf` when their code lands) and
vending's Azure rights on landing-zone management groups (granted by `../platform` once those groups exist — platform
ADR-0103). App role assignments use ownership, not `AppRoleAssignment.ReadWrite.All` (ADR-0104).

## Prerequisites

1. Subscriptions: `sub-platform` = the free-trial "Azure subscription 1" (`22222222-…`, platform ADR-0120;
   optionally rename it to `sub-platform` in the portal) and `sub-canary`, created by hand.
2. An Azure DevOps organization connected to the Zava Entra tenant; you are an organization owner.
3. Your account has:
   - **Global Administrator** or **Privileged Role Administrator** (Graph permission grants);
   - **Owner** on the Tenant Root Group (e.g. via *elevate access*, then a role assignment at the root
     management group) — custom role definitions and tenant-root assignments;
   - **Owner** on `sub-platform` and `sub-canary`.
4. Tools: Terraform (`.terraform-version` at the repository root: 1.16.5; `~> 1.14` works), Azure CLI.
4a. Managed DevOps Pools quota (its own quota, not VM quota) in the pool's subscription (`sub-canary` by default,
   ADR-0126): at least 4 cores of *Standard DADSv5 Family* in East US 2 (Quotas → Managed DevOps Pools). Register
   `Microsoft.DevOpsInfrastructure` there first so the quota shows; request an adjustment if it is lower. Free-trial
   subscriptions get 0 and can't request more.
5. A personal access token for Azure DevOps with **7-day expiry** and these scopes: Project and Team
   (read, write & manage), Code (read, write & manage), Service Connections (read, query & manage),
   Environment (read & manage), Member Entitlement Management (read & write), Identity (read),
   Graph (read), Agent Pools (read & manage), Build (read & execute), Variable Groups (read, create &
   manage), Pipeline Resources (use & manage), and — required by the azuredevops provider for projects,
   variable groups, group lookups and group membership — Work Items (read), Deployment Groups (read & manage),
   Token Administration (read & manage), Tokens (read & manage). Without Work Items the project's feature
   update fails with `401 Unauthorized` (`ms.vss-work.agile`). Revoke it after the run.

## Phase 1 run

```bash
cd zava-platform/bootstrap
az login --tenant <tenant-id>
az account set --subscription 22222222-2222-4222-8222-222222222222   # sub-platform
```

```bash
export AZDO_PERSONAL_ACCESS_TOKEN='<pat>'   # never written to a file
```

```bash
cp bootstrap.tfvars.example bootstrap.auto.tfvars   # fill in; gitignored
cp backend_override.tf.example backend_override.tf # local state for the first run only
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

Move bootstrap's own state into its storage account (wait a few minutes after apply for the blob
role assignment to take effect):

```bash
terraform output -raw bootstrap_backend_hcl > bootstrap.backend.hcl
rm backend_override.tf
terraform init -migrate-state -backend-config=bootstrap.backend.hcl
rm terraform.tfstate terraform.tfstate.backup
```

Then:

1. Revoke the PAT.
2. Push each local folder in `zava-lz/` to its repository (`terraform output azure_devops`).
3. Azure DevOps also creates a default repository named after the project; disable or delete it.
4. Run `terraform output state_backends` — each platform layer's backend config comes from it.
5. After pushing `main` and `develop` of `zava-platform`, set `enable_branch_policies = true` and
   apply bootstrap again (with a fresh PAT).

## Tests

```bash
terraform init -backend=false
terraform test
```

The tests use mocked providers (no cloud access): layer/environment/identity counts, state account
naming, the rights model, approvals only on prod, and input validation.

## Phase 2 (later)

After connectivity exists: peer the DevOps spoke to the hub with a route to the firewall and the hub DNS
resolver, attach the Managed DevOps Pool to the agents subnet, add private endpoints for the state
accounts, and turn their public access off (platform ADR-0083).
