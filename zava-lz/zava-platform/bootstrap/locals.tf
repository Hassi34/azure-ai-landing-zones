locals {
  # The subscription of the build agents, their Dev Center and project (platform ADR-0126).
  pool_subscription_id = var.subscription_ids[var.managed_devops_pool.subscription]

  # Platform layers and their environments (platform ADR-0093).
  layers = {
    identity = ["prod"]
    platform = ["canary", "prod"]
    vending  = ["canary", "prod"]
  }

  # One state account per layer, plus bootstrap's own (platform ADR-0092).
  state_layers = toset(concat(["bootstrap"], keys(local.layers)))

  layer_environments = merge([
    for layer, envs in local.layers : {
      for env in envs : "${layer}-${env}" => { layer = layer, environment = env }
    }
  ]...)

  # Plan + apply identity per layer and environment (platform ADR-0013).
  identities = merge([
    for key, le in local.layer_environments : {
      for role in ["plan", "apply"] : "${key}-${role}" => merge(le, { role = role })
    }
  ]...)

  tenant_root_scope = "/providers/Microsoft.Management/managementGroups/${var.tenant_id}"

  # Platform subscriptions each platform environment may own (platform ADR-0097).
  platform_subscriptions = {
    prod = {
      platform = var.subscription_ids.platform
    }
    canary = {
      canary = var.subscription_ids.canary
    }
  }

  platform_subscription_owner_assignments = merge([
    for env, subs in local.platform_subscriptions : {
      for name, id in subs : "platform-${env}-apply/${name}" => {
        identity        = "platform-${env}-apply"
        subscription_id = id
      }
    }
  ]...)

  reader_identities = toset([for k, v in local.identities : k if v.role == "plan" && v.layer != "identity"])

  mg_contributor_identities = toset([for k, v in local.identities : k if v.role == "apply" && v.layer == "platform"])

  graph_grants = merge(
    { for p in var.graph_permissions.identity_apply : "identity-prod-apply/${p}" => { identity = "identity-prod-apply", permission = p } },
    { for p in var.graph_permissions.identity_plan : "identity-prod-plan/${p}" => { identity = "identity-prod-plan", permission = p } },
    merge([
      for id in local.vending_plan_identities : { for p in var.graph_permissions.vending_plan : "${id}/${p}" => { identity = id, permission = p } }
    ]...),
  )

  prod_environments = { for k, v in local.layer_environments : k => v if v.environment == "prod" }

  vending_apply_identities = toset([for k, v in local.identities : k if v.layer == "vending" && v.role == "apply"])
  vending_plan_identities  = toset([for k, v in local.identities : k if v.layer == "vending" && v.role == "plan"])
}
