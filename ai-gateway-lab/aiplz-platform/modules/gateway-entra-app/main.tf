# =============================================================================
# gateway-entra-app: the resource app every gateway call is for (app-aigw-<env>, guide page 06). It is only an
# audience: no secret, no certificate, nothing signs in as it. v2 tokens carry its client ID as audience; v1 tokens
# its identifier URI (ADR-027), and the gateway accepts both.
# =============================================================================

data "azuread_client_config" "current" {}

locals {
  # A stable role ID derived from the identifier URI: renaming the display name keeps assignments.
  invoke_role_id = uuidv5("url", "${var.identifier_uri}/roles/${var.invoke_role_value}")
}

resource "azuread_application" "gateway" {
  display_name            = var.display_name
  description             = "Audience of the AI gateway (${var.identifier_uri}). No credentials: nothing signs in as this app."
  owners                  = distinct(concat([data.azuread_client_config.current.object_id], tolist(var.owners)))
  sign_in_audience        = "AzureADMyOrg"
  prevent_duplicate_names = true

  # The tenant accepts a non-default identifier URI (api://app-aigw-<env>) for a single-tenant app. A tenant whose
  # app-management policy refuses it needs api://<client id> and the audience named value to match.
  identifier_uris = [var.identifier_uri]

  api {
    # aud = client ID in v2 tokens: what validate-azure-ad-token checks first (ADR-027).
    requested_access_token_version = 2
  }

  # Defined for production, where callers receive it through access packages; not required by the lab's policy.
  app_role {
    id                   = local.invoke_role_id
    allowed_member_types = ["Application"]
    display_name         = var.invoke_role_value
    description          = "Call the AI gateway (production: granted through access packages; the lab uses the onboarding allow-list)."
    enabled              = true
    value                = var.invoke_role_value
  }
}

resource "azuread_service_principal" "gateway" {
  client_id = azuread_application.gateway.client_id
  # Same owners as the app, so whoever applied this can also update and destroy it.
  owners = azuread_application.gateway.owners
  # Lab: the gateway's allow-list authorises callers (ADR-008). Production: true, with Gateway.Invoke assignments.
  app_role_assignment_required = false
}
