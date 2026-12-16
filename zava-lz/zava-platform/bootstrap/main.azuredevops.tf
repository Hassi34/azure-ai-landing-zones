# Azure DevOps project, repositories, service connections, environments and approvals
# (platform ADR-0091, ADR-0099). Pipeline definitions are added once the YAML in pipelines/ exists.

resource "azuredevops_project" "this" {
  name               = var.azure_devops_project_name
  description        = "Zava landing zones"
  visibility         = "private"
  version_control    = "Git"
  work_item_template = "Agile"

  features = {
    boards       = "enabled"
    repositories = "enabled"
    pipelines    = "enabled"
    testplans    = "disabled"
    artifacts    = "disabled"
  }
}

resource "azuredevops_git_repository" "this" {
  for_each = var.repositories

  project_id = azuredevops_project.this.id
  name       = each.key

  # Empty repositories: the existing local history is pushed into them.
  initialization {
    init_type = "Uninitialized"
  }

  lifecycle {
    ignore_changes = [initialization]
  }
}

# One workload-identity-federation service connection per identity (platform ADR-0013).
resource "azuredevops_serviceendpoint_azurerm" "layer" {
  for_each = local.identities

  project_id                             = azuredevops_project.this.id
  service_endpoint_name                  = "sc-${each.value.layer}-${each.value.environment}-${each.value.role}"
  description                            = "${title(each.value.role)} identity for the ${each.value.layer} layer (${each.value.environment}). Managed by zava-platform/bootstrap."
  service_endpoint_authentication_scheme = "WorkloadIdentityFederation"

  credentials {
    serviceprincipalid = module.identity[each.key].client_id
  }

  azurerm_spn_tenantid      = var.tenant_id
  azurerm_subscription_id   = var.subscription_ids.platform
  azurerm_subscription_name = "sub-platform"
}

resource "azuredevops_environment" "layer" {
  for_each = local.layer_environments

  project_id  = azuredevops_project.this.id
  name        = each.key
  description = "Apply target for the ${each.value.layer} layer (${each.value.environment})."
}

data "azuredevops_identity_user" "approver" {
  name          = var.approver_principal_name
  search_filter = "MailAddress"
}

# Prod applies need approval (platform ADR-0056, ADR-0099); canary environments don't.
resource "azuredevops_check_approval" "prod" {
  for_each = local.prod_environments

  project_id           = azuredevops_project.this.id
  target_resource_type = "environment"
  target_resource_id   = azuredevops_environment.layer[each.key].id

  approvers                  = [data.azuredevops_identity_user.approver.id]
  minimum_required_approvers = 1
  instructions               = "Review the Terraform plan for ${each.key} before approving."
  timeout                    = 4320
}

# Vending's apply identities administer the project so vending can create service connections and
# environments for landing zones (platform ADR-0102).
resource "azuredevops_service_principal_entitlement" "vending" {
  for_each = local.vending_apply_identities

  origin               = "aad"
  origin_id            = module.identity[each.key].principal_id
  account_license_type = "express"
}

data "azuredevops_group" "project_administrators" {
  project_id = azuredevops_project.this.id
  name       = "Project Administrators"
}

resource "azuredevops_group_membership" "vending_project_administrators" {
  group   = data.azuredevops_group.project_administrators.descriptor
  members = [for e in azuredevops_service_principal_entitlement.vending : e.descriptor]
  mode    = "add"
}

# Vending's plan identities read service connections, environments and variable groups (platform ADR-0261).
# Basic access: with vending's two apply identities and the owner that's five Basic users, the free allowance.
resource "azuredevops_service_principal_entitlement" "vending_plan" {
  for_each = local.vending_plan_identities

  origin               = "aad"
  origin_id            = module.identity[each.key].principal_id
  account_license_type = "express"
}

data "azuredevops_group" "readers" {
  project_id = azuredevops_project.this.id
  name       = "Readers"
}

resource "azuredevops_group_membership" "vending_plan_readers" {
  group   = data.azuredevops_group.readers.descriptor
  members = [for e in azuredevops_service_principal_entitlement.vending_plan : e.descriptor]
  mode    = "add"
}
