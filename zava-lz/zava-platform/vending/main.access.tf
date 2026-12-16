# Rights outside a landing zone's own subscription (platform ADR-0123), declared in its definition:
#
#   access:
#     hub_ampls: true          # apply adds its Application Insights / workspaces to the hub AMPLS; plan reads it
#     trace_workspace: aigw    # link to that workload's AI trace workspace (same environment): apply gets Log
#                              # Analytics Reader, plan Reader on its workload resource group
#
# Vending's apply identity may assign these: connectivity delegates the AMPLS role and Reader on the AMPLS
# (conditioned RBAC Administrator); the landing-zone owner role covers the gateway's resource groups.

module "names" {
  source = "../platform/names"

  location = var.location
  subscription_ids = {
    management   = local.hub_subscription_id
    connectivity = local.hub_subscription_id
  }
}

locals {
  plan_reader_role_guid = module.names.custom_roles.landing_zone_plan_reader[var.environment].guid

  ampls_id = "/subscriptions/${local.hub_subscription_id}/resourceGroups/${var.hub.resource_group_name}/providers/Microsoft.Insights/privateLinkScopes/${var.hub.ampls_name}"

  builtin_roles = {
    reader               = "acdd72a7-3385-48ef-bd42-f606fba81ae7"
    log_analytics_reader = "73c42c96-874c-492b-b04d-ab87d138a893"
  }

  # "<workload>-<env>" => definition name, to resolve access.trace_workspace
  workload_environment_definitions = merge([
    for name, d in local.definitions : { for env in keys(try(d.environments, {})) : "${try(d.workload, "")}-${env}" => name }
  ]...)

  hub_ampls_grants = merge([
    for name, d in local.definitions : merge([
      for env in keys(d.environments) : {
        "${name}/${env}-apply" = { landing_zone = name, identity = "${env}-apply", role_guid = module.names.custom_roles.ampls_scoped_resource_contributor.guid }
        "${name}/${env}-plan"  = { landing_zone = name, identity = "${env}-plan", role_guid = local.builtin_roles.reader }
      }
    ]...) if try(d.access.hub_ampls, false)
  ]...)

  # Unresolved references are left out here and reported by terraform_data.definition_checks.
  trace_workspace_grant_candidates = merge([
    for name, d in local.definitions : merge([
      for env in keys(d.environments) : {
        "${name}/${env}-apply" = {
          landing_zone = name, identity = "${env}-apply", role_guid = local.builtin_roles.log_analytics_reader
          target       = lookup(local.workload_environment_definitions, "${d.access.trace_workspace}-${env}", null), environment = env
        }
        "${name}/${env}-plan" = {
          landing_zone = name, identity = "${env}-plan", role_guid = local.builtin_roles.reader
          target       = lookup(local.workload_environment_definitions, "${d.access.trace_workspace}-${env}", null), environment = env
        }
      }
    ]...) if try(d.access.trace_workspace, null) != null
  ]...)
  trace_workspace_grants = { for k, g in local.trace_workspace_grant_candidates : k => g if g.target != null }
}

resource "azapi_resource" "hub_ampls_access" {
  for_each = local.hub_ampls_grants

  type      = "Microsoft.Authorization/roleAssignments@2022-04-01"
  name      = uuidv5("url", "${local.ampls_id}/${each.key}/${each.value.role_guid}")
  parent_id = local.ampls_id

  body = {
    properties = {
      principalId      = module.landing_zone[each.value.landing_zone].identities[each.value.identity].principal_id
      principalType    = "ServicePrincipal"
      roleDefinitionId = "/subscriptions/${local.hub_subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${each.value.role_guid}"
      description      = "${each.key}: hub AMPLS (platform ADR-0123)."
    }
  }
}

resource "azapi_resource" "trace_workspace_access" {
  for_each = local.trace_workspace_grants

  type      = "Microsoft.Authorization/roleAssignments@2022-04-01"
  name      = uuidv5("url", "${each.key}/trace/${each.value.role_guid}")
  parent_id = "/subscriptions/${module.landing_zone[each.value.target].subscription.id}/resourceGroups/${module.landing_zone[each.value.target].resource_groups["workload-${each.value.environment}"]}"

  body = {
    properties = {
      principalId      = module.landing_zone[each.value.landing_zone].identities[each.value.identity].principal_id
      principalType    = "ServicePrincipal"
      roleDefinitionId = "/subscriptions/${module.landing_zone[each.value.target].subscription.id}/providers/Microsoft.Authorization/roleDefinitions/${each.value.role_guid}"
      description      = "${each.key}: AI trace workspace of ${each.value.target} (platform ADR-0123)."
    }
  }
}
