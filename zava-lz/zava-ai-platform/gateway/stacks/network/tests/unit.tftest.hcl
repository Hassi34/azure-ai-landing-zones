# Unit tests (mocked providers, plan only):
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan

  mock_data "azurerm_resource_group" {
    defaults = {
      id   = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aigw-dev-eus2-001"
      name = "rg-aigw-dev-eus2-001"
    }
  }
  # The spoke and route table subscription vending created (Zava, ai-platform ADR-0101).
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

variables {
  workload        = "aigw"
  environment     = "dev"
  location        = "eastus2"
  subscription_id = "00000000-0000-0000-0000-000000000002"
}

run "greenfield_default_carve" {
  command = plan

  assert {
    condition = local.prefixes == {
      agent     = "10.170.0.0/24"
      ase       = "10.170.1.0/24"
      apim      = "10.170.2.0/24"
      pe        = "10.170.3.0/26"
      logic_app = "10.170.3.64/26"
      cicd      = "10.170.3.128/27"
    }
    error_message = "The default carve of a /22 must not overlap and must give the ASE a /24."
  }
  assert {
    condition     = sort(keys(module.networking.subnet_nsg_names)) == tolist(["agent", "ase", "cicd", "pe"])
    error_message = "Defaults: pe, agent, ase and cicd subnets (no APIM subnet for vnet_mode none, no Logic App subnet), each with an NSG."
  }
  assert {
    condition     = length(module.private_dns) == 1 && length(module.private_dns[0].zone_ids) == 13
    error_message = "Greenfield creates all 13 private DNS zones."
  }
}

run "greenfield_logic_app_zone_on_request" {
  command = plan

  variables {
    private_dns = { logic_app_zone = true }
  }

  assert {
    condition     = length(module.private_dns[0].zone_ids) == 14 && contains(keys(module.private_dns[0].zone_ids), "logic_app")
    error_message = "private_dns.logic_app_zone adds privatelink.azurewebsites.net (14 zones); it isn't created by default."
  }
}

run "greenfield_azure_monitor_zones_on_request" {
  command = plan

  variables {
    private_dns = { link_monitor_zone = true }
  }

  assert {
    condition     = length(module.private_dns[0].zone_ids) == 16 && alltrue([for k in ["monitor_oms", "monitor_ods", "monitor_agentsvc"] : contains(keys(module.private_dns[0].zone_ids), k)])
    error_message = "private_dns.link_monitor_zone adds the oms, ods and agentsvc zones of an Azure Monitor Private Link Scope (16 zones)."
  }
}

run "greenfield_apim_internal_and_ws_logic_app" {
  command = plan

  variables {
    apim_vnet_mode  = "internal"
    subnets_enabled = { logic_app = true, ase = false, cicd = false }
  }

  assert {
    condition     = sort(keys(module.networking.subnet_nsg_names)) == tolist(["agent", "apim", "logic_app", "pe"])
    error_message = "vnet_mode internal adds the APIM subnet; Workflow Standard adds the Logic App subnet."
  }
}

run "alz_spoke_upstream_route_tables" {
  command = plan

  variables {
    network_mode = "alz_spoke"
    alz_spoke = {
      vended_vnet_id         = "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-vended/providers/Microsoft.Network/virtualNetworks/vnet-spoke"
      hub_firewall_ip        = "10.0.0.4"
      use_vended_route_table = false
    }
  }

  assert {
    condition     = length(module.private_dns) == 0 && output.private_dns_zone_ids == {}
    error_message = "alz_spoke: the hub owns the private DNS zones."
  }
  assert {
    condition     = length(module.networking.spoke_routes) == 4 && alltrue([for k, ip in module.networking.spoke_routes : ip == "10.0.0.4"])
    error_message = "use_vended_route_table = false: every subnet gets its own route table to the hub firewall (upstream)."
  }
  assert {
    condition     = output.platform_network.dns_zone_groups_managed_by_policy
    error_message = "alz_spoke: platform leaves PE DNS zone groups to Azure Policy by default."
  }
}

