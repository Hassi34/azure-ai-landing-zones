# modules/network-hub: subnets, NSG rules (brief §5.10), validation.
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

variables {
  name                = "vnet-aiplz-hub-dev-eus2"
  resource_group_name = "rg-aiplz-net-dev-eus2"
  location            = "eastus2"
  address_space       = "10.60.0.0/22"
  app_address_range   = "10.60.0.0/20"
  subnets = {
    apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.0.0/26" }
    private_endpoints = { name = "snet-pe", address_prefix = "10.60.0.64/26" }
  }
  network_security_group_names     = { apim_outbound = "nsg-aiplz-apim-out-dev-eus2", private_endpoints = "nsg-aiplz-pe-dev-eus2" }
  application_security_group_names = { apim_private_endpoint = "asg-aiplz-apim-pe-dev-eus2", foundry_private_endpoint = "asg-aiplz-aif-pe-dev-eus2" }
}

run "subnets_follow_the_design" {
  command = plan

  assert {
    condition = (
      one(azurerm_subnet.apim_outbound.delegation).service_delegation[0].name == "Microsoft.Web/serverFarms" &&
      azurerm_subnet.apim_outbound.default_outbound_access_enabled == true &&
      azurerm_subnet.private_endpoints.default_outbound_access_enabled == false &&
      azurerm_subnet.private_endpoints.private_endpoint_network_policies == "Enabled" &&
      length(azurerm_subnet.private_endpoints.delegation) == 0
    )
    error_message = "snet-apim-out: serverFarms delegation, default outbound on; snet-pe: undelegated, private, network policies on."
  }
}

run "nsg_rules_follow_the_design" {
  command = plan

  assert {
    condition = (
      { for k, r in azurerm_network_security_rule.this : k => r.priority if r.network_security_group_name == "nsg-aiplz-apim-out-dev-eus2" } == {
        AllowFoundryPrivateEndpointHttpsOutbound = 100
        AllowAzureKeyVaultHttpsOutbound          = 110
        AllowEntraIdHttpsOutbound                = 120
        AllowAzureMonitorHttpsOutbound           = 130
        DenyInternetOutbound                     = 4000
      }
    )
    error_message = "nsg-apim-out: Foundry PE 100, AzureKeyVault 110 (Microsoft requirement), Entra 120, Monitor 130, deny Internet 4000."
  }

  assert {
    condition = (
      azurerm_network_security_rule.this["AllowFoundryPrivateEndpointHttpsOutbound"].destination_address_prefix == "10.60.0.64/26" &&
      azurerm_network_security_rule.this["AllowAzureKeyVaultHttpsOutbound"].destination_address_prefix == "AzureKeyVault" &&
      azurerm_network_security_rule.this["AllowAzureKeyVaultHttpsOutbound"].destination_port_range == "443"
    )
    error_message = "The integration subnet reaches snet-pe and AzureKeyVault on 443."
  }

  assert {
    condition = (
      azurerm_network_security_rule.this["AllowAppsToApimPrivateEndpointHttpsInbound"].source_address_prefix == "10.60.0.0/20" &&
      azurerm_network_security_rule.this["AllowAppsToApimPrivateEndpointHttpsInbound"].destination_address_prefix == null &&
      length(azurerm_network_security_rule.this["AllowAppsToApimPrivateEndpointHttpsInbound"].destination_application_security_group_ids) == 1 &&
      azurerm_network_security_rule.this["AllowApimToFoundryPrivateEndpointHttpsInbound"].source_address_prefix == "10.60.0.0/26" &&
      azurerm_network_security_rule.this["DenyAllInbound"].priority == 4000 &&
      azurerm_network_security_rule.this["DenyAllInbound"].access == "Deny"
    )
    error_message = "nsg-pe: env range -> APIM PE ASG 100, snet-apim-out -> Foundry PE ASG 110, deny all 4000."
  }

  assert {
    condition     = length(azurerm_application_security_group.this) == 2 && length(azurerm_network_security_group.this) == 2
    error_message = "Two ASGs and two NSGs."
  }

  assert {
    condition     = !contains(keys(azurerm_network_security_rule.this), "AllowApimToDeidPrivateEndpointHttpsInbound")
    error_message = "Without the de-identification service there is no rule for it."
  }
}

run "deid_private_endpoint_gets_its_asg_and_rule" {
  command = plan

  variables {
    application_security_group_names = {
      apim_private_endpoint    = "asg-aiplz-apim-pe-dev-eus2"
      foundry_private_endpoint = "asg-aiplz-aif-pe-dev-eus2"
      deid_private_endpoint    = "asg-aiplz-deid-pe-dev-eus2"
    }
  }

  assert {
    condition = (
      length(azurerm_application_security_group.this) == 3 &&
      azurerm_network_security_rule.this["AllowApimToDeidPrivateEndpointHttpsInbound"].priority == 120 &&
      azurerm_network_security_rule.this["AllowApimToDeidPrivateEndpointHttpsInbound"].source_address_prefix == "10.60.0.0/26" &&
      azurerm_network_security_rule.this["AllowApimToDeidPrivateEndpointHttpsInbound"].destination_port_range == "443" &&
      length(azurerm_network_security_rule.this["AllowApimToDeidPrivateEndpointHttpsInbound"].destination_application_security_group_ids) == 1
    )
    error_message = "With the de-identification service (ADR-048): a third ASG and nsg-pe rule 120 from snet-apim-out on 443."
  }
}

