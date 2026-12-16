# Unit tests (mocked providers, plan only). Offline: make offline, then terraform init -backend=false && terraform test
# Each failing fixture under tests/fixtures/<case>/<env>/landing-zones breaks exactly one rule of
# onboarding/landing-zone.schema.json or of the cross-file rules (ADR-052).

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_private_dns_zone" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.azure-api.net"
    }
  }
}

mock_provider "azapi" {
  override_during = plan
}

override_data {
  target = data.azurerm_virtual_network.hub
  values = {
    id            = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-aiplz-hub-dev-eus2"
    name          = "vnet-aiplz-hub-dev-eus2"
    address_space = ["10.60.0.0/22"]
  }
}

override_data {
  target = data.azurerm_virtual_network.landing_zone
  values = {
    address_space = ["10.60.4.0/22"]
  }
}

override_data {
  target = data.azurerm_private_dns_zone.key_vault
  values = {
    id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-aiplz-net-dev-eus2/providers/Microsoft.Network/privateDnsZones/privatelink.vaultcore.azure.net"
  }
}

override_data {
  target = data.azurerm_private_endpoint_connection.key_vault
  values = {
    private_service_connection = [{ name = "psc-kvagentstadevfb65f", status = "Approved", private_ip_address = "10.60.4.68", request_response = "" }]
  }
}

variables {
  subscription_id           = "00000000-0000-0000-0000-000000000001"
  tenant_id                 = "00000000-0000-0000-0000-000000000002"
  environment               = "dev"
  landing_zone_file         = "tests/fixtures/valid/dev/landing-zones/sta.yaml"
  allowed_app_address_space = "10.60.0.0/20"
}

run "valid_file_attaches_the_landing_zone" {
  command = plan

  assert {
    condition     = output.offboarding == false && length(module.attachment) == 1 && output.landing_zone == "sta"
    error_message = "A valid file attaches the landing zone."
  }
  assert {
    condition     = output.names == { hub_to_landing_zone = "peer-hub-to-agent-sta", landing_zone_to_hub = "peer-agent-sta-to-hub", dns_link = "link-agent-sta" }
    error_message = "Peerings and DNS link are named after the landing zone (the workload code), never after an agent."
  }
  assert {
    condition     = data.azurerm_virtual_network.landing_zone[0].name == "vnet-agent-sta-dev-eus2" && data.azurerm_virtual_network.landing_zone[0].resource_group_name == "rg-agent-sta-dev-eus2"
    error_message = "The landing zone VNet is read from network.vnet_id."
  }
  assert {
    condition     = data.azurerm_virtual_network.hub.name == "vnet-aiplz-hub-dev-eus2" && data.azurerm_private_dns_zone.apim.name == "privatelink.azure-api.net" && data.azurerm_private_dns_zone.apim.resource_group_name == "rg-aiplz-net-dev-eus2"
    error_message = "Hub VNet and gateway DNS zone come from the naming module."
  }
  assert {
    condition     = output.data_boundary == "non-phi" && output.owner_group == "grp-agent-sta-devs" && output.vnet_id == "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2"
    error_message = "The outputs carry the workload's boundary, owner and VNet."
  }
  assert {
    condition = (
      data.azurerm_private_endpoint_connection.key_vault[0].name == "pe-kv-agent-sta-dev" &&
      data.azurerm_private_endpoint_connection.key_vault[0].resource_group_name == "rg-agent-sta-dev-eus2" &&
      data.azurerm_private_dns_zone.key_vault.name == "privatelink.vaultcore.azure.net" && data.azurerm_private_dns_zone.key_vault.resource_group_name == "rg-aiplz-net-dev-eus2" &&
      module.attachment[0].names.dns_link == "link-agent-sta"
    )
    error_message = "The landing zone's Key Vault endpoint and the hub's Key Vault zone come from the naming module (ADR-053)."
  }
}

run "a_key_vault_endpoint_without_an_ip_fails" {
  command = plan

  override_data {
    target = data.azurerm_private_endpoint_connection.key_vault
    values = { private_service_connection = [] }
  }

  expect_failures = [data.azurerm_private_endpoint_connection.key_vault]
}

