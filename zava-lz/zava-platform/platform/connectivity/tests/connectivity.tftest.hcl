# Plan-only tests with mocked providers: no Azure access. The AVM hub module is replaced by its outputs
# (override_module) — its internals are Microsoft's and are not re-tested here.

mock_provider "azurerm" {
  mock_data "azurerm_user_assigned_identity" {
    defaults = {
      principal_id = "44444444-4444-4444-4444-444444444444"
    }
  }

  mock_data "azurerm_policy_assignment" {
    defaults = {
      identity = [{ type = "SystemAssigned", principal_id = "77777777-7777-7777-7777-777777777777", tenant_id = "00000000-0000-0000-0000-00000000aaaa", identity_ids = [] }]
    }
  }
}

mock_provider "azapi" {}
mock_provider "modtm" {}
mock_provider "random" {}

override_module {
  target = module.hub
  outputs = {
    virtual_network_resource_ids = {
      primary = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-hub-eus2-001"
    }
    firewall_resource_ids = {
      primary = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/azureFirewalls/afw-hub-eus2-001"
    }
  }
}

variables {
  environment = "prod"
  subscription_ids = {
    platform = "00000000-0000-0000-0000-000000000001"
  }
  enable_telemetry = false
}

run "hub_layout_follows_adr_0084" {
  command = plan

  assert {
    condition = output.hub_layout.primary == {
      firewall            = "10.100.0.0/26"
      firewall_management = "10.100.0.64/26"
      bastion             = "10.100.0.128/26"
      gateway             = "10.100.0.192/27"
      dns_inbound         = "10.100.0.224/28"
      dns_outbound        = "10.100.0.240/28"
      jumpbox             = "10.100.1.0/28"
      private_endpoints   = "10.100.1.32/27"
    }
    error_message = "Hub subnet layout differs from platform ADR-0084."
  }

  assert {
    condition     = output.firewall_private_ip == "10.100.0.4" && output.dns_resolver_inbound_ip == "10.100.0.228"
    error_message = "Vending relies on the firewall at .4 and the resolver at .228."
  }

  assert {
    condition     = azurerm_resource_group.hub["primary"].name == "rg-hub-eus2-001" && azurerm_resource_group.dns.name == "rg-hub-dns-eus2-001" && length(azurerm_resource_group.hub) == 1
    error_message = "One hub (East US 2) with the names vending and the DNS policies use; Central US stays off."
  }
}

run "one_rule_collection_group_per_landing_zone" {
  command = plan

  assert {
    condition     = toset([for g in azurerm_firewall_policy_rule_collection_group.landing_zone : g.name]) == toset(["rcg-platform", "rcg-aigw", "rcg-ska", "rcg-portal"])
    error_message = "Each firewall-rules/*.yaml file becomes one rule collection group (platform ADR-0038)."
  }

  assert {
    condition     = length(distinct([for g in azurerm_firewall_policy_rule_collection_group.landing_zone : g.priority])) == 4
    error_message = "Rule collection group priorities must be unique."
  }

  assert {
    condition     = azurerm_firewall_policy_rule_collection_group.landing_zone["platform"].application_rule_collection[0].rule[0].source_addresses == tolist(["10.100.1.0/28"])
    error_message = "@jumpbox must resolve to the jumpbox subnet."
  }

  assert {
    condition     = azurerm_firewall_policy_rule_collection_group.landing_zone["aigw"].network_rule_collection[0].rule[0].source_addresses == tolist(["10.100.64.0/18", "10.100.128.0/18"])
    error_message = "@nonprod/@prod must resolve to the IP pools."
  }

  assert {
    condition     = endswith(azurerm_firewall_policy_rule_collection_group.landing_zone["platform"].firewall_policy_id, "/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/firewallPolicies/afwp-hub-eus2-001")
    error_message = "Rule groups belong to the hub firewall policy."
  }
}

