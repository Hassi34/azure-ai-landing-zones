# vending

Subscription vending: adopts the manually created landing-zone subscriptions and gives each its full
landing-zone shape — name, tags, management group, budget, spoke(s), RBAC, Terraform state, pipeline
identities, Azure DevOps service connections, environment and variable group. Design:
[../docs/design.md](../docs/design.md#5-vending). Decisions: platform ADR-0054, 0055, 0062, 0077, 0078, 0085,
0086, 0103, 0120 and ADR-0250–0261 ([index](../docs/adr/README.md)).

**Status: written and tested with mocked providers; not applied.** The committed definitions carry
placeholder subscription IDs until the owner confirms which subscription plays which role — plans stop on
them by design.

## Layout

| Path | Contents |
|---|---|
| `*.tf` | root: loads the definitions, looks up platform values by name, one `modules/landing-zone` per definition |
| `modules/landing-zone/` | everything for one landing zone (wraps `Azure/avm-ptn-alz-sub-vending/azure` 0.3.4) |
| `environments/<env>/vending.tfvars` | committed values per vending environment (`canary`, `prod`) |
| `environments/<env>/landing-zones/<name>.yaml` | one definition per landing zone |
| `tests/` | root tests (+ `modules/landing-zone/tests/`) |

| Environment | Branch | State (bootstrap's vending account) | Var file | Landing zones |
|---|---|---|---|---|
| canary | `develop` (no approval) | container `canary`, key `terraform.tfstate` | `environments/canary/vending.tfvars` | `canary` → `sub-canary` in `zava-corp-phi-canary` |
| prod | `main` (approval) | container `prod`, key `terraform.tfstate` | `environments/prod/vending.tfvars` | `aigw-dev`, `aigw-prod` (`zava-ai-platform`), `ska-dev`, `ska-prod` (`zava-corp-phi`), `portal` (`zava-online`) |

## What each landing zone gets

| Item | Per | Name / detail |
|---|---|---|
| Subscription adoption | subscription | display name `sub-…`, mandatory tags, management group (ADR-0250) |
| Resource providers | subscription | baseline + definition list, registered before anything else (ADR-0260) |
| Budget + anomaly alert | subscription | `budget-<sub>` 50/80/100 %, `anomaly-<sub>` daily, to Owners + `cost_alert_emails` (ADR-0256) |
| State | subscription | `rg-tfstate-<wl>[-<env>]-eus2-001`, `sttf<wl>[<env>]eus2<sfx>`, container per environment (ADR-0254) |
| Workload resource group | environment | `rg-<wl>-<env>-eus2-001` — landing zones deploy into it (ADR-0252) |
| Spoke | environment | `rg-<wl>-network-<env>-eus2-001`: `vnet-<wl>-<env>-eus2-001` (/22 from the pool, DNS = hub resolver, peered both ways), `rt-<wl>-<env>-eus2-001` (0.0.0.0/0 → firewall), no subnets (ADR-0253) |
| Identities | environment | `id-<wl>-plan/apply-<env>-eus2-001` in the state RG, federated with their service connections (ADR-0254, ADR-0258) |
| Azure DevOps | environment | `sc-<wl>-<env>-plan/apply`, environment `<wl>-<env>` (approval on prod), variable group `vg-<wl>-<env>` |
| RBAC | definition | groups from `identity/` by name; identity rights per ADR-0258 — plan identities get "Zava Landing Zone Plan Reader" (Reader + refresh list actions, ADR-0123) |
| Cross-subscription access | environment | from `access`: hub AMPLS, the AI trace workspace of another workload (`main.access.tf`, ADR-0123) |

Variable group contents (the contract with `pipelines/`, same as bootstrap's `vg-<layer>-<env>`):
`BACKEND_TENANT_ID`, `BACKEND_SUBSCRIPTION_ID`, `BACKEND_RESOURCE_GROUP_NAME`, `BACKEND_STORAGE_ACCOUNT_NAME`,
`BACKEND_CONTAINER_NAME`, `BACKEND_USE_AZUREAD_AUTH`, `ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID`, `PLAN_CLIENT_ID`,
`APPLY_CLIENT_ID`, `PLAN_SERVICE_CONNECTION`, `APPLY_SERVICE_CONNECTION`, `PLAN_SERVICE_CONNECTION_ID`,
`APPLY_SERVICE_CONNECTION_ID`, `AZDO_ENVIRONMENT`. No secrets, no state key (each stack passes its own).

## Definition files

One `<name>.yaml` per landing zone (ADR-0251). Example — the portal, one subscription with two environments:

```yaml
name: portal                      # must equal the file name
workload: portal                  # short code (ADR-0058): names, service connections, variable groups
repository: zava-agent-portal
subscription:
  id: "<subscription GUID>"       # the only place subscription IDs appear
  display_name: sub-portal        # vending renames the subscription to this
  management_group_id: zava-online   # canary files: a -canary group
tags:                             # mandatory tag set (ADR-0021); Environment is derived
  owner: AI-Platform-Ops
  cost_center: ai-platform        # platform | ai-platform | clinical-apps
  application: agent-portal
  data_classification: PHI        # Public | Internal | Confidential | PHI
  criticality: Tier2              # Tier0..Tier3 (ADR-0063)
budget:
  amount: 50                      # USD per month (ADR-0078); optional actual_thresholds, forecast_thresholds
resource_providers: [Microsoft.App, Microsoft.DocumentDB, Microsoft.Web]   # optional, added to the baseline
role_assignments:                 # optional: groups at subscription scope
  - { group: AI-Platform-Ops, role: Reader }
access:                           # optional: rights outside this subscription (platform ADR-0123)
  hub_ampls: true                 # apply: AMPLS scoped-resource role, plan: Reader on ampls-hub-eus2-001
  trace_workspace: aigw           # apply: Log Analytics Reader, plan: Reader on rg-aigw-<env>-eus2-001
environments:                     # dev | prod | canary; more than one = shared subscription
  dev:
    spoke: { ip_pool: non-prod }  # or address_space: 10.x.y.0/22 (fallback); optional prefix_length (default 22)
    role_assignments:             # optional: groups at the environment's scope
      - { group: AI-Platform-Ops, role: Contributor }
    # criticality: Tier1          # optional override for this environment's resources
  prod:
    spoke: { ip_pool: prod }
```

Rules checked at plan: file name = `name`; known keys only; `access.trace_workspace` names a workload with the same environments; unique subscription IDs and workload/environment
pairs; canary files target `-canary` management groups and prod files don't; no placeholder IDs
(`00000000-0000-0000-0000-…`); every group exists; every pool key exists in `ip_pools.pools`.

## Before the first run

1. Platform layers applied: management groups (default group for new subscriptions `zava-landingzones`),
   hub, AVNM pools, and the vending rights of platform ADR-0103.
2. Identity layer applied (persona groups).
3. Bootstrap has granted vending's **plan** identities Microsoft Graph `Group.Read.All` and Azure DevOps
   project Readers (ADR-0261, ADR-0121); connectivity has delegated the AMPLS grants (ADR-0123).
4. Each landing-zone subscription created by hand (Customer Agreement billing allows programmatic creation
   later — set the sub-vending alias inputs then), placed in a management group where vending has rights,
   and its ID written into its definition file.
5. `azure_devops.organization_name` set in both `vending.tfvars`.

## Run

Pipelines (ADR-0116) plan with `sc-vending-<env>-plan` and apply the saved plan with `sc-vending-<env>-apply`:

```bash
terraform init -backend-config=<values from vg-vending-<env>> -backend-config=key=terraform.tfstate
terraform plan -var-file=environments/<env>/vending.tfvars -out=tfplan
```

Locally (read-only checks), outside OneDrive's sync folder for `.terraform/` (set `TF_DATA_DIR`):

```bash
terraform init -backend=false
terraform test
```

## Tests

`tests/vending.tftest.hcl` (12 runs): lookups by name (hub subscription `sub-platform`, firewall and resolver
IPs from the hub subnets, IPAM pools, groups, approvers), overrides, the committed prod and canary definitions
(schema-valid; only the placeholder IDs stop the plan) and every cross-file rule.
`modules/landing-zone/tests/landing-zone.tftest.hcl` (8 runs): single-environment, shared (portal) and canary
landing zones end to end through sub-vending, rights, names, variable group contents, approvals and
input validation.

## Notes

- Platform values are found by name (ADR-0080): hub subscription by display name, then `rg-hub-eus2-001`,
  `vnet-hub-eus2-001`, `AzureFirewallSubnet`, `snet-hub-dns-in`, `vnm-hub-eus2-001`, pools
  `ipam-nonprod-eus2` / `ipam-prod-eus2` (from `platform/names`). Overrides: `hub`, `ip_pools` in tfvars.
- If Azure already created `NetworkWatcherRG` in a subscription, import it before the first apply.
- Landing-zone subnets are separate child resources; vending's VNet requests omit `subnets`, so applies
  don't remove them (AVM VNet behaviour).
