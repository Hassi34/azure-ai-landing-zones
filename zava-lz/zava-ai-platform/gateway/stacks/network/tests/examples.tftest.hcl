# Plans the stack with the committed values of zava-ai-gateway-config (scripts/ci/check-config.sh):
#   terraform test -filter=tests/examples.tftest.hcl -var-file=<env>/common.tfvars -var-file=<env>/<stack>.tfvars -var=subscription_id=<guid>
# Mocked providers: it checks types and validations, not Azure.

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_resource_group" {
    defaults = {
      id   = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-dev"
      name = "rg-aigw-dev"
    }
  }
  mock_data "azurerm_virtual_network" {
    defaults = {
      id            = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-network-dev-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-aigw-dev-eus2-001"
      address_space = ["10.100.64.0/22"]
    }
  }
  mock_data "azurerm_route_table" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-network-dev-eus2-001/providers/Microsoft.Network/routeTables/rt-aigw-dev-eus2-001"
      route = [{
        name                   = "default-to-hub-firewall"
        address_prefix         = "0.0.0.0/0"
        next_hop_type          = "VirtualAppliance"
        next_hop_in_ip_address = "10.100.0.4"
      }]
    }
  }
}
mock_provider "azapi" {
  override_during = plan
}
mock_provider "modtm" {
  override_during = plan
}
mock_provider "random" {
  override_during = plan
}

run "example" {
  command = plan
}
