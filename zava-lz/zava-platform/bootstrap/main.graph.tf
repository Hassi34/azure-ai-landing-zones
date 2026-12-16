# Microsoft Graph application permissions for the identity layer (platform ADR-0098). Granting them
# needs the operator to be a Privileged Role Administrator or Global Administrator.

data "azuread_application_published_app_ids" "well_known" {}

data "azuread_service_principal" "msgraph" {
  client_id = data.azuread_application_published_app_ids.well_known.result["MicrosoftGraph"]
}

resource "azuread_app_role_assignment" "graph" {
  for_each = local.graph_grants

  app_role_id         = data.azuread_service_principal.msgraph.app_role_ids[each.value.permission]
  principal_object_id = module.identity[each.value.identity].principal_id
  resource_object_id  = data.azuread_service_principal.msgraph.object_id
}
