# stacks/ai-services: lookups by name and the Foundry composition (mocked, plan only).
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_subnet" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
    }
  }
  mock_data "azurerm_application_security_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-aif-pe-dev-eus2"
    }
  }
}

mock_provider "azapi" {
  override_during = plan

  mock_data "azapi_resource" {
    defaults = {
      id     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2"
      exists = true
    }
  }
}

# Each zone's ID ends in its name (the module checks the three Foundry zones).
override_data {
  target = data.azurerm_private_dns_zone.foundry["cognitive_services"]
  values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.cognitiveservices.azure.com" }
}
override_data {
  target = data.azurerm_private_dns_zone.foundry["openai"]
  values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.openai.azure.com" }
}
override_data {
  target = data.azurerm_private_dns_zone.foundry["ai_services"]
  values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.services.ai.azure.com" }
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000002"
  tenant_id       = "00000000-0000-0000-0000-000000000001"
  environment     = "dev"
  name_suffix     = "abc12"
  model_deployments = {
    "gpt-5-mini"             = { model_name = "gpt-5-mini", model_version = "2025-08-07", sku_name = "GlobalStandard", capacity = 100 }
    "text-embedding-3-small" = { model_name = "text-embedding-3-small", model_version = "1", sku_name = "DataZoneStandard", capacity = 100 }
  }
}

run "dev_foundry" {
  command = plan

  assert {
    condition     = module.foundry.name == "aif-aiplz-dev-eus2-abc12" && data.azurerm_resource_group.ai_services.name == "rg-aiplz-ai-dev-eus2"
    error_message = "Foundry account and resource group follow the naming contract."
  }

  assert {
    condition = (
      data.azurerm_subnet.private_endpoints.virtual_network_name == "vnet-aiplz-hub-dev-eus2" &&
      data.azurerm_subnet.private_endpoints.resource_group_name == "rg-aiplz-net-dev-eus2" &&
      data.azurerm_application_security_group.foundry_private_endpoint.name == "asg-aiplz-aif-pe-dev-eus2"
    )
    error_message = "The network is found by name in the network resource group (no remote state)."
  }

  assert {
    condition     = module.foundry.deployment_names == tolist(["gpt-5-mini", "text-embedding-3-small"])
    error_message = "Both deployments of ADR-009."
  }

  assert {
    condition     = length(module.deid) == 0 && length(data.azurerm_application_security_group.deid_private_endpoint) == 0 && output.deid_service_url == null
    error_message = "The de-identification service is off by default (ADR-048)."
  }

  assert {
    condition     = endswith(data.azapi_resource.log_analytics_workspace.resource_id, "/resourceGroups/rg-aiplz-mon-dev-eus2/providers/Microsoft.OperationalInsights/workspaces/log-aiplz-dev-eus2")
    error_message = "The workspace is found by name in the monitoring resource group."
  }
}

# The zone and group ID come from the service after it exists (read during apply): modules/deid-service tests them.
run "deid_enabled_adds_the_private_deid_service" {
  command = plan

  variables {
    deid_enabled = true
  }

  override_data {
    target = data.azurerm_resource_group.ai_services
    values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2", name = "rg-aiplz-ai-dev-eus2" }
  }
  override_data {
    target = data.azurerm_virtual_network.hub[0]
    values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2" }
  }
  override_data {
    target = data.azurerm_application_security_group.deid_private_endpoint[0]
    values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-deid-pe-dev-eus2" }
  }
  override_resource {
    target          = module.deid[0].azapi_resource.this
    override_during = plan
    values = {
      id     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.HealthDataAIServices/deidServices/deid-aiplz-dev-eus2"
      output = { properties = { serviceUrl = "https://abcdefghijk.api.eastus2.deid.azure.com" } }
    }
  }

  assert {
    condition = (
      module.deid[0].name == "deid-aiplz-dev-eus2" &&
      data.azurerm_application_security_group.deid_private_endpoint[0].name == "asg-aiplz-deid-pe-dev-eus2" &&
      data.azurerm_virtual_network.hub[0].name == "vnet-aiplz-hub-dev-eus2"
    )
    error_message = "The service and what it needs from the network stack follow the naming contract (ADR-048)."
  }
  assert {
    condition     = output.deid_service_url == "https://abcdefghijk.api.eastus2.deid.azure.com" && output.deid_service_name == "deid-aiplz-dev-eus2"
    error_message = "The stack outputs the service's name and its own service URL."
  }
}
