# stacks/network: composition, names and the gateway-config grants (mocked, plan only).
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_resource_group" {
    defaults = {
      id       = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2"
      location = "eastus2"
    }
  }
}

variables {
  subscription_id               = "00000000-0000-0000-0000-000000000002"
  tenant_id                     = "00000000-0000-0000-0000-000000000001"
  environment                   = "dev"
  address_space                 = "10.60.0.0/22"
  environment_address_block     = "10.60.0.0/20"
  subnet_apim_outbound_cidr     = "10.60.0.0/26"
  subnet_private_endpoints_cidr = "10.60.0.64/26"
  gateway_config_principal_id   = "00000000-0000-0000-0000-00000000000a"
}

run "dev_network" {
  command = plan

  assert {
    condition     = data.azurerm_resource_group.network.name == "rg-aiplz-net-dev-eus2"
    error_message = "The stack reads the bootstrap-created network resource group by name."
  }

  assert {
    condition     = module.network_hub.vnet_name == "vnet-aiplz-hub-dev-eus2" && output.gateway_subnet_cidr == "10.60.0.64/26"
    error_message = "Hub VNet name and snet-pe prefix follow data.py."
  }

  assert {
    condition     = length(module.private_dns.zone_ids) == 5 && contains(keys(module.private_dns.zone_ids), "apim_gateway") && module.private_dns.zone_names["key_vault"] == "privatelink.vaultcore.azure.net"
    error_message = "The five private DNS zones of the design (the Key Vault zone for the workload landing zones' vaults, ADR-053)."
  }

  assert {
    condition     = toset(keys(output.application_security_group_ids)) == toset(["apim_private_endpoint", "foundry_private_endpoint"])
    error_message = "No ASG for the de-identification service while it is off (ADR-048)."
  }

  assert {
    condition = (
      azurerm_role_assignment.gateway_config_network_contributor.role_definition_name == "Network Contributor" &&
      azurerm_role_assignment.gateway_config_dns_zone_contributor.role_definition_name == "Private DNS Zone Contributor" &&
      azurerm_role_assignment.gateway_config_dns_zone_contributor.principal_id == var.gateway_config_principal_id &&
      azurerm_role_assignment.gateway_config_key_vault_zone_contributor.role_definition_name == "Private DNS Zone Contributor" &&
      azurerm_role_assignment.gateway_config_key_vault_zone_contributor.principal_id == var.gateway_config_principal_id
    )
    error_message = "gateway-config gets Network Contributor on the hub VNet and Private DNS Zone Contributor on the gateway zone."
  }
}

run "deid_enabled_adds_its_asg_and_rule" {
  command = plan

  variables {
    deid_enabled = true
  }

  assert {
    condition = (
      contains(keys(output.application_security_group_ids), "deid_private_endpoint") &&
      contains(module.network_hub.nsg_rule_names, "AllowApimToDeidPrivateEndpointHttpsInbound")
    )
    error_message = "With the de-identification service: asg-aiplz-deid-pe-<env>-eus2 and nsg-pe rule 120 (ADR-048)."
  }
}

run "usage_pipeline_adds_its_subnet_zone_asg_and_rules" {
  command = plan

  variables {
    usage_pipeline_enabled = true
    subnet_functions_cidr  = "10.60.0.128/27"
  }

  assert {
    condition = (
      contains(keys(output.subnet_ids), "functions") && contains(keys(output.application_security_group_ids), "eventhub_private_endpoint") &&
      module.private_dns.zone_names["event_hubs"] == "privatelink.servicebus.windows.net" && length(module.private_dns.zone_ids) == 6 &&
      contains(module.network_hub.nsg_rule_names, "AllowApimToEventHubsPrivateEndpointInbound") &&
      contains(module.network_hub.nsg_rule_names, "AllowFunctionsToEventHubsPrivateEndpointInbound")
    )
    error_message = "With the usage pipeline (ADR-051): snet-func, the Event Hubs ASG and rules, and privatelink.servicebus.windows.net linked to the hub."
  }
}

run "usage_pipeline_off_adds_nothing" {
  command = plan

  variables {
    subnet_functions_cidr = "10.60.0.128/27"
  }

  assert {
    condition     = !contains(keys(output.subnet_ids), "functions") && !contains(keys(module.private_dns.zone_ids), "event_hubs")
    error_message = "Off (the lab's default): no snet-func and no Event Hubs zone, whatever subnet_functions_cidr says."
  }
}

run "usage_pipeline_needs_its_subnet" {
  command = plan

  variables {
    usage_pipeline_enabled = true
  }

  expect_failures = [var.subnet_functions_cidr]
}

run "prod_network_from_its_tfvars" {
  command = plan

  variables {
    environment                   = "prod"
    address_space                 = "10.60.16.0/22"
    environment_address_block     = "10.60.16.0/20"
    subnet_apim_outbound_cidr     = "10.60.16.0/26"
    subnet_private_endpoints_cidr = "10.60.16.64/26"
  }

  assert {
    condition     = module.network_hub.vnet_name == "vnet-aiplz-hub-prod-eus2" && data.azurerm_resource_group.network.name == "rg-aiplz-net-prod-eus2"
    error_message = "prod names"
  }
}

run "gateway_config_principal_is_required" {
  command = plan

  variables {
    gateway_config_principal_id = "not-a-guid"
  }

  expect_failures = [var.gateway_config_principal_id]
}

run "unknown_environment_is_rejected" {
  command = plan

  variables {
    environment = "test"
  }

  expect_failures = [var.environment]
}
