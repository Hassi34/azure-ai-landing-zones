# modules/private-dns: zones and links.
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

variables {
  resource_group_name = "rg-aiplz-net-dev-eus2"
  zones = {
    apim_gateway       = "privatelink.azure-api.net"
    cognitive_services = "privatelink.cognitiveservices.azure.com"
    openai             = "privatelink.openai.azure.com"
    ai_services        = "privatelink.services.ai.azure.com"
    key_vault          = "privatelink.vaultcore.azure.net"
  }
  virtual_network_links = {
    hub = {
      name               = "link-vnet-aiplz-hub-dev"
      virtual_network_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2"
    }
  }
}

run "hub_is_linked_to_every_zone" {
  command = plan

  assert {
    condition     = length(azurerm_private_dns_zone.this) == 5 && length(azurerm_private_dns_zone_virtual_network_link.this) == 5
    error_message = "Five zones, each linked to the hub."
  }

  assert {
    condition     = alltrue([for l in azurerm_private_dns_zone_virtual_network_link.this : l.name == "link-vnet-aiplz-hub-dev" && !l.registration_enabled])
    error_message = "Links carry the hub link name and never register records."
  }
}

run "a_link_can_be_limited_to_some_zones" {
  command = plan

  variables {
    virtual_network_links = {
      app = {
        name               = "link-vnet-agent-sta-dev"
        virtual_network_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
        zone_keys          = ["apim_gateway"]
      }
    }
  }

  assert {
    condition     = keys(azurerm_private_dns_zone_virtual_network_link.this) == ["apim_gateway/app"]
    error_message = "An app VNet sees only the gateway zone (T8: it cannot resolve Foundry privately)."
  }
}

run "unknown_zone_key_is_rejected" {
  command = plan

  variables {
    virtual_network_links = {
      app = {
        name               = "link-x"
        virtual_network_id = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg/providers/Microsoft.Network/virtualNetworks/vnet"
        zone_keys          = ["blob"]
      }
    }
  }

  expect_failures = [var.virtual_network_links]
}
