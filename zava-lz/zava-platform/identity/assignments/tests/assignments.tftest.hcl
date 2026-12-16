mock_provider "azuread" {
  mock_data "azuread_application_published_app_ids" {
    defaults = {
      result = { MicrosoftGraph = "00000003-0000-0000-c000-000000000000" }
    }
  }

  mock_data "azuread_application" {
    defaults = {
      client_id = "ffffffff-0000-0000-0000-000000000001"
    }
  }

  mock_data "azuread_group" {
    defaults = {
      members = ["aaaaaaaa-0000-0000-0000-000000000001", "aaaaaaaa-0000-0000-0000-000000000002"]
    }
  }

  mock_data "azuread_service_principal" {
    defaults = {
      object_id = "bbbbbbbb-0000-0000-0000-000000000001"
      app_role_ids = {
        "Model.Invoke"         = "cccccccc-0000-0000-0000-000000000001"
        "MCP.Invoke"           = "cccccccc-0000-0000-0000-000000000002"
        "Agent.Invoke"         = "cccccccc-0000-0000-0000-000000000003"
        "Application.Read.All" = "dddddddd-0000-0000-0000-000000000001"
      }
    }
  }
}

variables {
  tenant_id = "00000000-0000-0000-0000-00000000aaaa"
}

run "portal_members_assigned_individually_per_environment" {
  command = plan

  assert {
    condition     = length(azuread_app_role_assignment.portal_users) == 4 && length(azuread_app_role_assignment.portal_users_agent_invoke) == 4
    error_message = "2 members x 2 environments must each get portal access and Agent.Invoke."
  }

  assert {
    condition     = alltrue([for a in azuread_app_role_assignment.portal_users : a.app_role_id == "00000000-0000-0000-0000-000000000000"])
    error_message = "Portal sign-in uses the default access role."
  }
}

run "workload_identities_get_gateway_roles" {
  command = plan

  variables {
    gateway_role_assignments = {
      ska-prod-agent = {
        environment         = "prod"
        role                = "Model.Invoke"
        principal_object_id = "dddddddd-0000-0000-0000-000000000001"
      }
    }
  }

  assert {
    condition     = azuread_app_role_assignment.gateway["ska-prod-agent"].app_role_id == "cccccccc-0000-0000-0000-000000000001"
    error_message = "Model.Invoke role ID not used."
  }
}

run "rejects_unknown_role" {
  command = plan

  variables {
    gateway_role_assignments = {
      bad = {
        environment         = "prod"
        role                = "Admin"
        principal_object_id = "dddddddd-0000-0000-0000-000000000001"
      }
    }
  }

  expect_failures = [var.gateway_role_assignments]
}

run "gateway_identities_read_applications" {
  command = plan

  variables {
    graph_application_readers = ["id-aigw-plan-dev-eus2-001", "id-aigw-apply-dev-eus2-001"]
  }

  assert {
    condition     = length(azuread_app_role_assignment.graph_application_read) == 2
    error_message = "Each listed identity gets one Graph grant."
  }

  assert {
    condition     = alltrue([for a in azuread_app_role_assignment.graph_application_read : a.app_role_id == "dddddddd-0000-0000-0000-000000000001"])
    error_message = "The grant is Application.Read.All."
  }
}

run "portal_admin_consent" {
  command = plan

  assert {
    condition     = length(azuread_service_principal_delegated_permission_grant.portal_self) == 2 && length(azuread_service_principal_delegated_permission_grant.portal_graph) == 2
    error_message = "Each environment's portal SPA gets consent for its own scope and the sign-in basics."
  }

  assert {
    condition     = toset(azuread_service_principal_delegated_permission_grant.portal_graph["dev"].claim_values) == toset(["openid", "profile", "offline_access", "User.Read"])
    error_message = "Graph consent is limited to sign-in basics."
  }
}
