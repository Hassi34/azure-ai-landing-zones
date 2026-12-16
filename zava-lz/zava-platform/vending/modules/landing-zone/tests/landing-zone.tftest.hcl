# Mocked providers: no Azure or Azure DevOps access. `apply` runs against the mocks only.

mock_provider "azapi" {
  mock_resource "azapi_resource" {
    defaults = {
      id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-mock"
      output = {
        properties = {
          principalId = "99999999-9999-4999-8999-999999999999"
          clientId    = "88888888-8888-4888-8888-888888888888"
          tenantId    = "00000000-0000-4000-8000-00000000aaaa"
        }
      }
    }
  }

  # sub-vending checks whether the subscription exists and where it sits; the AVM interfaces module lists
  # role definitions (unused here: role IDs are given).
  mock_data "azapi_resource_list" {
    defaults = {
      output = {
        results = []
        value = [{
          id             = "/providers/Microsoft.Management/managementGroups/zava-ai-platform/subscriptions/11111111-1111-4111-8111-111111111111"
          subscriptionId = "11111111-1111-4111-8111-111111111111"
        }]
      }
    }
  }
}

mock_provider "azuredevops" {
  mock_resource "azuredevops_serviceendpoint_azurerm" {
    defaults = {
      id                                   = "77777777-7777-4777-8777-777777777777"
      workload_identity_federation_issuer  = "https://vstoken.dev.azure.com/66666666-6666-4666-8666-666666666666"
      workload_identity_federation_subject = "sc://zava-test/zava/sc-mock"
    }
  }
}

mock_provider "modtm" {}
mock_provider "random" {}

mock_provider "time" {
  mock_resource "time_static" {
    defaults = {
      rfc3339 = "2026-11-15T10:20:30Z"
    }
  }
}

# The AVM submodules validate the shape of parent IDs, so nested resources get realistic mocked IDs. Targets
# need module instance keys; keys that a run doesn't create are ignored.

