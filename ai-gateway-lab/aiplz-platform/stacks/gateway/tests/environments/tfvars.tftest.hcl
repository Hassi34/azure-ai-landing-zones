# Plans this stack with a committed environments/<env>/<stack>.tfvars (mocked providers). Run by `make tfvars-check`:
#   terraform test -test-directory=tests/environments -var-file=../../environments/<env>/<stack>.tfvars -var environment=<env>
# Only values that are not in the tfvars are set here (test-file variables would override the var file).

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
  name_suffix                 = "abc12"
  gateway_config_principal_id = "00000000-0000-0000-0000-00000000000a"
}

run "plan_with_committed_tfvars" {
  command = plan
}
