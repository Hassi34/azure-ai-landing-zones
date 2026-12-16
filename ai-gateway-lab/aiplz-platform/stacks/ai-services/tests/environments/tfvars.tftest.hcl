# Plans this stack with a committed environments/<env>/<stack>.tfvars (mocked providers). Run by `make tfvars-check`:
#   terraform test -test-directory=tests/environments -var-file=../../environments/<env>/<stack>.tfvars -var environment=<env>
# Only values that are not in the tfvars are set here (test-file variables would override the var file).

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
  name_suffix     = "abc12"
}

run "plan_with_committed_tfvars" {
  command = plan
}
