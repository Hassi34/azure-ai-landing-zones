# ADR-030: Pipeline identity rights

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`bootstrap/rbac.tf`, `rbac-plan-role.tf`, `graph.tf`, `state-storage.tf`)
- Amended by: ADR-051 (2026-12-07): the optional usage pipeline's roles (Azure Event Hubs Data Sender and Data
  Receiver, Storage Blob Data Owner) on the platform allow-list; the plan role lists the function app's settings and
  the storage account's and Event Hubs namespace's keys (unusable there: shared key and local auth are off)

## Context

data.py PIPELINE_IDS gives each of the 12 identities (plan/apply × 3 repositories × dev/prod) its rights. Writing the
code showed gaps: identities must read the environment's state tag (ADR-029); the governance stack writes at
subscription scope; the gateway stack needs the gateway's Entra application; the agent's app identity must publish
telemetry into the platform's App Insights, which keeps local authentication off; plain Reader cannot refresh every
resource in state; and the bootstrap's own state needs a home no pipeline can touch.

## Decision

data.py PIPELINE_IDS, plus:

| Identity | Addition | Why |
|---|---|---|
| all 12 | Reader on `rg-aiplz-net-<env>-eus2` | read `lab-state` (ADR-029) |
| platform plan | Graph Application.Read.All | plan the identity and gateway stacks (they read `app-aigw-<env>`) |
| platform apply | Graph Application.Read.All (besides ReadWrite.OwnedBy) | the apply job re-plans (ADR-035) with the apply identity, as AI Citadel's bootstrap does |
| platform apply prod | Resource Policy Contributor + Cost Management Contributor on the subscription | `stacks/governance` (policy assignments, budget) is applied with the prod connections |
| gwcfg apply | Reader on the subscription | find the APIM, Foundry, App Insights and app VNets by name |
| platform apply | custom role *aiplz Deleted API Management Reader* on the subscription (`deletedservices/read` only; added 2026-12-12) | azurerm finds the gateway lab-down deleted and recovers it at lab-up; without it the create fails with 409 (ADR-035) |
| agent apply | custom role *aiplz Deleted Key Vault Reader* on the subscription (`deletedVaults/read` only) | a rebuild recovers the landing zone's soft-deleted Key Vault (ADR-053) |
| agent plan / apply | Reader on `rg-aiplz-mon-<env>-eus2` and `rg-agent-sta-shared-eus2` | read App Insights and the registry |
| agent apply | RBAC Administrator on `rg-aiplz-mon-<env>-eus2`, conditioned to Monitoring Metrics Publisher | give its app identity telemetry ingestion with Entra ID |
| plan identities | custom role *aiplz Terraform Plan Reader* on the resource groups they plan (platform: 4 RGs; gwcfg: gateway RG; agent: its RG) | `*/read` plus the list actions azurerm calls while refreshing (APIM `listSecrets`/`listValue`, Log Analytics `sharedKeys`, Container Apps `listSecrets`, Cognitive Services `listKeys`; with the usage pipeline, ADR-051: function app `config/list`, storage and Event Hubs `listKeys`), AI Citadel's plan-reader pattern |
| owner (the person running bootstrap) | Storage Blob Data Contributor on `tfstate-bootstrap` only | the bootstrap's state is in its own container; no pipeline identity has data rights there |

RBAC Administrator is always **conditioned** (Citadel's condition, turned into an allow-list as in Microsoft's
"constrain roles" example), covering both writing and deleting role assignments:

- platform apply, on its 4 resource groups: API Management Service Contributor, Network Contributor, Private DNS Zone
  Contributor, Cognitive Services OpenAI User, Cognitive Services User, Monitoring Metrics Publisher — exactly the
  roles the network and gateway stacks assign — plus, for the optional components, DeID Realtime Data User (ADR-048)
  and Azure Event Hubs Data Sender, Azure Event Hubs Data Receiver and Storage Blob Data Owner (the usage pipeline,
  ADR-051);
- agent apply, on its resource group and the registry: AcrPull, Network Contributor (ADR-026), plus, for a Foundry
  project in the standard setup (ADR-050), Cosmos DB Operator, Storage Blob Data Contributor, Search Index Data
  Contributor and Search Service Contributor on the landing zone's own agent-state stores; never a Cognitive Services
  role;
- agent apply, on the platform monitoring resource group: Monitoring Metrics Publisher.

## Consequences

- Good: no identity can grant Owner, User Access Administrator, RBAC Administrator or Contributor, or any role
  outside its list; `terraform test` in the bootstrap checks the lists and that plan identities only read.
- Good: the plan identities stay unable to change anything; the custom role adds only list actions.
- Bad: the plan role can read a few secrets (APIM named-value secrets, workspace shared keys, Cognitive Services keys)
  during refresh. Accepted because the lab is keyless (local auth off nearly everywhere), as Citadel accepts it.
- Bad: the condition lists must change with the code: a new role assignment in a stack needs a bootstrap change.
- The plan role covers every refresh of the stacks' states, and the conditions accept exactly the stacks' role
  assignments.

## Alternatives considered

- Owner or User Access Administrator for apply identities: can grant themselves anything.
- Unconditioned RBAC Administrator: the same in practice.
- Granting the app identity's telemetry role from the platform: the platform cannot know every app identity.
- Reader only for plans: refresh fails on resources whose read needs a list action.

## Production alternative

One plan/apply pair per landing-zone subscription, conditions maintained centrally (policy-as-code), privileged role
changes through PIM with approval, and an access review of every pipeline identity.

## Related

Brief §5.3, §7 · ADR-022 · ADR-026 · ADR-029 · ADR-031 · ADR-035 · citadel.md §7 · guide page 06.
