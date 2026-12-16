output "state_backends" {
  description = "Backend settings per layer and environment, for each layer's backend config file."
  value = {
    for key, le in local.layer_environments : key => {
      tenant_id            = var.tenant_id
      subscription_id      = var.subscription_ids.platform
      resource_group_name  = azurerm_resource_group.state[le.layer].name
      storage_account_name = module.state_storage[le.layer].name
      container_name       = le.environment
      key                  = "terraform.tfstate"
      use_azuread_auth     = true
    }
  }
}

output "bootstrap_backend_hcl" {
  description = "Backend config for bootstrap's own state; write it to bootstrap.backend.hcl before migrating."
  value       = <<-EOT
    tenant_id            = "${var.tenant_id}"
    subscription_id      = "${var.subscription_ids.platform}"
    resource_group_name  = "${azurerm_resource_group.state["bootstrap"].name}"
    storage_account_name = "${module.state_storage["bootstrap"].name}"
    container_name       = "bootstrap"
    key                  = "terraform.tfstate"
    use_azuread_auth     = true
  EOT
}

output "identities" {
  description = "Plan/apply managed identities per layer and environment."
  value = {
    for key, id in module.identity : key => {
      client_id          = id.client_id
      principal_id       = id.principal_id
      service_connection = azuredevops_serviceendpoint_azurerm.layer[key].service_endpoint_name
    }
  }
}

output "azure_devops" {
  description = "Azure DevOps project and repositories."
  value = {
    project_id   = azuredevops_project.this.id
    project_name = azuredevops_project.this.name
    repositories = { for name, repo in azuredevops_git_repository.this : name => repo.remote_url }
    environments = [for e in azuredevops_environment.layer : e.name]
  }
}

output "managed_devops_pool_name" {
  description = "Agent pool name to use in pipelines (`pool: name: ...`)."
  value       = module.managed_devops_pool.name
}

output "devops_spoke" {
  description = "DevOps spoke network (used in phase 2)."
  value = {
    virtual_network_id = module.vnet_devops.resource_id
    subnet_ids         = { for k, s in module.vnet_devops.subnets : k => s.resource_id }
  }
}
