# Unit tests (mocked provider, plan only): terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

variables {
  landing_zone = "sta"
  hub_virtual_network = {
    id                  = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2"
    name                = "vnet-aiplz-hub-dev-eus2"
    resource_group_name = "rg-aiplz-net-dev-eus2"
    address_space       = ["10.60.0.0/22"]
  }
  landing_zone_virtual_network = {
    id            = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
    address_space = ["10.60.4.0/22"]
  }
  private_dns_zone_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.azure-api.net"
  key_vault = {
    name                = "kvagentstadevfb65f"
    private_ip_address  = "10.60.4.68"
    private_dns_zone_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.vaultcore.azure.net"
  }
}

run "peerings_both_ways_and_dns_link" {
  command = plan

  assert {
    condition = (
      azurerm_virtual_network_peering.hub_to_landing_zone.virtual_network_name == "vnet-aiplz-hub-dev-eus2" &&
      azurerm_virtual_network_peering.hub_to_landing_zone.resource_group_name == "rg-aiplz-net-dev-eus2" &&
      azurerm_virtual_network_peering.hub_to_landing_zone.remote_virtual_network_id == var.landing_zone_virtual_network.id
    )
    error_message = "The hub side of the peering lives on the hub VNet and points at the landing zone VNet."
  }
  assert {
    condition = (
      azurerm_virtual_network_peering.landing_zone_to_hub.virtual_network_name == "vnet-agent-sta-dev-eus2" &&
      azurerm_virtual_network_peering.landing_zone_to_hub.resource_group_name == "rg-agent-sta-dev-eus2" &&
      azurerm_virtual_network_peering.landing_zone_to_hub.remote_virtual_network_id == var.hub_virtual_network.id
    )
    error_message = "The landing zone side of the peering lives on its VNet (name and resource group read from its ID)."
  }
  assert {
    condition = alltrue([
      for p in [azurerm_virtual_network_peering.hub_to_landing_zone, azurerm_virtual_network_peering.landing_zone_to_hub] :
      p.allow_virtual_network_access && !p.allow_forwarded_traffic && !p.allow_gateway_transit && !p.use_remote_gateways
    ])
    error_message = "Peerings allow VNet access only: no forwarded traffic, no gateway transit (landing zones never see each other)."
  }
  assert {
    condition     = azurerm_private_dns_zone_virtual_network_link.landing_zone.virtual_network_id == var.landing_zone_virtual_network.id && azurerm_private_dns_zone_virtual_network_link.landing_zone.registration_enabled == false
    error_message = "The landing zone VNet is linked to privatelink.azure-api.net, without auto-registration."
  }
  assert {
    condition     = output.names == { hub_to_landing_zone = "peer-hub-to-agent-sta", landing_zone_to_hub = "peer-agent-sta-to-hub", dns_link = "link-agent-sta" }
    error_message = "Names follow the landing zone's workload code, never an agent's name (ADR-052)."
  }
}

run "address_space_changes_resync_the_peering" {
  command = plan

  assert {
    condition = (
      azurerm_virtual_network_peering.hub_to_landing_zone.triggers["remote_address_space"] == "10.60.4.0/22" &&
      azurerm_virtual_network_peering.landing_zone_to_hub.triggers["remote_address_space"] == "10.60.0.0/22"
    )
    error_message = "Each side re-syncs when the other VNet's address space changes."
  }
}

run "rejects_a_landing_zone_that_is_not_a_workload_code" {
  command = plan
  variables { landing_zone = "staff-assistant" }
  expect_failures = [var.landing_zone]
}

run "rejects_a_vnet_id_that_is_not_a_vnet" {
  command = plan
  variables {
    landing_zone_virtual_network = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/networkSecurityGroups/nsg"
    }
  }
  expect_failures = [var.landing_zone_virtual_network]
}

# ADR-053: the landing zone's Key Vault has a private endpoint without a DNS zone group (the zone is the hub's).
run "key_vault_resolves_to_its_private_endpoint" {
  command = plan

  assert {
    condition = (
      azurerm_private_dns_zone_virtual_network_link.key_vault.private_dns_zone_id == var.key_vault.private_dns_zone_id &&
      azurerm_private_dns_zone_virtual_network_link.key_vault.virtual_network_id == var.landing_zone_virtual_network.id &&
      azurerm_private_dns_zone_virtual_network_link.key_vault.name == "link-agent-sta" &&
      azurerm_private_dns_zone_virtual_network_link.key_vault.registration_enabled == false
    )
    error_message = "The landing zone VNet is linked to the hub's privatelink.vaultcore.azure.net zone, without auto-registration."
  }
  assert {
    condition = (
      azurerm_private_dns_a_record.key_vault.name == "kvagentstadevfb65f" &&
      azurerm_private_dns_a_record.key_vault.private_dns_zone_id == var.key_vault.private_dns_zone_id &&
      one(azurerm_private_dns_a_record.key_vault.records) == "10.60.4.68" &&
      azurerm_private_dns_a_record.key_vault.ttl == 10
    )
    error_message = "The vault's record in the hub zone points at its private endpoint, as a DNS zone group would write it."
  }
}

run "rejects_another_key_vault_zone" {
  command = plan
  variables {
    key_vault = {
      name                = "kvagentstadevfb65f"
      private_ip_address  = "10.60.4.68"
      private_dns_zone_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.azure-api.net"
    }
  }
  expect_failures = [var.key_vault]
}

run "rejects_a_key_vault_ip_that_is_not_an_address" {
  command = plan
  variables {
    key_vault = {
      name                = "kvagentstadevfb65f"
      private_ip_address  = "10.60.4.0/27"
      private_dns_zone_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.vaultcore.azure.net"
    }
  }
  expect_failures = [var.key_vault]
}

run "rejects_another_dns_zone" {
  command = plan
  variables {
    private_dns_zone_id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.openai.azure.com"
  }
  expect_failures = [var.private_dns_zone_id]
}
