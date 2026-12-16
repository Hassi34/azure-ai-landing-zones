mock_provider "random" {}

mock_provider "azuread" {
  mock_data "azuread_client_config" {
    defaults = {
      object_id = "11111111-1111-1111-1111-111111111111"
    }
  }

  mock_data "azuread_users" {
    defaults = {
      users = [
        { user_principal_name = "john.doe@contoso.com", object_id = "aaaaaaaa-0000-0000-0000-000000000001", account_enabled = true, display_name = "Owner", employee_id = "", mail = "", mail_nickname = "", onpremises_immutable_id = "", onpremises_sam_account_name = "", onpremises_user_principal_name = "", usage_location = "", user_type = "Member" },
        { user_principal_name = "clinician@contoso.com", object_id = "aaaaaaaa-0000-0000-0000-000000000002", account_enabled = true, display_name = "Clinician", employee_id = "", mail = "", mail_nickname = "", onpremises_immutable_id = "", onpremises_sam_account_name = "", onpremises_user_principal_name = "", usage_location = "", user_type = "Member" },
      ]
    }
  }

  mock_data "azuread_application_published_app_ids" {
    defaults = {
      result = { MicrosoftGraph = "00000003-0000-0000-c000-000000000000" }
    }
  }

  mock_data "azuread_service_principal" {
    defaults = {
      oauth2_permission_scope_ids = { "User.Read" = "e1fe6dd8-ba31-4d61-89e7-88639da4683d" }
    }
  }
}

variables {
  tenant_id = "00000000-0000-0000-0000-00000000aaaa"
}

run "groups_and_apps_without_members" {
  command = plan

  assert {
    condition     = length(azuread_group.persona) == 10
    error_message = "Expected the 10 persona groups."
  }

  assert {
    condition     = alltrue([for g in azuread_group.persona : g.security_enabled && !g.mail_enabled])
    error_message = "Persona groups must be security groups, not mail-enabled."
  }

  assert {
    condition     = toset([for a in azuread_application.gateway : a.display_name]) == toset(["app-aigw-dev", "app-aigw-prod"])
    error_message = "Expected one gateway app per environment."
  }

  assert {
    condition     = toset(keys(random_uuid.gateway_role)) == toset(["dev/Model.Invoke", "dev/MCP.Invoke", "dev/Agent.Invoke", "prod/Model.Invoke", "prod/MCP.Invoke", "prod/Agent.Invoke"])
    error_message = "Each gateway app needs Model.Invoke, MCP.Invoke and Agent.Invoke."
  }

  assert {
    condition     = alltrue([for sp in azuread_service_principal.portal : sp.app_role_assignment_required])
    error_message = "Portal sign-in must require assignment."
  }

  assert {
    condition     = length(azuread_application_federated_identity_credential.portal_backend) == 0
    error_message = "No backend credential until the portal backend exists."
  }
}

run "membership_from_upns" {
  command = plan

  variables {
    group_members = {
      "Platform-Owners"    = ["john.doe@contoso.com"]
      "Agent-Portal-Users" = ["john.doe@contoso.com", "clinician@contoso.com"]
    }
  }

  assert {
    condition     = toset(azuread_group.persona["Agent-Portal-Users"].members) == toset(["aaaaaaaa-0000-0000-0000-000000000001", "aaaaaaaa-0000-0000-0000-000000000002"])
    error_message = "UPNs must resolve to object IDs (case-insensitive)."
  }
}

run "backend_credential_and_redirects_when_portal_exists" {
  command = plan

  variables {
    portal_redirect_uris      = { prod = ["https://example.azurestaticapps.net/"] }
    portal_backend_identities = { prod = { principal_id = "eeeeeeee-0000-0000-0000-000000000001" } }
  }

  assert {
    condition     = azuread_application_federated_identity_credential.portal_backend["prod"].issuer == "https://login.microsoftonline.com/00000000-0000-0000-0000-00000000aaaa/v2.0"
    error_message = "Managed identity federated credential must use the tenant's v2.0 issuer."
  }
}

run "rejects_unknown_group" {
  command = plan

  variables {
    group_members = { "Domain-Admins" = ["john.doe@contoso.com"] }
  }

  expect_failures = [var.group_members]
}

run "rejects_insecure_redirect" {
  command = plan

  variables {
    portal_redirect_uris = { prod = ["http://portal.example.com/"] }
  }

  expect_failures = [var.portal_redirect_uris]
}