# Zava: the vended spoke, its address space and its route table are found by name.
run "alz_spoke_finds_the_vended_spoke_by_name" {
  command = plan

  variables {
    network_mode    = "alz_spoke"
    apim_vnet_mode  = "internal"
    subnets_enabled = { logic_app = true, agent = false, ase = false, cicd = false }
  }

  assert {
    condition     = data.azurerm_virtual_network.vended[0].name == "vnet-aigw-dev-eus2-001" && data.azurerm_virtual_network.vended[0].resource_group_name == "rg-aigw-network-dev-eus2-001" && data.azurerm_route_table.vended[0].name == "rt-aigw-dev-eus2-001"
    error_message = "The spoke VNet and route table are looked up by their deterministic names in the spoke resource group."
  }
  assert {
    condition     = local.prefixes.apim == "10.100.66.0/24" && local.prefixes.pe == "10.100.67.0/26" && local.prefixes.logic_app == "10.100.67.64/26" && local.prefixes.ase == "10.100.65.0/24"
    error_message = "The subnets are carved from the vended /22 (platform ADR-0082 sizes)."
  }
  assert {
    condition     = sort(keys(module.networking.subnet_nsg_names)) == tolist(["apim", "logic_app", "pe"]) && module.networking.subnet_nsg_names["apim"] == "nsg-aigw-dev-eus2-001-apim"
    error_message = "APIM, private endpoint and Logic App subnets, each with an NSG named after it."
  }
  assert {
    condition     = keys(module.networking.spoke_routes) == ["apim"] && module.networking.spoke_routes["apim"] == "10.100.0.4"
    error_message = "Only the classic APIM subnet gets its own route table, with the vended default route's next hop."
  }
  assert {
    condition     = module.networking.subnet_route_table_ids["pe"] == data.azurerm_route_table.vended[0].id && module.networking.subnet_route_table_ids["logic_app"] == data.azurerm_route_table.vended[0].id
    error_message = "The other subnets use the vended route table."
  }
  assert {
    condition     = module.networking.own_route_tables["apim"].name == "rt-aigw-dev-eus2-001-apim" && module.networking.own_route_tables["apim"].routes == { "0.0.0.0/0" = "VirtualAppliance", ApiManagement = "Internet" }
    error_message = "The APIM route table keeps the ApiManagement -> Internet route (ai-platform ADR-0004)."
  }
}

run "alz_spoke_v2_integration_uses_only_the_vended_route_table" {
  command = plan

  variables {
    network_mode    = "alz_spoke"
    apim_vnet_mode  = "integration"
    subnets_enabled = { logic_app = true, agent = false, ase = false, cicd = false }
  }

  assert {
    condition     = length(module.networking.spoke_routes) == 0 && alltrue([for k, id in module.networking.subnet_route_table_ids : id == data.azurerm_route_table.vended[0].id])
    error_message = "StandardV2 integration: every subnet, APIM included, uses the vended route table."
  }
}

run "byo_does_not_run" {
  command = plan

  variables {
    network_mode = "byo"
  }

  expect_failures = [data.azurerm_resource_group.workload]
}

run "address_space_too_small" {
  command = plan

  variables {
    address_space = "10.170.0.0/24"
  }

  expect_failures = [var.address_space]
}

# --- tags (healthcare tag set, platform ADR-0021) ------------------------------

run "healthcare_tags" {
  command = plan

  assert {
    condition = local.tags == {
      Owner              = "AI-Platform-Ops"
      CostCenter         = "ai-platform"
      Environment        = "dev"
      Application        = "ai-gateway"
      DataClassification = "PHI"
      Criticality        = "Tier2"
      ComplianceScope    = "HIPAA"
      ManagedBy          = "zava-ai-platform/gateway/stacks/network"
    }
    error_message = "Every resource gets the mandatory healthcare tag set; dev is Tier2."
  }
}

run "extra_tags_never_override_the_mandatory_set" {
  command = plan
  variables {
    environment = "prod"
    tags        = { environment = "Dev", Purpose = "lab" }
  }

  assert {
    condition     = local.tags["Environment"] == "prod" && local.tags["Criticality"] == "Tier1" && local.tags["Purpose"] == "lab" && !contains(keys(local.tags), "environment")
    error_message = "An extra tag repeating a mandatory one (any case) is dropped; prod is Tier1."
  }
}

run "case_only_duplicate_tags_are_rejected" {
  command = plan
  variables {
    tags = { Environment = "a", environment = "b" }
  }

  expect_failures = [var.tags]
}