run "usage_pipeline_gets_its_subnet_nsg_asg_and_rules" {
  command = plan

  variables {
    subnets = {
      apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.0.0/26" }
      private_endpoints = { name = "snet-pe", address_prefix = "10.60.0.64/26" }
      functions         = { name = "snet-func", address_prefix = "10.60.0.128/27" }
    }
    network_security_group_names = { apim_outbound = "nsg-aiplz-apim-out-dev-eus2", private_endpoints = "nsg-aiplz-pe-dev-eus2", functions = "nsg-aiplz-func-dev-eus2" }
    application_security_group_names = {
      apim_private_endpoint     = "asg-aiplz-apim-pe-dev-eus2"
      foundry_private_endpoint  = "asg-aiplz-aif-pe-dev-eus2"
      eventhub_private_endpoint = "asg-aiplz-evh-pe-dev-eus2"
    }
  }

  assert {
    condition = (
      one(azurerm_subnet.functions[0].delegation).service_delegation[0].name == "Microsoft.App/environments" &&
      azurerm_subnet.functions[0].service_endpoint[0].service == "Microsoft.Storage" &&
      length(azurerm_network_security_group.this) == 3 && length(azurerm_application_security_group.this) == 3
    )
    error_message = "snet-func is delegated to Microsoft.App/environments (Flex Consumption) with the Storage service endpoint, and has nsg-func; the Event Hubs private endpoint has its ASG (ADR-051)."
  }

  assert {
    condition = (
      azurerm_network_security_rule.this["AllowApimToEventHubsPrivateEndpointInbound"].priority == 130 &&
      azurerm_network_security_rule.this["AllowApimToEventHubsPrivateEndpointInbound"].source_address_prefix == "10.60.0.0/26" &&
      azurerm_network_security_rule.this["AllowFunctionsToEventHubsPrivateEndpointInbound"].source_address_prefix == "10.60.0.128/27" &&
      azurerm_network_security_rule.this["AllowFunctionsToEventHubsPrivateEndpointInbound"].destination_port_ranges == toset(["443", "5671-5672"]) &&
      azurerm_network_security_rule.this["AllowEventHubsPrivateEndpointOutbound"].network_security_group_name == "nsg-aiplz-apim-out-dev-eus2" &&
      azurerm_network_security_rule.this["AllowEventHubsPrivateEndpointOutbound"].destination_port_range == null
    )
    error_message = "Only snet-apim-out (the gateway) and snet-func (the function) reach the Event Hubs private endpoint, on 443 and AMQP 5671-5672."
  }

  assert {
    condition = (
      { for k, r in azurerm_network_security_rule.this : k => r.priority if r.network_security_group_name == "nsg-aiplz-func-dev-eus2" && r.direction == "Outbound" } == {
        AllowFunctionsEventHubsOutbound    = 100
        AllowFunctionsStorageOutbound      = 110
        AllowFunctionsAzureMonitorOutbound = 120
        AllowFunctionsEntraIdOutbound      = 130
        DenyFunctionsInternetOutbound      = 4000
      }
    )
    error_message = "nsg-func: Event Hubs PE 100, Storage 110, Azure Monitor 120, Entra 130, deny Internet 4000."
  }
}

run "usage_pipeline_needs_both_parts" {
  command = plan

  variables {
    application_security_group_names = {
      apim_private_endpoint     = "asg-aiplz-apim-pe-dev-eus2"
      foundry_private_endpoint  = "asg-aiplz-aif-pe-dev-eus2"
      eventhub_private_endpoint = "asg-aiplz-evh-pe-dev-eus2"
    }
  }

  expect_failures = [var.application_security_group_names]
}

run "functions_subnet_must_not_overlap" {
  command = plan

  variables {
    subnets = {
      apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.0.0/26" }
      private_endpoints = { name = "snet-pe", address_prefix = "10.60.0.64/26" }
      functions         = { name = "snet-func", address_prefix = "10.60.0.96/27" }
    }
    network_security_group_names = { apim_outbound = "nsg-aiplz-apim-out-dev-eus2", private_endpoints = "nsg-aiplz-pe-dev-eus2", functions = "nsg-aiplz-func-dev-eus2" }
    application_security_group_names = {
      apim_private_endpoint     = "asg-aiplz-apim-pe-dev-eus2"
      foundry_private_endpoint  = "asg-aiplz-aif-pe-dev-eus2"
      eventhub_private_endpoint = "asg-aiplz-evh-pe-dev-eus2"
    }
  }

  expect_failures = [var.subnets]
}

run "prod_ranges" {
  command = plan

  variables {
    name              = "vnet-aiplz-hub-prod-eus2"
    address_space     = "10.60.16.0/22"
    app_address_range = "10.60.16.0/20"
    subnets = {
      apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.16.0/26" }
      private_endpoints = { name = "snet-pe", address_prefix = "10.60.16.64/26" }
    }
  }

  assert {
    condition     = output.subnet_address_prefixes.private_endpoints == "10.60.16.64/26"
    error_message = "prod ranges"
  }
}

run "integration_subnet_too_small" {
  command = plan

  variables {
    subnets = {
      apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.0.0/28" }
      private_endpoints = { name = "snet-pe", address_prefix = "10.60.0.64/26" }
    }
  }

  expect_failures = [var.subnets]
}

run "subnet_outside_the_hub" {
  command = plan

  variables {
    subnets = {
      apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.4.0/26" }
      private_endpoints = { name = "snet-pe", address_prefix = "10.60.0.64/26" }
    }
  }

  expect_failures = [var.subnets]
}

run "overlapping_subnets" {
  command = plan

  variables {
    subnets = {
      apim_outbound     = { name = "snet-apim-out", address_prefix = "10.60.0.0/25" }
      private_endpoints = { name = "snet-pe", address_prefix = "10.60.0.64/26" }
    }
  }

  expect_failures = [var.subnets]
}
