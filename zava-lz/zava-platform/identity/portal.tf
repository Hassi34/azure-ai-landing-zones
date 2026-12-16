# Agent portal app registration per environment (platform ADR-0109): the SPA signs users in, calls its
# backend with the portal's own access_as_user scope, and the backend exchanges that token on-behalf-of
# the user for the gateway of the same environment. The backend authenticates with a federated
# credential from its managed identity — no client secret.

data "azuread_application_published_app_ids" "well_known" {}

data "azuread_service_principal" "msgraph" {
  client_id = data.azuread_application_published_app_ids.well_known.result["MicrosoftGraph"]
}

resource "random_uuid" "portal_scope" {
  for_each = var.environments
}

resource "azuread_application" "portal" {
  for_each = var.environments

  display_name     = "app-portal-${each.key}"
  description      = "Zava agent portal (${each.key})."
  owners           = [data.azuread_client_config.current.object_id]
  sign_in_audience = "AzureADMyOrg"

  single_page_application {
    redirect_uris = lookup(var.portal_redirect_uris, each.key, [])
  }

  api {
    requested_access_token_version = 2

    oauth2_permission_scope {
      id                         = random_uuid.portal_scope[each.key].result
      value                      = "access_as_user"
      type                       = "User"
      enabled                    = true
      admin_consent_display_name = "Use the agent portal API as the signed-in user"
      admin_consent_description  = "Lets the agent portal SPA call its backend on behalf of the signed-in user."
      user_consent_display_name  = "Use the agent portal as you"
      user_consent_description   = "Lets the agent portal call its backend on your behalf."
    }
  }

  # Delegated: the gateway of the same environment (on-behalf-of), and Graph User.Read for sign-in.
  required_resource_access {
    resource_app_id = azuread_application.gateway[each.key].client_id

    resource_access {
      id   = random_uuid.gateway_scope[each.key].result
      type = "Scope"
    }
  }

  required_resource_access {
    resource_app_id = data.azuread_application_published_app_ids.well_known.result["MicrosoftGraph"]

    resource_access {
      id   = data.azuread_service_principal.msgraph.oauth2_permission_scope_ids["User.Read"]
      type = "Scope"
    }
  }

  lifecycle {
    ignore_changes = [identifier_uris] # managed by azuread_application_identifier_uri
  }
}

resource "azuread_application_identifier_uri" "portal" {
  for_each = var.environments

  application_id = azuread_application.portal[each.key].id
  identifier_uri = "api://${azuread_application.portal[each.key].client_id}"
}

resource "azuread_service_principal" "portal" {
  for_each = var.environments

  client_id                    = azuread_application.portal[each.key].client_id
  owners                       = [data.azuread_client_config.current.object_id]
  app_role_assignment_required = true # only assigned users (Agent-Portal-Users members) can sign in
}

# The gateway trusts the portal for its access_as_user scope, so users see no consent prompt for it.
resource "azuread_application_pre_authorized" "portal_on_gateway" {
  for_each = var.environments

  application_id       = azuread_application.gateway[each.key].id
  authorized_client_id = azuread_application.portal[each.key].client_id
  permission_ids       = [random_uuid.gateway_scope[each.key].result]
}

# Secretless backend: the portal backend's managed identity is trusted as a credential of the app.
resource "azuread_application_federated_identity_credential" "portal_backend" {
  for_each = var.portal_backend_identities

  application_id = azuread_application.portal[each.key].id
  display_name   = "portal-backend-managed-identity"
  description    = "Agent portal backend (${each.key}) managed identity."
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://login.microsoftonline.com/${var.tenant_id}/v2.0"
  subject        = each.value.principal_id
}
