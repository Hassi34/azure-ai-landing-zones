locals {
  lz       = var.landing_zone
  workload = local.lz.workload
  envs     = local.lz.environments

  subscription_id          = local.lz.subscription.id
  subscription_resource_id = "/subscriptions/${local.subscription_id}"

  # A subscription that hosts more than one environment (the portal, platform ADR-0086) is "shared": its
  # subscription-level resources carry no environment in their names (platform ADR-0081) and each
  # environment's apply identity is confined to that environment's resource groups (platform ADR-0258).
  shared_subscription     = length(local.envs) > 1
  subscription_naming_env = local.shared_subscription ? null : one(keys(local.envs))
  subscription_tag_env    = local.shared_subscription ? "shared" : one(keys(local.envs))

  spokes = { for env, e in local.envs : env => e.spoke if e.spoke != null }

  identities = merge([
    for env in keys(local.envs) : {
      for role in ["plan", "apply"] : "${env}-${role}" => { environment = env, role = role }
    }
  ]...)

  hub_virtual_network_name = element(split("/", var.network.hub_virtual_network_id), length(split("/", var.network.hub_virtual_network_id)) - 1)

  resource_providers = setunion(var.resource_providers, local.lz.resource_providers)
}

# Azure Resource Manager roles used below (built-in names resolve offline through avm-utl-roledefinitions).
locals {
  # "Allow user to assign all roles except privileged administrator roles Owner, UAA, and RBAC
  # Administrator" — Microsoft's documented condition for delegating role assignments safely.
  privileged_role_ids = "8e3af657-a8ff-443c-a75c-2fe8c4bcb635, 18d7d88d-d35e-4fb5-a5c3-7773c20a72d9, f58310d9-a9f6-439a-9e8d-f62e7b41a168"

  rbac_admin_condition = <<-EOT
    (
     (
      !(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})
     )
     OR
     (
      @Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAllValues:GuidNotEquals {${local.privileged_role_ids}}
     )
    )
    AND
    (
     (
      !(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})
     )
     OR
     (
      @Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAllValues:GuidNotEquals {${local.privileged_role_ids}}
     )
    )
  EOT
}
