# Azure DevOps prerequisites for the landing zone's repository (platform ADR-0085, ADR-0102, ADR-0254),
# in the same shapes bootstrap uses for the platform layers (platform ADR-0091, ADR-0117).

# One workload-identity-federation service connection per identity.
resource "azuredevops_serviceendpoint_azurerm" "this" {
  for_each = local.identities

  project_id                             = var.azure_devops.project_id
  service_endpoint_name                  = "sc-${local.workload}-${each.value.environment}-${each.value.role}"
  description                            = "${title(each.value.role)} identity for the ${local.lz.name} landing zone (${each.value.environment}), used by ${local.lz.repository}. Managed by ${var.managed_by}."
  service_endpoint_authentication_scheme = "WorkloadIdentityFederation"

  credentials {
    serviceprincipalid = module.subscription.umi_client_ids[each.key]
  }

  azurerm_spn_tenantid      = var.tenant_id
  azurerm_subscription_id   = local.subscription_id
  azurerm_subscription_name = local.lz.subscription.display_name
}

resource "azuredevops_environment" "this" {
  for_each = local.envs

  project_id  = var.azure_devops.project_id
  name        = "${local.workload}-${each.key}"
  description = "Apply target for the ${local.lz.name} landing zone (${each.key}), used by ${local.lz.repository}. Managed by ${var.managed_by}."
}

# Prod applies need approval (platform ADR-0056, ADR-0099); dev and canary don't.
resource "azuredevops_check_approval" "prod" {
  for_each = { for env in keys(local.envs) : env => env if env == "prod" }

  project_id           = var.azure_devops.project_id
  target_resource_type = "environment"
  target_resource_id   = azuredevops_environment.this[each.key].id

  approvers                  = var.azure_devops.approver_ids
  minimum_required_approvers = 1
  instructions               = "Review the Terraform plan for ${azuredevops_environment.this[each.key].name} before approving."
  timeout                    = 4320

  lifecycle {
    precondition {
      condition     = length(var.azure_devops.approver_ids) > 0
      error_message = "Prod environments need at least one approver (azure_devops.approvers in vending.tfvars)."
    }
  }
}

# Pipeline settings (platform ADR-0117): the variable names are the contract with pipelines/ templates.
# No secrets and no state key — each pipeline stage passes its own key.
locals {
  variable_groups = {
    for env in keys(local.envs) : env => {
      BACKEND_TENANT_ID            = var.tenant_id
      BACKEND_SUBSCRIPTION_ID      = local.subscription_id
      BACKEND_RESOURCE_GROUP_NAME  = module.naming_state.names.resource_group
      BACKEND_STORAGE_ACCOUNT_NAME = module.naming_state_account.storage_account
      BACKEND_CONTAINER_NAME       = env
      BACKEND_USE_AZUREAD_AUTH     = "true"
      ARM_TENANT_ID                = var.tenant_id
      ARM_SUBSCRIPTION_ID          = local.subscription_id
      PLAN_CLIENT_ID               = module.subscription.umi_client_ids["${env}-plan"]
      APPLY_CLIENT_ID              = module.subscription.umi_client_ids["${env}-apply"]
      PLAN_SERVICE_CONNECTION      = azuredevops_serviceendpoint_azurerm.this["${env}-plan"].service_endpoint_name
      APPLY_SERVICE_CONNECTION     = azuredevops_serviceendpoint_azurerm.this["${env}-apply"].service_endpoint_name
      PLAN_SERVICE_CONNECTION_ID   = azuredevops_serviceendpoint_azurerm.this["${env}-plan"].id
      APPLY_SERVICE_CONNECTION_ID  = azuredevops_serviceendpoint_azurerm.this["${env}-apply"].id
      AZDO_ENVIRONMENT             = azuredevops_environment.this[env].name
    }
  }
}

resource "azuredevops_variable_group" "this" {
  for_each = local.envs

  project_id   = var.azure_devops.project_id
  name         = "vg-${local.workload}-${each.key}"
  description  = "Pipeline settings for the ${local.lz.name} landing zone (${each.key}). No secrets. Managed by ${var.managed_by}."
  allow_access = false

  dynamic "variable" {
    for_each = local.variable_groups[each.key]

    content {
      name  = variable.key
      value = variable.value
    }
  }
}