override_resource {
  target = module.subscription.module.resourcegroup["state"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-state" }
}

override_resource {
  target = module.subscription.module.resourcegroup["network_watcher"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-network_watcher" }
}

override_resource {
  target = module.subscription.module.resourcegroup["workload-dev"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-workload-dev" }
}

override_resource {
  target = module.subscription.module.resourcegroup["workload-prod"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-workload-prod" }
}

override_resource {
  target = module.subscription.module.resourcegroup["workload-canary"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-workload-canary" }
}

override_resource {
  target = module.subscription.module.resourcegroup["network-dev"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-network-dev" }
}

override_resource {
  target = module.subscription.module.resourcegroup["network-prod"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-network-prod" }
}

override_resource {
  target = module.subscription.module.resourcegroup["network-canary"].azapi_resource.rg
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock-network-canary" }
}

override_resource {
  target = module.subscription.module.routetable["dev"].azapi_resource.this
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Network/routeTables/rt-mock-dev" }
}

override_resource {
  target = module.subscription.module.virtualnetwork[0].module.virtual_networks["dev"].azapi_resource.vnet
  values = {
    id     = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Network/virtualNetworks/vnet-mock-dev"
    output = { properties = { addressSpace = { addressPrefixes = ["10.100.64.0/22"] } } }
  }
}

override_resource {
  target = module.subscription.module.routetable["prod"].azapi_resource.this
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Network/routeTables/rt-mock-prod" }
}

override_resource {
  target = module.subscription.module.virtualnetwork[0].module.virtual_networks["prod"].azapi_resource.vnet
  values = {
    id     = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Network/virtualNetworks/vnet-mock-prod"
    output = { properties = { addressSpace = { addressPrefixes = ["10.100.64.0/22"] } } }
  }
}

override_resource {
  target = module.subscription.module.routetable["canary"].azapi_resource.this
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Network/routeTables/rt-mock-canary" }
}

override_resource {
  target = module.subscription.module.virtualnetwork[0].module.virtual_networks["canary"].azapi_resource.vnet
  values = {
    id     = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Network/virtualNetworks/vnet-mock-canary"
    output = { properties = { addressSpace = { addressPrefixes = ["10.100.64.0/22"] } } }
  }
}

override_resource {
  target = module.state_storage.azapi_resource.this
  values = { id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-mock/providers/Microsoft.Storage/storageAccounts/stmock" }
}

variables {
  tenant_id = "00000000-0000-4000-8000-00000000aaaa"

  landing_zone = {
    name       = "aigw-dev"
    workload   = "aigw"
    repository = "zava-ai-platform"
    subscription = {
      id                  = "11111111-1111-4111-8111-111111111111"
      display_name        = "sub-aigw-dev"
      management_group_id = "zava-ai-platform"
    }
    tags = {
      owner               = "AI-Platform-Ops"
      cost_center         = "ai-platform"
      application         = "ai-gateway"
      data_classification = "Confidential"
      criticality         = "Tier2"
    }
    budget             = { amount = 100 }
    resource_providers = ["Microsoft.ApiManagement"]
    environments = {
      dev = {
        spoke            = { ip_pool = "non-prod" }
        role_assignments = [{ group = "AI-Platform-Ops", role = "Contributor" }]
      }
    }
  }

  network = {
    hub_virtual_network_id = "/subscriptions/22222222-2222-4222-8222-222222222222/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-hub-eus2-001"
    firewall_private_ip    = "10.100.0.4"
    dns_servers            = ["10.100.0.228"]
    ip_pool_ids = {
      non-prod = "/subscriptions/22222222-2222-4222-8222-222222222222/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/networkManagers/vnm-hub-eus2-001/ipamPools/ipam-nonprod-eus2"
      prod     = "/subscriptions/22222222-2222-4222-8222-222222222222/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/networkManagers/vnm-hub-eus2-001/ipamPools/ipam-prod-eus2"
    }
  }

  group_object_ids = {
    "AI-Platform-Ops" = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    "Platform-Owners" = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    "FinOps-Readers"  = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
  }

  azure_devops = {
    project_id   = "55555555-5555-4555-8555-555555555555"
    approver_ids = ["44444444-4444-4444-8444-444444444444"]
  }

  cost_alert_emails  = ["finops@example.com"]
  resource_providers = ["Microsoft.Network", "Microsoft.ManagedIdentity", "Microsoft.Storage"]
  enable_telemetry   = false
}

run "single_environment_subscription" {
  command = apply

  assert {
    condition = output.resource_groups == {
      state           = "rg-tfstate-aigw-dev-eus2-001"
      network_watcher = "NetworkWatcherRG"
      workload-dev    = "rg-aigw-dev-eus2-001"
      network-dev     = "rg-aigw-network-dev-eus2-001"
    }
    error_message = "Unexpected resource groups: ${jsonencode(output.resource_groups)}"
  }

  assert {
    condition     = output.spokes.dev.virtual_network_name == "vnet-aigw-dev-eus2-001" && output.spokes.dev.route_table_name == "rt-aigw-dev-eus2-001" && output.spokes.dev.resource_group_name == "rg-aigw-network-dev-eus2-001"
    error_message = "Spoke names don't follow platform ADR-0252."
  }

  assert {
    condition     = can(regex("^sttfaigwdeveus2[0-9a-f]{4}$", output.state_backends.dev.storage_account_name)) && output.state_backends.dev.container_name == "dev"
    error_message = "Unexpected state account: ${output.state_backends.dev.storage_account_name}"
  }

  assert {
    condition     = output.identities["dev-plan"].name == "id-aigw-plan-dev-eus2-001" && output.identities["dev-apply"].service_connection == "sc-aigw-dev-apply"
    error_message = "Identity or service connection names don't match bootstrap's shapes."
  }

  assert {
    condition     = output.azure_devops.dev.environment == "aigw-dev" && output.azure_devops.dev.variable_group == "vg-aigw-dev" && !output.azure_devops.dev.approval
    error_message = "Dev environment must exist without approval."
  }

  assert {
    condition     = toset(keys(azapi_resource_action.resource_provider)) == toset(["Microsoft.Network", "Microsoft.ManagedIdentity", "Microsoft.Storage", "Microsoft.ApiManagement"])
    error_message = "Baseline and landing-zone resource providers must both be registered."
  }

  assert {
    condition     = local.virtual_networks.dev.ipam_pools[0].id == var.network.ip_pool_ids["non-prod"] && local.virtual_networks.dev.ipam_pools[0].prefix_length == 22 && local.virtual_networks.dev.address_space == null
    error_message = "Dev spoke must take a /22 from the non-prod pool."
  }

  assert {
    condition     = local.virtual_networks.dev.dns_servers == tolist(["10.100.0.228"]) && local.virtual_networks.dev.hub_peering_direction == "both" && !local.virtual_networks.dev.hub_peering_options_tohub.use_remote_gateways
    error_message = "Spoke must use the hub resolver and peer both ways without remote gateways."
  }

  assert {
    condition     = local.virtual_networks.dev.hub_peering_name_tohub == "peer-to-vnet-hub-eus2-001" && local.virtual_networks.dev.hub_peering_name_fromhub == "peer-to-vnet-aigw-dev-eus2-001"
    error_message = "Unexpected peering names."
  }

  assert {
    condition     = local.route_tables.dev.routes.default.next_hop_in_ip_address == "10.100.0.4" && local.route_tables.dev.routes.default.address_prefix == "0.0.0.0/0" && !local.route_tables.dev.bgp_route_propagation_enabled
    error_message = "Route table must send 0.0.0.0/0 to the hub firewall."
  }

  assert {
    condition     = toset(keys(local.user_managed_identities["dev-apply"].role_assignments)) == toset(["contributor", "rbac-admin", "network"])
    error_message = "Apply identity rights don't match platform ADR-0258."
  }

  assert {
    condition     = local.user_managed_identities["dev-apply"].role_assignments["contributor"].resource_group_scope_key == null && local.user_managed_identities["dev-apply"].role_assignments["network"].resource_group_scope_key == "network-dev"
    error_message = "Single-environment apply identity works at subscription scope plus Network Contributor on the spoke resource group."
  }

  assert {
    condition     = strcontains(local.user_managed_identities["dev-apply"].role_assignments["rbac-admin"].condition, "8e3af657-a8ff-443c-a75c-2fe8c4bcb635") && local.user_managed_identities["dev-apply"].role_assignments["rbac-admin"].condition_version == "2.0"
    error_message = "RBAC Administrator must be constrained so it can't grant Owner."
  }

  assert {
    condition     = keys(local.user_managed_identities["dev-plan"].role_assignments) == ["reader"] && local.user_managed_identities["dev-plan"].role_assignments["reader"].definition == "Reader"
    error_message = "Without the plan reader role, the plan identity is Reader only."
  }

  assert {
    condition     = local.group_role_assignments["dev/AI-Platform-Ops/Contributor"].resource_group_scope_key == null && local.group_role_assignments["dev/AI-Platform-Ops/Contributor"].principal_type == "Group"
    error_message = "Environment group roles of a single-environment landing zone apply to the subscription."
  }

  assert {
    condition = alltrue([
      for v in azuredevops_variable_group.this["dev"].variable :
      contains(["BACKEND_TENANT_ID", "BACKEND_SUBSCRIPTION_ID", "BACKEND_RESOURCE_GROUP_NAME", "BACKEND_STORAGE_ACCOUNT_NAME", "BACKEND_CONTAINER_NAME", "BACKEND_USE_AZUREAD_AUTH", "ARM_TENANT_ID", "ARM_SUBSCRIPTION_ID", "PLAN_CLIENT_ID", "APPLY_CLIENT_ID", "PLAN_SERVICE_CONNECTION", "APPLY_SERVICE_CONNECTION", "PLAN_SERVICE_CONNECTION_ID", "APPLY_SERVICE_CONNECTION_ID", "AZDO_ENVIRONMENT"], v.name)
    ]) && length(azuredevops_variable_group.this["dev"].variable) == 15
    error_message = "Variable group must hold exactly the agreed pipeline variables."
  }

  assert {
    condition     = one([for v in azuredevops_variable_group.this["dev"].variable : v.value if v.name == "BACKEND_RESOURCE_GROUP_NAME"]) == "rg-tfstate-aigw-dev-eus2-001"
    error_message = "Variable group backend resource group is wrong."
  }

  assert {
    condition     = azuredevops_serviceendpoint_azurerm.this["dev-plan"].azurerm_subscription_name == "sub-aigw-dev" && azuredevops_serviceendpoint_azurerm.this["dev-plan"].service_endpoint_authentication_scheme == "WorkloadIdentityFederation"
    error_message = "Service connections must use workload identity federation against the landing-zone subscription."
  }

  assert {
    condition     = azapi_resource.federated_credential["dev-apply"].name == "ado-sc-aigw-dev-apply" && azapi_resource.federated_credential["dev-apply"].body.properties.subject == "sc://zava-test/zava/sc-mock"
    error_message = "Federated credential must trust the service connection."
  }

  assert {
    condition     = length(azuredevops_check_approval.prod) == 0
    error_message = "No approval check outside prod."
  }
}

run "shared_subscription_with_two_spokes" {
  command = apply

  variables {
    landing_zone = {
      name       = "portal"
      workload   = "portal"
      repository = "zava-agent-portal"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "sub-portal"
        management_group_id = "zava-online"
      }
      tags = {
        owner               = "AI-Platform-Ops"
        cost_center         = "ai-platform"
        application         = "agent-portal"
        data_classification = "Confidential"
        criticality         = "Tier2"
      }
      budget           = { amount = 50 }
      role_assignments = [{ group = "AI-Platform-Ops", role = "Reader" }]
      environments = {
        dev = {
          spoke            = { ip_pool = "non-prod" }
          role_assignments = [{ group = "AI-Platform-Ops", role = "Contributor" }]
        }
        prod = {
          spoke = { ip_pool = "prod" }
        }
      }
    }
  }

  assert {
    condition     = output.resource_groups.state == "rg-tfstate-portal-eus2-001" && can(regex("^sttfportaleus2[0-9a-f]{4}$", output.state_backends.prod.storage_account_name))
    error_message = "A shared subscription's state names carry no environment (platform ADR-0081)."
  }

  assert {
    condition     = output.resource_groups["workload-dev"] == "rg-portal-dev-eus2-001" && output.resource_groups["workload-prod"] == "rg-portal-prod-eus2-001"
    error_message = "Each environment needs its own workload resource group (portal ADR-0008)."
  }

  assert {
    condition     = local.virtual_networks.dev.ipam_pools[0].id == var.network.ip_pool_ids["non-prod"] && local.virtual_networks.prod.ipam_pools[0].id == var.network.ip_pool_ids["prod"]
    error_message = "Portal dev spoke comes from the non-prod pool, prod from the prod pool (platform ADR-0086)."
  }

  assert {
    condition     = output.state_backends.dev.container_name == "dev" && output.state_backends.prod.container_name == "prod" && output.state_backends.dev.storage_account_name == output.state_backends.prod.storage_account_name
    error_message = "One state account per subscription with a container per environment."
  }

  assert {
    condition     = output.azure_devops.prod.approval && !output.azure_devops.dev.approval && output.azure_devops.prod.variable_group == "vg-portal-prod"
    error_message = "Only prod needs approval."
  }

  assert {
    condition = (
      local.user_managed_identities["dev-apply"].role_assignments["contributor"].resource_group_scope_key == "workload-dev" &&
      local.user_managed_identities["dev-apply"].role_assignments["rbac-admin"].resource_group_scope_key == "workload-dev" &&
      local.user_managed_identities["dev-apply"].role_assignments["reader"].resource_group_scope_key == null &&
      local.user_managed_identities["prod-apply"].role_assignments["network"].resource_group_scope_key == "network-prod"
    )
    error_message = "In a shared subscription the apply identity is confined to its environment's resource groups."
  }

  assert {
    condition     = local.group_role_assignments["dev/AI-Platform-Ops/Contributor"].resource_group_scope_key == "workload-dev" && local.group_role_assignments["subscription/AI-Platform-Ops/Reader"].resource_group_scope_key == null
    error_message = "Environment group roles apply to the environment's workload resource group in a shared subscription."
  }

  assert {
    condition     = module.tags_subscription.tags["Environment"] == "shared" && module.tags_env["prod"].tags["Environment"] == "prod"
    error_message = "Subscription-level tags use 'shared', environment resources their own environment."
  }

  assert {
    condition     = length(azapi_resource.federated_credential) == 4 && length(azuredevops_serviceendpoint_azurerm.this) == 4
    error_message = "Two environments need four identities, service connections and federated credentials."
  }
}

run "canary_with_static_range_and_no_approval" {
  command = apply

  variables {
    landing_zone = {
      name       = "canary"
      workload   = "ska"
      repository = "zava-ai-platform"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "sub-canary"
        management_group_id = "zava-corp-phi-canary"
      }
      tags = {
        owner               = "Platform-Owners"
        cost_center         = "platform"
        application         = "canary"
        data_classification = "PHI"
        criticality         = "Tier2"
      }
      budget = { amount = 50 }
      environments = {
        canary = {
          spoke = { address_space = "10.100.124.0/22" }
        }
      }
    }
  }

  assert {
    condition     = length(local.virtual_networks.canary.address_space) == 1 && local.virtual_networks.canary.address_space[0] == "10.100.124.0/22" && local.virtual_networks.canary.ipam_pools == null
    error_message = "A static range must be used instead of the pool."
  }

  assert {
    condition     = output.spokes.canary.virtual_network_name == "vnet-ska-canary-eus2-001" && output.resource_groups.state == "rg-tfstate-ska-canary-eus2-001"
    error_message = "Canary names mirror the ska landing zone."
  }

  assert {
    condition     = length(azuredevops_check_approval.prod) == 0 && output.azure_devops.canary.environment == "ska-canary"
    error_message = "Canary has no approval."
  }

  assert {
    condition     = length(local.group_role_assignments) == 0
    error_message = "No group roles were requested."
  }
}

run "landing_zone_without_spoke" {
  command = apply

  variables {
    landing_zone = {
      name       = "aigw-dev"
      workload   = "aigw"
      repository = "zava-ai-platform"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "sub-aigw-dev"
        management_group_id = "zava-ai-platform"
      }
      tags = {
        owner               = "AI-Platform-Ops"
        cost_center         = "ai-platform"
        application         = "ai-gateway"
        data_classification = "Confidential"
        criticality         = "Tier2"
      }
      budget       = { amount = 100 }
      environments = { dev = {} }
    }
  }

  assert {
    condition     = length(output.spokes) == 0 && !contains(keys(output.resource_groups), "network_watcher") && !contains(keys(local.user_managed_identities["dev-apply"].role_assignments), "network")
    error_message = "Without a spoke there is no network resource group, NetworkWatcherRG or Network Contributor."
  }
}

run "prod_needs_an_approver" {
  command = plan

  variables {
    azure_devops = {
      project_id   = "55555555-5555-4555-8555-555555555555"
      approver_ids = []
    }
    landing_zone = {
      name       = "aigw-prod"
      workload   = "aigw"
      repository = "zava-ai-platform"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "sub-aigw-prod"
        management_group_id = "zava-ai-platform"
      }
      tags = {
        owner               = "AI-Platform-Ops"
        cost_center         = "ai-platform"
        application         = "ai-gateway"
        data_classification = "Confidential"
        criticality         = "Tier1"
      }
      budget       = { amount = 200 }
      environments = { prod = { spoke = { ip_pool = "prod" } } }
    }
  }

  expect_failures = [azuredevops_check_approval.prod]
}

run "rejects_spoke_with_pool_and_static_range" {
  command = plan

  variables {
    landing_zone = {
      name       = "aigw-dev"
      workload   = "aigw"
      repository = "zava-ai-platform"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "sub-aigw-dev"
        management_group_id = "zava-ai-platform"
      }
      tags = {
        owner               = "AI-Platform-Ops"
        cost_center         = "ai-platform"
        application         = "ai-gateway"
        data_classification = "Confidential"
        criticality         = "Tier2"
      }
      budget       = { amount = 100 }
      environments = { dev = { spoke = { ip_pool = "non-prod", address_space = "10.100.124.0/22" } } }
    }
  }

  expect_failures = [var.landing_zone]
}

run "rejects_unknown_pool_group_and_environment" {
  command = plan

  variables {
    landing_zone = {
      name       = "aigw-dev"
      workload   = "aigw"
      repository = "zava-ai-platform"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "sub-aigw-dev"
        management_group_id = "zava-ai-platform"
      }
      tags = {
        owner               = "AI-Platform-Ops"
        cost_center         = "ai-platform"
        application         = "ai-gateway"
        data_classification = "Confidential"
        criticality         = "Tier2"
      }
      budget = { amount = 100 }
      environments = {
        test = {
          spoke            = { ip_pool = "platform" }
          role_assignments = [{ group = "Unknown-Group", role = "Reader" }]
        }
      }
    }
  }

  expect_failures = [var.landing_zone]
}

run "rejects_duplicate_role_pair_and_bad_display_name" {
  command = plan

  variables {
    landing_zone = {
      name       = "aigw-dev"
      workload   = "aigw"
      repository = "zava-ai-platform"
      subscription = {
        id                  = "11111111-1111-4111-8111-111111111111"
        display_name        = "AI Gateway Dev"
        management_group_id = "zava-ai-platform"
      }
      tags = {
        owner               = "AI-Platform-Ops"
        cost_center         = "ai-platform"
        application         = "ai-gateway"
        data_classification = "Confidential"
        criticality         = "Tier2"
      }
      budget           = { amount = 100 }
      role_assignments = [{ group = "AI-Platform-Ops", role = "Reader" }]
      environments = {
        dev = { role_assignments = [{ group = "AI-Platform-Ops", role = "Reader" }] }
      }
    }
  }

  expect_failures = [var.landing_zone]
}

run "plan_identity_gets_the_plan_reader_role" {
  command = plan

  variables {
    plan_reader_role_guid = "99999999-9999-4999-8999-999999999999"
  }

  assert {
    condition     = local.user_managed_identities["dev-plan"].role_assignments["reader"].definition == "/subscriptions/${var.landing_zone.subscription.id}/providers/Microsoft.Authorization/roleDefinitions/99999999-9999-4999-8999-999999999999"
    error_message = "The plan identity gets the landing-zone plan reader role by ID (platform ADR-0123)."
  }

  assert {
    condition     = !contains(keys(local.user_managed_identities["dev-apply"].role_assignments), "reader")
    error_message = "A single-environment apply identity needs no Reader."
  }
}
