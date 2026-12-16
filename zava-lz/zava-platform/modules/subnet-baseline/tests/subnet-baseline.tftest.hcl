# Mocked providers: no Azure access. `apply` runs against the mocks only, so computed values are known.

mock_provider "azapi" {
  # Child resources are created under parent IDs, so mocked IDs must look like resource IDs.
  mock_resource "azapi_resource" {
    defaults = {
      id = "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-mock/providers/Microsoft.Network/networkSecurityGroups/nsg-mock"
    }
  }
}
mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

variables {
  name               = "snet-aigw-dev-eus2-001-apim"
  virtual_network_id = "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-aigw-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-aigw-dev-eus2-001"
  address_prefix     = "10.100.64.0/24"
  location           = "eastus2"
  route_table_id     = "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-aigw-network-dev-eus2-001/providers/Microsoft.Network/routeTables/rt-aigw-dev-eus2-001"
  enable_telemetry   = false
}

run "subnet_with_nsg_and_vended_route_table" {
  command = apply

  assert {
    condition     = output.network_security_group_name == "nsg-aigw-dev-eus2-001-apim"
    error_message = "NSG name must mirror the subnet name: ${output.network_security_group_name}"
  }

  assert {
    condition     = output.network_security_group_resource_group_id == "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-aigw-network-dev-eus2-001"
    error_message = "NSG defaults to the VNet's resource group."
  }

  assert {
    condition     = module.subnet.resource.parent_id == var.virtual_network_id && module.subnet.resource.body.properties.addressPrefix == "10.100.64.0/24"
    error_message = "Subnet must be created in the given VNet with the given range."
  }

  assert {
    condition     = module.subnet.resource.body.properties.networkSecurityGroup.id == output.network_security_group_id
    error_message = "Subnet must be associated with its NSG."
  }

  assert {
    condition     = module.subnet.resource.body.properties.routeTable.id == var.route_table_id
    error_message = "Subnet must be associated with the vended route table."
  }

  assert {
    condition     = module.subnet.resource.body.properties.defaultOutboundAccess == false
    error_message = "Default outbound access must be off; egress goes through the hub firewall."
  }

  assert {
    condition     = module.subnet.resource.body.properties.privateEndpointNetworkPolicies == "Enabled"
    error_message = "NSG and route table must apply to private endpoints by default."
  }
}

run "delegated_subnet_with_own_nsg_group_and_rules" {
  command = apply

  variables {
    name           = "snet-portal-dev-eus2-001-aca"
    address_prefix = "10.100.68.0/24"
    route_table_id = null
    delegation     = "Microsoft.App/environments"
    network_security_group = {
      name              = "nsg-portal-aca-dev"
      resource_group_id = "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-portal-dev-eus2-001"
      security_rules = {
        https = {
          name                       = "allow-https-inbound"
          priority                   = 100
          direction                  = "Inbound"
          access                     = "Allow"
          protocol                   = "Tcp"
          source_address_prefix      = "AzureFrontDoor.Backend"
          source_port_range          = "*"
          destination_address_prefix = "*"
          destination_port_range     = "443"
        }
      }
    }
  }

  assert {
    condition     = output.network_security_group_name == "nsg-portal-aca-dev" && output.network_security_group_resource_group_id == "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-portal-dev-eus2-001"
    error_message = "Explicit NSG name and resource group must be used."
  }

  assert {
    condition     = module.subnet.resource.body.properties.delegations[0].properties.serviceName == "Microsoft.App/environments"
    error_message = "Delegation must be set."
  }

  assert {
    condition     = module.subnet.resource.body.properties.routeTable == null && output.route_table_id == null
    error_message = "No route table association when none is given."
  }
}

run "nsg_name_for_names_without_snet_prefix" {
  command = plan

  variables {
    name = "pe"
  }

  assert {
    condition     = output.network_security_group_name == "nsg-pe"
    error_message = "NSG name must be nsg-<name> when the subnet name has no snet- prefix."
  }
}

run "rejects_non_cidr_prefix" {
  command = plan

  variables {
    address_prefix = "10.100.64.0"
  }

  expect_failures = [var.address_prefix]
}

run "rejects_bad_rule_priority" {
  command = plan

  variables {
    network_security_group = {
      security_rules = {
        bad = {
          name      = "bad"
          priority  = 50
          direction = "Inbound"
          access    = "Allow"
          protocol  = "*"
        }
      }
    }
  }

  expect_failures = [var.network_security_group]
}

run "rejects_wrong_route_table_id" {
  command = plan

  variables {
    route_table_id = "/subscriptions/x/resourceGroups/y/providers/Microsoft.Network/virtualNetworks/z"
  }

  expect_failures = [var.route_table_id]
}
