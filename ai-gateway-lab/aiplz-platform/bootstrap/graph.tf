# Microsoft Graph application permissions (ADR-030). The platform's identity stack creates the gateway's Entra
# application app-aigw-<env>; with Application.ReadWrite.OwnedBy the apply identity can manage only the
# applications it owns. Application.Read.All lets the plan identity, and the apply identity's re-plan (ADR-035),
# read them. Granting needs Global Administrator or Privileged Role Administrator (guide 2.2).

data "azuread_application_published_app_ids" "well_known" {}

data "azuread_service_principal" "msgraph" {
  client_id = data.azuread_application_published_app_ids.well_known.result["MicrosoftGraph"]
}

locals {
  graph_permissions = merge([
    for env in local.environments : {
      "platform-plan-${env}/Application.Read.All"           = { identity = "platform-plan-${env}", permission = "Application.Read.All" }
      "platform-apply-${env}/Application.Read.All"          = { identity = "platform-apply-${env}", permission = "Application.Read.All" }
      "platform-apply-${env}/Application.ReadWrite.OwnedBy" = { identity = "platform-apply-${env}", permission = "Application.ReadWrite.OwnedBy" }
    }
  ]...)
}

resource "azuread_app_role_assignment" "graph" {
  for_each = local.graph_permissions

  app_role_id         = data.azuread_service_principal.msgraph.app_role_ids[each.value.permission]
  principal_object_id = azurerm_user_assigned_identity.pipeline[each.value.identity].principal_id
  resource_object_id  = data.azuread_service_principal.msgraph.object_id
}
