output "subscription" {
  description = "Adopted subscription."
  value = {
    id                  = local.subscription_id
    display_name        = local.lz.subscription.display_name
    management_group_id = local.lz.subscription.management_group_id
  }
}

output "resource_groups" {
  description = "Resource groups created in the subscription, by key (state, network_watcher, workload-<env>, network-<env>)."
  value       = { for k, rg in local.resource_groups : k => rg.name }
}

output "spokes" {
  description = "Spoke network per environment."
  value = {
    for env in keys(local.spokes) : env => {
      resource_group_name  = module.naming_network[env].names.resource_group
      virtual_network_name = module.naming_env[env].names.virtual_network
      virtual_network_id   = module.subscription.virtual_network_resource_ids[env]
      route_table_name     = module.naming_env[env].names.route_table
      route_table_id       = module.subscription.route_table_resource_ids[env]
    }
  }
}

output "state_backends" {
  description = "Backend settings per environment (the key is chosen per stack by the pipeline)."
  value = {
    for env in keys(local.envs) : env => {
      tenant_id            = var.tenant_id
      subscription_id      = local.subscription_id
      resource_group_name  = module.naming_state.names.resource_group
      storage_account_name = module.naming_state_account.storage_account
      container_name       = env
      use_azuread_auth     = true
    }
  }
}

output "identities" {
  description = "Plan/apply managed identities per environment and role."
  value = {
    for key, id in local.identities : key => {
      name               = module.naming_identity[key].names.user_assigned_identity
      client_id          = module.subscription.umi_client_ids[key]
      principal_id       = module.subscription.umi_principal_ids[key]
      service_connection = azuredevops_serviceendpoint_azurerm.this[key].service_endpoint_name
    }
  }
}

output "azure_devops" {
  description = "Azure DevOps environments and variable groups per environment."
  value = {
    for env in keys(local.envs) : env => {
      environment    = azuredevops_environment.this[env].name
      variable_group = azuredevops_variable_group.this[env].name
      approval       = contains(keys(azuredevops_check_approval.prod), env)
    }
  }
}

output "budget_id" {
  description = "Resource ID of the subscription budget."
  value       = module.budget.budget_id
}
