# Variable groups (brief §5.4). Non-secret values only; pipelines map them to TF_VAR_* and ARM_* variables. Every
# project gets the same three names (vg-aiplz-common, vg-aiplz-dev, vg-aiplz-prod), so the shared templates read them
# unchanged in the platform project and in each agent project (ADR-047); each holds only its own project's values.

resource "azuredevops_variable_group" "common" {
  for_each = local.projects

  project_id   = local.project_ids[each.key]
  name         = "vg-aiplz-common"
  description  = "Values every pipeline needs (brief §5.4). Managed by aiplz-platform/bootstrap: change them there."
  allow_access = false

  dynamic "variable" {
    for_each = {
      TENANT_ID             = var.tenant_id
      SUBSCRIPTION_ID       = var.subscription_id
      LOCATION              = var.location
      NAME_SUFFIX           = local.suffix
      STATE_RESOURCE_GROUP  = azurerm_resource_group.this["tfstate"].name
      STATE_STORAGE_ACCOUNT = azurerm_storage_account.state.name
      TERRAFORM_VERSION     = trimspace(file("${path.module}/../.terraform-version"))
      ADO_ORG_URL           = var.azure_devops_org_url
      ADO_PROJECT           = each.value.name
    }
    content {
      name  = variable.key
      value = variable.value
    }
  }
}

locals {
  # Key "<project>-<env>": platform-dev, platform-prod, <code>-dev, <code>-prod.
  environment_variable_groups = {
    for t in setproduct(keys(local.projects), local.environments) : "${t[0]}-${t[1]}" => { project = t[0], environment = t[1] }
  }
}

resource "azuredevops_variable_group" "environment" {
  for_each = local.environment_variable_groups

  project_id   = local.project_ids[each.value.project]
  name         = "vg-aiplz-${each.value.environment}"
  description  = "Service connection and identity IDs for ${each.value.environment} (brief §5.4). Managed by aiplz-platform/bootstrap."
  allow_access = false

  dynamic "variable" {
    for_each = merge(
      { ENVIRONMENT = each.value.environment },
      # The connections of the repositories in this project only.
      merge([
        for id, v in local.pipeline_identities : {
          "${v.variable_prefix}_SERVICE_CONNECTION_ID" = azuredevops_serviceendpoint_azurerm.pipeline[id].id
          "${v.variable_prefix}_CLIENT_ID"             = azurerm_user_assigned_identity.pipeline[id].client_id
        } if v.environment == each.value.environment && v.project == each.value.project
      ]...),
      # Roles granted by Terraform to another repository's apply identity: the platform's network and gateway stacks
      # and every agent landing zone grant gateway-config's (brief §5.4, §5.11); an agent project also gets its own.
      { GWCFG_APPLY_PRINCIPAL_ID = azurerm_user_assigned_identity.pipeline["gwcfg-apply-${each.value.environment}"].principal_id },
      {
        for code in [each.value.project] :
        "${local.repositories["agent-${code}"].variable_prefix}_APPLY_PRINCIPAL_ID" => azurerm_user_assigned_identity.pipeline["agent-${code}-apply-${each.value.environment}"].principal_id
        if code != "platform"
      },
    )
    content {
      name  = variable.key
      value = variable.value
    }
  }
}