run "firewall_off_removes_rules_and_alert" {
  command = plan

  variables {
    enable_firewall = false
  }

  assert {
    condition     = length(azurerm_firewall_policy_rule_collection_group.landing_zone) == 0 && length(azurerm_monitor_metric_alert.firewall_health) == 0
    error_message = "Without the firewall there is no policy to attach rules or alerts to."
  }
}

run "lab_defaults_keep_admin_path_off" {
  command = plan

  assert {
    condition     = length(azurerm_windows_virtual_machine.jumpbox) == 0 && length(random_password.jumpbox) == 0
    error_message = "Jumpbox is off by default (platform ADR-0059, ADR-0070)."
  }
}

run "jumpbox_when_switched_on" {
  command = plan

  variables {
    enable_bastion = true
    enable_jumpbox = true
    persona_group_object_ids = {
      "Platform-Owners" = "55555555-5555-5555-5555-555555555555"
    }
  }

  assert {
    condition     = azurerm_windows_virtual_machine.jumpbox[0].size == "Standard_B2s" && azurerm_windows_virtual_machine.jumpbox[0].source_image_reference[0].sku == "2022-datacenter-azure-edition-smalldisk"
    error_message = "Jumpbox is a B2s Windows Server Azure Edition VM (platform ADR-0084)."
  }

  assert {
    condition     = azurerm_windows_virtual_machine.jumpbox[0].tags["Backup"] == "Excluded" && azurerm_dev_test_global_vm_shutdown_schedule.jumpbox[0].daily_recurrence_time == "1900"
    error_message = "Jumpbox opts out of VM backup and shuts down daily."
  }

  assert {
    condition     = toset(keys(azurerm_role_assignment.jumpbox_admin_login)) == toset(["Platform-Owners"])
    error_message = "Entra sign-in only for persona groups with known object IDs."
  }

  assert {
    condition     = azurerm_network_interface.jumpbox[0].ip_configuration[0].subnet_id == "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-hub-eus2-001/subnets/snet-hub-jumpbox"
    error_message = "Jumpbox NIC belongs in the jumpbox subnet."
  }
}

run "avnm_pools_and_scope" {
  command = plan

  assert {
    condition     = toset(azurerm_network_manager.hub.scope[0].management_group_ids) == toset(["/providers/Microsoft.Management/managementGroups/zava", "/providers/Microsoft.Management/managementGroups/zava-canary"])
    error_message = "AVNM serves the production and canary trees (platform ADR-0067, ADR-0202)."
  }

  assert {
    condition = { for k, p in azurerm_network_manager_ipam_pool.child : p.name => p.address_prefixes[0] } == {
      "ipam-platform-eus2" = "10.100.0.0/20"
      "ipam-nonprod-eus2"  = "10.100.64.0/18"
      "ipam-prod-eus2"     = "10.100.128.0/18"
    }
    error_message = "IP pools differ from platform ADR-0067 or from the names vending looks up."
  }

  assert {
    condition     = azurerm_network_manager.hub.name == "vnm-hub-eus2-001" && azurerm_network_manager_ipam_pool_static_cidr.platform["devops"].address_prefixes == tolist(["10.100.4.0/22"])
    error_message = "DevOps spoke must be reserved in the platform pool (platform ADR-0096)."
  }
}

run "rights_for_vending_and_dns_policies" {
  command = plan

  assert {
    condition     = toset(keys(azurerm_role_assignment.vending_ipam_pool_user)) == toset(["prod/nonprod", "prod/prod", "canary/nonprod"])
    error_message = "Vending prod uses both pools, canary only non-prod."
  }

  assert {
    condition     = length(azurerm_role_assignment.vending_hub_peering) == 2 && azurerm_role_assignment.vending_hub_peering["prod"].scope == output.hub_virtual_network_ids.primary
    error_message = "Vending identities get peering rights on the hub VNet only (platform ADR-0103)."
  }

  assert {
    condition     = length(azurerm_role_assignment.dns_policy_zone_contributor) == 8 && alltrue([for a in azurerm_role_assignment.dns_policy_zone_contributor : a.role_definition_name == "Private DNS Zone Contributor"])
    error_message = "Every DNS policy assignment (both trees) may write into the central zones."
  }
}

