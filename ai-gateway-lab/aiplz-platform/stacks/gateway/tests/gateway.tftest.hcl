# stacks/gateway: lookups by name, the contract named values, the two-pass close (mocked, plan only).
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_application_security_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-apim-pe-dev-eus2"
    }
  }
  mock_data "azurerm_private_dns_zone" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.azure-api.net"
    }
  }
  mock_data "azurerm_application_insights" {
    defaults = {
      id                = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.Insights/components/appi-aiplz-dev-eus2"
      connection_string = "InstrumentationKey=00000000-0000-0000-0000-000000000000"
    }
  }
}

mock_provider "azapi" {
  override_during = plan

  # Steady state: the gateway exists (pass 2 and later). Pass 1 is tested below.
  mock_data "azapi_resource" {
    defaults = {
      exists = true
    }
  }
}

mock_provider "azuread" {
  override_during = plan

  mock_data "azuread_application" {
    defaults = {
      client_id = "00000000-0000-0000-0000-0000000000c1"
    }
  }
}

override_data {
  target = data.azurerm_subnet.apim_outbound
  values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-apim-out" }
}
override_data {
  target = data.azurerm_subnet.private_endpoints
  values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe" }
}
override_data {
  target = data.azapi_resource.foundry_account
  values = {
    id     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-aiplz-dev-eus2-abc12"
    exists = true
  }
}
override_data {
  target = data.azapi_resource.log_analytics_workspace
  values = {
    id     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
    exists = true
  }
}

variables {
  subscription_id             = "00000000-0000-0000-0000-000000000002"
  tenant_id                   = "00000000-0000-0000-0000-000000000001"
  environment                 = "dev"
  name_suffix                 = "abc12"
  apim_publisher_name         = "AI platform team"
  apim_publisher_email        = "ai-platform@example.com"
  gateway_config_principal_id = "00000000-0000-0000-0000-00000000000a"
}

run "dev_gateway_steady_state" {
  command = plan

  assert {
    condition     = module.apim_gateway.name == "apim-aiplz-dev-eus2-abc12" && data.azurerm_resource_group.gateway.name == "rg-aiplz-gw-dev-eus2"
    error_message = "Gateway name and resource group follow the naming contract."
  }

  assert {
    condition     = output.public_network_access_enabled == false && output.apim_existed_before_apply == true
    error_message = "An existing gateway is kept closed."
  }

  assert {
    condition     = data.azuread_application.gateway.identifier_uri == "api://app-aigw-dev"
    error_message = "The gateway app is found by its unique identifier URI."
  }

  assert {
    condition     = module.apim_gateway.named_value_names == tolist(["aiplz-env", "aiplz-gateway-app-client-id", "aiplz-gateway-audience", "aiplz-tenant-id"])
    error_message = "The four contract named values."
  }

  assert {
    condition     = local.names.apim_logger == "appi-logger" && data.azurerm_application_insights.this.name == "appi-aiplz-dev-eus2"
    error_message = "The logger is appi-logger and writes to the environment's App Insights (found by name)."
  }
}

# The Foundry entrance (ADR-050): pass 2 leaves public access on, and only because of the switch.
run "foundry_agents_keep_public_access_after_pass_2" {
  command = plan

  variables {
    foundry_agents_enabled = true
  }

  assert {
    condition     = output.public_network_access_enabled == true && output.apim_existed_before_apply == true && output.foundry_agents_enabled == true
    error_message = "With foundry_agents_enabled an existing gateway stays open (its private endpoint stays: modules/apim-gateway)."
  }
}

# Pass 1 (the service does not exist yet) is tested in modules/apim-gateway: Terraform cannot expect the failure of
# a child module's check block, which warns on every pass-1 plan.

run "prod_gateway" {
  command = plan

  variables {
    environment = "prod"
  }

  assert {
    condition     = module.apim_gateway.name == "apim-aiplz-prod-eus2-abc12" && data.azuread_application.gateway.identifier_uri == "api://app-aigw-prod"
    error_message = "prod names"
  }
}

run "deid_enabled_grants_the_gateway_its_role" {
  command = plan

  variables {
    deid_enabled = true
  }

  override_data {
    target = data.azapi_resource.deid[0]
    values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.HealthDataAIServices/deidServices/deid-aiplz-dev-eus2" }
  }

  assert {
    condition     = endswith(data.azapi_resource.deid[0].resource_id, "/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.HealthDataAIServices/deidServices/deid-aiplz-dev-eus2")
    error_message = "The service is found by name in the AI services resource group (ADR-048)."
  }
  assert {
    condition     = length(module.apim_gateway.deid_role_assignment_ids) == 1
    error_message = "The gateway identity gets DeID Realtime Data User on the service."
  }
}

run "usage_pipeline_adds_the_logger" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  override_data {
    target = data.azapi_resource.usage_event_hub[0]
    values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/evhns-aiplz-dev-eus2-abcde/eventhubs/aiplz-usage" }
  }

  assert {
    condition     = endswith(data.azapi_resource.usage_event_hub[0].resource_id, "/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.EventHub/namespaces/${local.names.usage_pipeline.event_hubs_namespace}/eventhubs/aiplz-usage")
    error_message = "The event hub is found by name in the monitoring resource group (ADR-051)."
  }
  # The logger and the sender role themselves are tested in modules/apim-gateway (usage_logger_is_keyless).
}

run "usage_pipeline_off_no_logger" {
  command = plan

  assert {
    condition     = length(data.azapi_resource.usage_event_hub) == 0
    error_message = "Off (the lab's default): no event hub lookup, no logger."
  }
}
