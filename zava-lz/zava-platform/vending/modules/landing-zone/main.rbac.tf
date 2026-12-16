# Role assignments (platform ADR-0053, ADR-0258).
#
# Groups: `role_assignments` at the top of a definition apply to the subscription; an environment's
# `role_assignments` apply to that environment's scope — the subscription when it hosts one environment,
# the environment's workload resource group in a shared subscription.
#
# Pipeline identities (platform ADR-0013):
#   plan  — the landing-zone plan reader role (Reader + the list actions Terraform's refresh calls,
#           platform ADR-0123; Reader when no role is given) on the subscription (+ Storage Blob Data Reader
#           on its state container, main.state.tf).
#   apply — Contributor + Role Based Access Control Administrator (cannot grant Owner, User Access
#           Administrator or RBAC Administrator) on its environment's scope; Network Contributor on its
#           spoke resource group so templates can add subnets, NSGs and use the route table
#           (platform ADR-0055); Reader on a shared subscription; Storage Blob Data Contributor on its
#           state container.

locals {
  environment_scope_key = {
    for env in keys(local.envs) : env => local.shared_subscription ? "workload-${env}" : null
  }

  group_role_assignments = merge(
    {
      for r in local.lz.role_assignments : "subscription/${r.group}/${r.role}" => {
        principal_id             = var.group_object_ids[r.group]
        definition               = r.role
        relative_scope           = ""
        resource_group_scope_key = null
        principal_type           = "Group"
      }
    },
    merge([
      for env, e in local.envs : {
        for r in e.role_assignments : "${env}/${r.group}/${r.role}" => {
          principal_id             = var.group_object_ids[r.group]
          definition               = r.role
          relative_scope           = ""
          resource_group_scope_key = local.environment_scope_key[env]
          principal_type           = "Group"
        }
      }
    ]...),
  )

  plan_reader_definition = (
    var.plan_reader_role_guid == null
    ? "Reader"
    : "/subscriptions/${local.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${var.plan_reader_role_guid}"
  )

  identity_role_assignments = {
    for key, id in local.identities : key => concat(
      id.role == "plan" ? [
        { name = "reader", definition = local.plan_reader_definition, scope_key = null, condition = null },
      ] : [],
      id.role == "apply" && local.shared_subscription ? [
        { name = "reader", definition = "Reader", scope_key = null, condition = null },
      ] : [],
      id.role == "apply" ? [
        { name = "contributor", definition = "Contributor", scope_key = local.environment_scope_key[id.environment], condition = null },
        { name = "rbac-admin", definition = "Role Based Access Control Administrator", scope_key = local.environment_scope_key[id.environment], condition = local.rbac_admin_condition },
      ] : [],
      id.role == "apply" && contains(keys(local.spokes), id.environment) ? [
        { name = "network", definition = "Network Contributor", scope_key = "network-${id.environment}", condition = null },
      ] : [],
    )
  }

  user_managed_identities = {
    for key, id in local.identities : key => {
      name               = module.naming_identity[key].names.user_assigned_identity
      resource_group_key = "state"
      tags               = module.tags_env[id.environment].tags
      role_assignments = {
        for a in local.identity_role_assignments[key] : a.name => {
          definition               = a.definition
          relative_scope           = ""
          resource_group_scope_key = a.scope_key
          condition                = a.condition
          condition_version        = a.condition == null ? null : "2.0"
          principal_type           = "ServicePrincipal"
        }
      }
    }
  }
}
