# AI gateway app registration per environment: the token audience APIM validates (platform ADR-0108,
# ai-platform ADR-0011). No secrets. App role assignments are made by identity/assignments (ADR-0112).

resource "random_uuid" "gateway_role" {
  for_each = local.gateway_role_keys
}

resource "random_uuid" "gateway_scope" {
  for_each = var.environments
}

resource "azuread_application" "gateway" {
  for_each = var.environments

  display_name     = "app-aigw-${each.key}"
  description      = "Zava AI gateway (${each.key}): audience for gateway access tokens."
  owners           = [data.azuread_client_config.current.object_id]
  sign_in_audience = "AzureADMyOrg"

  api {
    requested_access_token_version = 2

    oauth2_permission_scope {
      id                         = random_uuid.gateway_scope[each.key].result
      value                      = "access_as_user"
      type                       = "User"
      enabled                    = true
      admin_consent_display_name = "Access the AI gateway as the signed-in user"
      admin_consent_description  = "Lets an application call the Zava AI gateway on behalf of the signed-in user."
      user_consent_display_name  = "Access the AI gateway as you"
      user_consent_description   = "Lets the application call the Zava AI gateway on your behalf."
    }
  }

  dynamic "app_role" {
    for_each = local.gateway_roles
    content {
      id                   = random_uuid.gateway_role["${each.key}/${app_role.key}"].result
      value                = app_role.key
      display_name         = app_role.key
      description          = app_role.value
      allowed_member_types = ["User", "Application"]
      enabled              = true
    }
  }

  lifecycle {
    ignore_changes = [identifier_uris] # managed by azuread_application_identifier_uri
  }
}

resource "azuread_application_identifier_uri" "gateway" {
  for_each = var.environments

  application_id = azuread_application.gateway[each.key].id
  identifier_uri = "api://${azuread_application.gateway[each.key].client_id}"
}

resource "azuread_service_principal" "gateway" {
  for_each = var.environments

  client_id                    = azuread_application.gateway[each.key].client_id
  owners                       = [data.azuread_client_config.current.object_id]
  app_role_assignment_required = true
}