run "prod_file_in_prod" {
  command = plan

  variables {
    environment               = "prod"
    landing_zone_file         = "tests/fixtures/valid/prod/landing-zones/sta.yaml"
    allowed_app_address_space = "10.60.16.0/20"
  }

  override_data {
    target = data.azurerm_virtual_network.landing_zone
    values = { address_space = ["10.60.20.0/22"] }
  }

  assert {
    condition     = length(module.attachment) == 1 && data.azurerm_virtual_network.landing_zone[0].name == "vnet-agent-sta-prod-eus2"
    error_message = "The prod file attaches the prod landing zone."
  }
}

run "phi_landing_zone" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/phi/dev/landing-zones/sta.yaml" }

  assert {
    condition     = output.data_boundary == "phi" && length(module.attachment) == 1
    error_message = "A phi landing zone is attached the same way; its boundary decides which agents may join (ADR-052)."
  }
}

# Two agents of one workload name one landing zone (tests/fixtures/two-agents/dev: landing-zones/sta.yaml,
# staff-assistant.yaml, leave-helper.yaml). The pipeline runs this root once per landing-zone file and stacks/onboarding
# once per agent file, which holds no network: one peering per direction for both agents (ADR-052).
run "two_agents_in_one_landing_zone_get_one_peering" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/two-agents/dev/landing-zones/sta.yaml" }

  assert {
    condition = (
      length(module.attachment) == 1 &&
      length(keys(output.peering_ids)) == 2 &&
      output.names.hub_to_landing_zone == "peer-hub-to-agent-sta" && output.names.landing_zone_to_hub == "peer-agent-sta-to-hub"
    )
    error_message = "One landing zone, one attachment: exactly one hub-to-landing-zone and one landing-zone-to-hub peering, whatever the number of agents."
  }
}

# ---------------------------------------------------------------------------------------------- offboarding (ADR-052)

run "detaching_a_landing_zone_without_agents_is_an_offboarding" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/detach-free/dev/landing-zones/sta.yaml" }

  # The plan removes everything, with a warning.
  expect_failures = [check.offboarding]

  assert {
    condition     = output.offboarding && length(module.attachment) == 0 && length(terraform_data.landing_zone_contract) == 0 && length(data.azurerm_virtual_network.landing_zone) == 0
    error_message = "A missing file nobody names plans the removal of the peerings and the DNS link."
  }
}

run "detaching_a_landing_zone_its_agents_still_name_is_refused" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/detach-referenced/dev/landing-zones/sta.yaml" }
  expect_failures = [var.landing_zone_file]
}

# ---------------------------------------------------------------------------------------------- the file's rules

run "rejects_wrong_env" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/wrong-env/dev/landing-zones/sta.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_a_landing_zone_field_that_is_not_the_file_name" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/name-mismatch/dev/landing-zones/hr.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_a_boundary_other_than_phi_or_non_phi" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/bad-boundary/dev/landing-zones/sta.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_unknown_keys" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/unknown-key/dev/landing-zones/sta.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_an_owner_that_is_not_a_group" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/bad-owner/dev/landing-zones/sta.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_a_vnet_in_another_subscription" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/other-subscription/dev/landing-zones/sta.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_a_vnet_another_landing_zone_file_names" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/duplicate-vnet/dev/landing-zones/sta.yaml" }
  expect_failures = [terraform_data.landing_zone_contract]
}

run "rejects_a_file_outside_a_landing_zones_folder" {
  command = plan
  variables { landing_zone_file = "tests/fixtures/two-agents/dev/staff-assistant.yaml" }
  expect_failures = [var.landing_zone_file]
}

run "rejects_a_vnet_outside_the_environment_block" {
  command = plan

  override_data {
    target = data.azurerm_virtual_network.landing_zone
    values = { address_space = ["10.60.16.0/22"] }
  }

  expect_failures = [data.azurerm_virtual_network.landing_zone]
}

run "rejects_a_vnet_overlapping_the_hub" {
  command = plan

  override_data {
    target = data.azurerm_virtual_network.landing_zone
    values = { address_space = ["10.60.2.0/23"] }
  }

  expect_failures = [data.azurerm_virtual_network.landing_zone]
}
