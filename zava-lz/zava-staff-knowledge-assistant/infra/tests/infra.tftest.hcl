# Plan-only tests of the staff knowledge assistant landing zone with mocked providers (ska ADR-0100,
# ADR-0101). They prove lookups, names, guards and the data-plane role set — not that Azure accepts them.

mock_provider "azurerm" {
  mock_data "azurerm_resource_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-dev-eus2-001"
    }
  }

  mock_data "azurerm_virtual_network" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-ska-dev-eus2-001"
    }
  }

  mock_data "azurerm_route_table" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-ska-network-dev-eus2-001/providers/Microsoft.Network/routeTables/rt-ska-dev-eus2-001"
    }
  }

  mock_data "azurerm_user_assigned_identity" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000ska/resourceGroups/rg-tfstate-ska-dev-eus2-001/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-ska-apply-dev-eus2-001"
      principal_id = "11111111-1111-1111-1111-111111111111"
      client_id    = "22222222-2222-2222-2222-222222222222"
    }
  }

  mock_data "azurerm_subscriptions" {
    defaults = {
      subscriptions = [
        {
          display_name          = "sub-aigw-dev"
          subscription_id       = "00000000-0000-0000-0000-0000000000a1"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000a1"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
        {
          display_name          = "sub-platform"
          subscription_id       = "00000000-0000-0000-0000-0000000000b2"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000b2"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
      ]
    }
  }
}

mock_provider "azapi" {
  mock_data "azapi_client_config" {
    defaults = {
      subscription_id = "00000000-0000-0000-0000-000000000ska"
      tenant_id       = "00000000-0000-0000-0000-00000000aaaa"
    }
  }
}

mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

override_data {
  target = module.agent_landing_zone.data.azapi_resource.virtual_network
  values = {
    location = "eastus2"
    output   = { properties = { addressSpace = { addressPrefixes = ["10.100.68.0/22"] } } }
  }
}

override_data {
  target = module.agent_landing_zone.data.azapi_resource.ai_trace_workspace
  values = {
    id = "/subscriptions/00000000-0000-0000-0000-0000000000a1/resourceGroups/rg-aigw-dev-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-aigw-trace-dev-eus2-001"
  }
}

override_data {
  target = module.agent_landing_zone.data.azapi_resource.ampls
  values = {
    id = "/subscriptions/00000000-0000-0000-0000-0000000000b2/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Insights/privateLinkScopes/ampls-hub-eus2-001"
  }
}

# The Foundry account principal is read after the template's resources exist (depends_on), so at plan time it
# is unknown; mocked tests cannot assert it (a mocked apply fails on the template's random resource IDs).
override_data {
  target = data.azapi_resource.foundry_account
  values = {
    output = { principal_id = "33333333-3333-3333-3333-333333333333" }
  }
}

variables {
  environment         = "dev"
  ai_gateway_endpoint = "https://apim-aigw-dev-eus2-1a2b.azure-api.net"
  ai_gateway_audience = "api://44444444-4444-4444-4444-444444444444"
  ai_gateway_models = [
    { name = "gpt-5-nano", model_name = "gpt-5-nano", model_version = "2025-08-07" },
  ]
  ai_gateway_subscription_key = "test-key-not-a-secret"
}

run "vended_resources_are_found_by_deterministic_names" {
  command = plan

  assert {
    condition     = data.azurerm_virtual_network.spoke.name == "vnet-ska-dev-eus2-001" && data.azurerm_virtual_network.spoke.resource_group_name == "rg-ska-network-dev-eus2-001"
    error_message = "Spoke VNet lookup does not use the vended names."
  }

  assert {
    condition     = data.azurerm_route_table.spoke.name == "rt-ska-dev-eus2-001"
    error_message = "Route table lookup does not use the vended names."
  }

  assert {
    condition     = data.azurerm_user_assigned_identity.apply.name == "id-ska-apply-dev-eus2-001" && data.azurerm_user_assigned_identity.apply.resource_group_name == "rg-tfstate-ska-dev-eus2-001"
    error_message = "The release identity must be the vended apply identity id-ska-apply-<env>-eus2-001 in rg-tfstate-ska-<env>-eus2-001."
  }
}

run "assistant_landing_zone" {
  command = plan

  assert {
    condition     = output.names.projects["assistant"] == "proj-ska-assistant-dev-eus2-001" && output.names.resource_group == "rg-ska-dev-eus2-001"
    error_message = "Unexpected names."
  }

  assert {
    condition     = output.model_names == ["ai-gateway/gpt-5-nano"] && output.release_settings.model_prefix == "ai-gateway/"
    error_message = "The prompt agent must address its model through the gateway connection."
  }

  assert {
    condition     = module.agent_landing_zone.subnets["agent"].address_prefix == "10.100.68.0/24" && module.agent_landing_zone.subnets["pe"].address_prefix == "10.100.70.0/25"
    error_message = "Subnets must be carved from the vended /22."
  }

  assert {
    condition     = module.agent_landing_zone.grounding_with_bing == null && module.agent_landing_zone.container_apps_environment == null
    error_message = "Corp-PHI assistant: no Bing, Container Apps off by default."
  }

  assert {
    condition     = output.release_settings.documents_containers == ["policies", "sops", "formulary"]
    error_message = "The knowledge corpus uses the policies, sops and formulary containers."
  }

  assert {
    condition     = output.release_settings.search_connection_name == output.release_settings.search_name && startswith(output.release_settings.search_name, "srch-ska-dev-eus2-")
    error_message = "The AI Search tool uses the template's project connection, named after the Search service."
  }

  assert {
    condition     = output.release_settings.foundry_project_endpoint == "https://${output.names.foundry_account}.services.ai.azure.com/api/projects/proj-ska-assistant-dev-eus2-001"
    error_message = "Unexpected Foundry project endpoint."
  }

  assert {
    condition     = output.release_settings.ai_gateway_endpoint == "https://apim-aigw-dev-eus2-1a2b.azure-api.net"
    error_message = "Integrated vectorisation must call the same environment's gateway."
  }

  assert {
    condition     = output.release_settings.ai_gateway_audience == "api://44444444-4444-4444-4444-444444444444"
    error_message = "Search's custom Web API skill asks for a token for the gateway app (ska ADR-0121)."
  }
}

run "release_identity_gets_only_the_data_plane_roles_it_uses" {
  command = plan

  assert {
    condition = { for k, a in output.data_plane_role_assignments : k => a.role } == {
      release-documents-writer      = "Storage Blob Data Contributor"
      release-search-service        = "Search Service Contributor"
      release-search-reader         = "Search Index Data Reader"
      release-foundry-user          = "Azure AI User"
      foundry-account-search-reader = "Search Index Data Reader"
    }
    error_message = "Unexpected data-plane role set."
  }

  assert {
    condition     = alltrue([for k in ["release-documents-writer", "release-search-service", "release-search-reader", "release-foundry-user"] : azurerm_role_assignment.data_plane[k].principal_id == "11111111-1111-1111-1111-111111111111"])
    error_message = "Release roles must go to the vended apply identity."
  }

  assert {
    condition     = alltrue([for a in azurerm_role_assignment.data_plane : a.principal_type == "ServicePrincipal" && a.role_definition_name != "Owner" && a.role_definition_name != "User Access Administrator"])
    error_message = "Only non-privileged roles for service principals."
  }
}

run "prod_uses_production_settings" {
  command = plan

  variables {
    environment         = "prod"
    ai_gateway_endpoint = "https://apim-aigw-prod-eus2-3c4d.azure-api.net"
    ai_gateway_audience = "api://55555555-5555-5555-5555-555555555555"
  }

  override_data {
    target = module.agent_landing_zone.data.azapi_resource.ai_trace_workspace
    values = {
      id = "/subscriptions/00000000-0000-0000-0000-0000000000a3/resourceGroups/rg-aigw-prod-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-aigw-trace-prod-eus2-001"
    }
  }

  override_data {
    target = module.agent_landing_zone.data.azurerm_subscriptions.by_name
    values = {
      subscriptions = [
        {
          display_name          = "sub-aigw-prod"
          subscription_id       = "00000000-0000-0000-0000-0000000000a3"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000a3"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
        {
          display_name          = "sub-platform"
          subscription_id       = "00000000-0000-0000-0000-0000000000b2"
          tenant_id             = "00000000-0000-0000-0000-00000000aaaa"
          id                    = "/subscriptions/00000000-0000-0000-0000-0000000000b2"
          location_placement_id = ""
          quota_id              = ""
          spending_limit        = ""
          state                 = "Enabled"
          tags                  = {}
        },
      ]
    }
  }

  assert {
    condition     = module.agent_landing_zone.application_insights.ai_trace_workspace_id == "/subscriptions/00000000-0000-0000-0000-0000000000a3/resourceGroups/rg-aigw-prod-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-aigw-trace-prod-eus2-001"
    error_message = "Prod must bind to the prod AI trace workspace."
  }

  assert {
    condition     = output.names.resource_group == "rg-ska-prod-eus2-001" && data.azurerm_user_assigned_identity.apply.name == "id-ska-apply-prod-eus2-001" && data.azurerm_user_assigned_identity.apply.resource_group_name == "rg-tfstate-ska-prod-eus2-001"
    error_message = "Unexpected prod names."
  }
}

run "placeholder_gateway_endpoint_stops_the_plan" {
  command = plan

  variables {
    ai_gateway_endpoint = "https://apim-aigw-dev-eus2-xxxx.azure-api.net"
  }

  expect_failures = [var.ai_gateway_endpoint]
}

run "gateway_of_another_environment_is_rejected" {
  command = plan

  variables {
    ai_gateway_endpoint = "https://apim-aigw-prod-eus2-3c4d.azure-api.net"
  }

  expect_failures = [var.ai_gateway_endpoint]
}

run "placeholder_audience_stops_the_plan" {
  command = plan

  variables {
    ai_gateway_audience = "api://00000000-0000-0000-0000-000000000000"
  }

  expect_failures = [var.ai_gateway_audience]
}

run "contract_without_gpt_5_nano_is_rejected" {
  command = plan

  variables {
    ai_gateway_models = [
      { name = "gpt-4.1-mini", model_name = "gpt-4.1-mini", model_version = "2025-04-14" },
    ]
  }

  expect_failures = [var.ai_gateway_models]
}
