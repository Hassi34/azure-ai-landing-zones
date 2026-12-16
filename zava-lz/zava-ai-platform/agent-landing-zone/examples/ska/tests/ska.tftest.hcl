# Plan-only test of the staff knowledge assistant instance with mocked providers.

mock_provider "azurerm" {
  # Workload resource group created by subscription vending.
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

variables {
  environment         = "dev"
  ai_gateway_endpoint = "https://apim-aigw-dev-eus2-1a2b.azure-api.net"
  ai_gateway_audience = "api://app-aigw-dev"
  ai_gateway_models = [
    { name = "gpt-5-nano", model_name = "gpt-5-nano", model_version = "2025-08-07" },
  ]
  ai_gateway_subscription_key = "test-key-not-a-secret"
}

run "spoke_is_found_by_deterministic_names" {
  command = plan

  assert {
    condition     = data.azurerm_virtual_network.spoke.name == "vnet-ska-dev-eus2-001" && data.azurerm_virtual_network.spoke.resource_group_name == "rg-ska-network-dev-eus2-001"
    error_message = "Spoke VNet lookup does not use the vended names."
  }

  assert {
    condition     = data.azurerm_route_table.spoke.name == "rt-ska-dev-eus2-001"
    error_message = "Route table lookup does not use the vended names."
  }
}

run "assistant_landing_zone" {
  command = plan

  assert {
    condition     = output.names.projects["assistant"] == "proj-ska-assistant-dev-eus2-001" && output.names.resource_group == "rg-ska-dev-eus2-001"
    error_message = "Unexpected names."
  }

  assert {
    condition     = output.model_names == ["ai-gateway/gpt-5-nano"]
    error_message = "Prompt agents must address models through the gateway connection."
  }

  assert {
    condition     = output.names.subnets["agent"] == "snet-ska-dev-eus2-001-agent"
    error_message = "Unexpected subnet name."
  }

  assert {
    condition     = module.agent_landing_zone.subnets["agent"].address_prefix == "10.100.68.0/24" && module.agent_landing_zone.subnets["pe"].address_prefix == "10.100.70.0/25"
    error_message = "Subnets must be carved from the vended /22."
  }

  assert {
    condition     = module.agent_landing_zone.grounding_with_bing == null && module.agent_landing_zone.container_apps_environment == null
    error_message = "Corp-PHI assistant: no Bing, Container Apps off by default."
  }
}

run "prod_uses_production_settings" {
  command = plan

  variables {
    environment         = "prod"
    ai_gateway_endpoint = "https://apim-aigw-prod-eus2-3c4d.azure-api.net"
    ai_gateway_audience = "api://app-aigw-prod"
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
    condition     = output.names.resource_group == "rg-ska-prod-eus2-001"
    error_message = "Unexpected prod resource group."
  }
}