run "hub_ampls" {
  command = plan

  assert {
    condition     = azurerm_monitor_private_link_scope.hub.name == "ampls-hub-eus2-001" && azurerm_monitor_private_link_scope.hub.ingestion_access_mode == "Open" && azurerm_monitor_private_link_scope.hub.query_access_mode == "Open"
    error_message = "AMPLS starts Open/Open with the name landing zones look up (platform ADR-0071)."
  }

  assert {
    condition     = endswith(azurerm_monitor_private_link_scoped_service.central_workspace.linked_resource_id, "/resourceGroups/rg-mgmt-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-mgmt-eus2-001")
    error_message = "The central workspace joins the hub AMPLS."
  }
}

run "central_us_designed_but_off" {
  command = plan

  variables {
    hubs = {
      primary   = { enabled = true, location = "eastus2", address_space = "10.100.0.0/22", region_address_space = "10.100.0.0/16" }
      secondary = { enabled = true, location = "centralus", address_space = "10.101.0.0/22", region_address_space = "10.101.0.0/16" }
    }
  }

  override_module {
    target = module.hub
    outputs = {
      virtual_network_resource_ids = {
        primary   = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-hub-eus2-001"
        secondary = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-hub-cus-001/providers/Microsoft.Network/virtualNetworks/vnet-hub-cus-001"
      }
      firewall_resource_ids = {
        primary = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/azureFirewalls/afw-hub-eus2-001"
      }
    }
  }

  assert {
    condition     = azurerm_resource_group.hub["secondary"].name == "rg-hub-cus-001" && output.hub_layout.secondary.firewall == "10.101.0.0/26"
    error_message = "Switching Central US on adds a second hub with the same layout (platform ADR-0022)."
  }
}

run "canary_is_not_deployed" {
  command = plan

  variables {
    environment = "canary"
  }

  expect_failures = [var.environment]
}

run "vending_may_grant_ampls_access_only" {
  command = plan

  assert {
    condition     = toset(keys(azurerm_role_assignment.vending_ampls_delegation)) == toset(["prod", "canary"])
    error_message = "Each vending apply identity gets the AMPLS delegation (platform ADR-0123)."
  }

  assert {
    condition = alltrue([
      for a in azurerm_role_assignment.vending_ampls_delegation :
      strcontains(a.condition, module.names["primary"].custom_roles.ampls_scoped_resource_contributor.guid) &&
      strcontains(a.condition, "acdd72a7-3385-48ef-bd42-f606fba81ae7") && a.condition_version == "2.0"
    ])
    error_message = "The delegation is limited to the AMPLS scoped-resource role and Reader."
  }

  assert {
    condition     = !contains(azurerm_role_definition.ampls_scoped_resource_contributor.permissions[0].actions, "Microsoft.Insights/privateLinkScopes/*")
    error_message = "Landing zones may change scoped resources only, never the scope."
  }
}

run "network_rule_destinations_resolve_aliases" {
  command = plan

  assert {
    condition     = azurerm_firewall_policy_rule_collection_group.landing_zone["ska"].network_rule_collection[0].rule[0].destination_addresses == tolist(["10.100.64.0/18", "10.100.128.0/18"])
    error_message = "@nonprod / @prod in a network rule's destinations resolve to the IP pools."
  }

  assert {
    condition     = azurerm_firewall_policy_rule_collection_group.landing_zone["portal"].network_rule_collection[0].rule[0].destination_addresses == tolist(["10.100.64.0/18"])
    error_message = "The portal's gateway-dev rule targets the non-prod pool until narrowed."
  }
}
