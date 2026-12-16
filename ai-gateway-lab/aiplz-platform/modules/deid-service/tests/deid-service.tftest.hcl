# modules/deid-service: the optional de-identification service (ADR-048), private only (mocked, plan only).
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan

  # Resource IDs the provider parses when a mocked apply wires the endpoint to its zone and ASG.
  mock_resource "azurerm_private_dns_zone" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.deid.example" }
  }
  mock_resource "azurerm_private_dns_zone_virtual_network_link" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.deid.example/virtualNetworkLinks/link-vnet-aiplz-hub-dev" }
  }
}

mock_provider "azapi" {
  override_during = plan
}

# The service's own answer (Private Links - List By Deid Service). The values are stand-ins: the real group ID and
# zone are read from the deployed service.
override_data {
  target          = data.azapi_resource_list.private_link_resources
  override_during = plan
  values = {
    output = {
      value = [{ properties = { groupId = "deid-group", requiredZoneNames = ["privatelink.deid.example"] } }]
    }
  }
}

override_resource {
  target          = azapi_resource.this
  override_during = plan
  values = {
    id     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.HealthDataAIServices/deidServices/deid-aiplz-dev-eus2"
    output = { properties = { serviceUrl = "https://abcdefghijk.api.eastus2.deid.azure.com" } }
  }
}

variables {
  name                = "deid-aiplz-dev-eus2"
  resource_group_name = "rg-aiplz-ai-dev-eus2"
  resource_group_id   = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2"
  location            = "eastus2"
  private_endpoint = {
    name                          = "pe-deid-aiplz-dev"
    subnet_id                     = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2/subnets/snet-pe"
    application_security_group_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/applicationSecurityGroups/asg-aiplz-deid-pe-dev-eus2"
  }
  private_dns_zone_resource_group_name = "rg-aiplz-net-dev-eus2"
  hub_virtual_network_id               = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2"
  hub_dns_link_name                    = "link-vnet-aiplz-hub-dev"
}

run "private_only_service" {
  command = plan

  assert {
    condition     = azapi_resource.this.type == "Microsoft.HealthDataAIServices/deidServices@2024-09-20" && azapi_resource.this.body.properties.publicNetworkAccess == "Disabled"
    error_message = "The service uses the GA control-plane API and refuses public network access."
  }
  assert {
    condition     = output.service_url == "https://abcdefghijk.api.eastus2.deid.azure.com"
    error_message = "The service URL is the service's own properties.serviceUrl (a generated host, not the name)."
  }
}

# apply (mocked): the list is read after the service exists, as on the first real apply. The endpoint's planned values
# are kept as configured (a mocked provider would invent its computed connection state twice).
run "private_endpoint_and_zone_follow_the_service" {
  command = apply

  override_resource {
    target = azurerm_private_endpoint.this
    values = { id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2/providers/Microsoft.Network/privateEndpoints/pe-deid-aiplz-dev" }
  }

  assert {
    condition = (
      azurerm_private_endpoint.this.private_service_connection[0].subresource_names == tolist(["deid-group"]) &&
      azurerm_private_dns_zone.this.name == "privatelink.deid.example" &&
      azurerm_private_dns_zone.this.resource_group_name == "rg-aiplz-net-dev-eus2"
    )
    error_message = "Group ID and zone come from the service's privateLinkResources; the zone sits with the other zones."
  }
  assert {
    condition = (
      azurerm_private_dns_zone_virtual_network_link.hub.virtual_network_id == var.hub_virtual_network_id &&
      azurerm_private_dns_zone_virtual_network_link.hub.registration_enabled == false &&
      azurerm_private_endpoint.this.name == "pe-deid-aiplz-dev"
    )
    error_message = "The zone is linked to the hub only; the private endpoint follows the naming contract."
  }
  assert {
    condition     = azurerm_private_endpoint_application_security_group_association.this.application_security_group_id == var.private_endpoint.application_security_group_id
    error_message = "The private endpoint joins the ASG of nsg-pe rule 120 (only snet-apim-out reaches it)."
  }
}

run "rejects_a_name_azure_refuses" {
  command = plan

  variables {
    name = "deid-aiplz-dev-eus2-too-long-name"
  }

  expect_failures = [var.name]
}
