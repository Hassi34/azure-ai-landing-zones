# Plan-only tests with a mocked provider.

mock_provider "azurerm" {}

variables {
  name                           = "pep-test-eus2-001"
  location                       = "eastus2"
  resource_group_name            = "rg-test-eus2-001"
  subnet_id                      = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-test-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-test-eus2-001/subnets/snet-pep"
  private_connection_resource_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-test-eus2-001/providers/Microsoft.KeyVault/vaults/kv-test"
  subresource_names              = ["vault"]
}

run "dns_from_policy_by_default" {
  command = plan

  assert {
    condition     = length(azurerm_private_endpoint.policy_dns) == 1 && length(azurerm_private_endpoint.managed_dns) == 0
    error_message = "Without zone IDs the endpoint must leave DNS to Azure Policy."
  }

  assert {
    condition     = azurerm_private_endpoint.policy_dns[0].custom_network_interface_name == "pep-test-eus2-001-nic"
    error_message = "NIC name should default to <name>-nic."
  }
}

run "zone_group_when_zones_are_given" {
  command = plan

  variables {
    private_dns_zone_ids = ["/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-hub-dns-eus2-001/providers/Microsoft.Network/privateDnsZones/privatelink.vaultcore.azure.net"]
  }

  assert {
    condition     = length(azurerm_private_endpoint.managed_dns) == 1 && length(azurerm_private_endpoint.policy_dns) == 0
    error_message = "With zone IDs the endpoint must manage its zone group."
  }

  assert {
    condition     = azurerm_private_endpoint.managed_dns[0].private_dns_zone_group[0].name == "deployedByPolicy"
    error_message = "Zone group should use the ALZ policy name so policy and Terraform never create two groups."
  }
}

run "requires_a_subresource" {
  command = plan

  variables {
    subresource_names = []
  }

  expect_failures = [var.subresource_names]
}
