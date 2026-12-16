output "name_suffix" {
  description = "Suffix of globally unique names, derived from the subscription ID (ADR-032). Write it down as SFX (guide 2.2)."
  value       = local.suffix
}

output "state_resource_group" {
  description = "Resource group of the Terraform state account."
  value       = azurerm_resource_group.this["tfstate"].name
}

output "state_storage_account" {
  description = "Terraform state account (Entra ID only)."
  value       = azurerm_storage_account.state.name
}

output "state_containers" {
  description = "State container per repository, plus the bootstrap's own."
  value       = { for k, c in azurerm_storage_container.state : k => c.name }
}

output "backend_hcl" {
  description = "Backend settings for the bootstrap's own state: `terraform output -raw backend_hcl > bootstrap.backend.hcl` (guide 2.3). Available once the data-plane roles have had time to propagate."
  value       = <<-EOT
    tenant_id            = "${var.tenant_id}"
    subscription_id      = "${var.subscription_id}"
    resource_group_name  = "${azurerm_resource_group.this["tfstate"].name}"
    storage_account_name = "${azurerm_storage_account.state.name}"
    container_name       = "${azurerm_storage_container.state["bootstrap"].name}"
    key                  = "${local.bootstrap_state_key}"
    use_azuread_auth     = true
  EOT

  depends_on = [time_sleep.rbac_propagation]
}

output "project_url" {
  description = "The platform team's Azure DevOps project (aiplz-platform, aiplz-gateway-config, lab-up, lab-down)."
  value       = "${var.azure_devops_org_url}/${urlencode(azuredevops_project.lab.name)}"
}

output "workload_projects" {
  description = "Each agent workload's Azure DevOps project by workload code (ADR-047, ADR-052)."
  value       = { for code, p in azuredevops_project.workload : code => "${var.azure_devops_org_url}/${urlencode(p.name)}" }
}

output "repository_urls" {
  description = "Clone URLs by repository name, each in its project: push the local folders to them (guide 2.4)."
  value       = { for k, r in azuredevops_git_repository.this : r.name => r.remote_url }
}

output "container_registries" {
  description = "Login server of each agent workload's registry (one repository per container agent), by workload code."
  value       = { for code, r in azurerm_container_registry.agent : code => r.login_server }
}

output "pipeline_identities" {
  description = "Per identity: client ID, principal (object) ID and its service connection."
  value = {
    for k, v in local.pipeline_identities : v.identity_name => {
      client_id          = azurerm_user_assigned_identity.pipeline[k].client_id
      principal_id       = azurerm_user_assigned_identity.pipeline[k].principal_id
      service_connection = v.service_connection_name
    }
  }
}

output "service_connection_ids" {
  description = "Azure DevOps service connection IDs by name (also in vg-aiplz-<env> of the connection's project)."
  value       = { for k, v in local.pipeline_identities : v.service_connection_name => azuredevops_serviceendpoint_azurerm.pipeline[k].id }
}

output "pipelines" {
  description = "Azure DevOps pipeline definition IDs by name, with the project each one lives in."
  value       = { for k, p in azuredevops_build_definition.pipeline : k => { id = p.id, project = local.projects[local.pipeline_projects[k]].name } }
}

output "branch_policies_enabled" {
  description = "Whether the branch policies on main exist, by repository name (enable_branch_policies, and agent_workloads.<code>.branch_policies for an agent repository)."
  value       = { for k, r in local.repositories : r.name => r.branch_policies }
}
