# modules/gateway-entra-app: audience-only app, no credentials.
#   terraform init -backend=false && terraform test

mock_provider "azuread" {
  override_during = plan

  mock_data "azuread_client_config" {
    defaults = {
      object_id = "00000000-0000-0000-0000-0000000000a1"
      tenant_id = "00000000-0000-0000-0000-000000000001"
    }
  }
}

variables {
  display_name   = "app-aigw-dev"
  identifier_uri = "api://app-aigw-dev"
}

run "audience_only_app" {
  command = plan

  assert {
    condition = (
      azuread_application.gateway.identifier_uris == toset(["api://app-aigw-dev"]) &&
      azuread_application.gateway.api[0].requested_access_token_version == 2 &&
      azuread_application.gateway.sign_in_audience == "AzureADMyOrg"
    )
    error_message = "Single-tenant app with identifier URI api://app-aigw-dev and v2 tokens (aud = client ID)."
  }

  assert {
    condition     = length(azuread_application.gateway.password) == 0
    error_message = "No password credential: the app is only an audience."
  }

  assert {
    condition     = contains(azuread_application.gateway.owners, "00000000-0000-0000-0000-0000000000a1")
    error_message = "The identity running Terraform owns the app (Application.ReadWrite.OwnedBy)."
  }

  assert {
    condition = (
      one(azuread_application.gateway.app_role).value == "Gateway.Invoke" &&
      one(azuread_application.gateway.app_role).allowed_member_types == toset(["Application"]) &&
      one(azuread_application.gateway.app_role).id == uuidv5("url", "api://app-aigw-dev/roles/Gateway.Invoke")
    )
    error_message = "Gateway.Invoke is defined for applications with a stable ID."
  }

  assert {
    condition     = azuread_service_principal.gateway.app_role_assignment_required == false
    error_message = "Lab: callers are authorised by the gateway's allow-list, not by role assignment."
  }
}

run "role_id_differs_per_environment" {
  command = plan

  variables {
    display_name   = "app-aigw-prod"
    identifier_uri = "api://app-aigw-prod"
  }

  assert {
    condition     = output.invoke_role_id != uuidv5("url", "api://app-aigw-dev/roles/Gateway.Invoke")
    error_message = "Each environment's app has its own role ID."
  }
}

run "identifier_uri_must_be_api_scheme" {
  command = plan

  variables {
    identifier_uri = "https://app-aigw-dev"
  }

  expect_failures = [var.identifier_uri]
}
