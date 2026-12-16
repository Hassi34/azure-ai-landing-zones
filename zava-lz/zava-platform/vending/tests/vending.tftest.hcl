# Plan-only tests with mocked providers: no Azure, Entra or Azure DevOps access. They cover what the root
# adds on top of modules/landing-zone (tested there): loading definition files, cross-file rules, lookups
# by name, and that the committed definitions fit the module's schema.

mock_provider "azapi" {
  # Subscriptions visible to the plan identity (hub lookup) — also read by sub-vending.
  mock_data "azapi_resource_list" {
    defaults = {
      output = {
        results = []
        value = [
          { id = "/subscriptions/b2b2b2b2-0000-4000-8000-000000000001", subscriptionId = "b2b2b2b2-0000-4000-8000-000000000001", displayName = "sub-platform" },
          { id = "/subscriptions/b2b2b2b2-0000-4000-8000-000000000002", subscriptionId = "b2b2b2b2-0000-4000-8000-000000000002", displayName = "sub-other" },
        ]
      }
    }
  }

  # Hub VNet subnets as platform/ creates them (platform ADR-0084, platform hand-over).
  mock_data "azapi_resource" {
    defaults = {
      output = {
        properties = {
          subnets = [
            { name = "AzureFirewallSubnet", properties = { addressPrefix = "10.100.0.0/26" } },
            { name = "AzureBastionSubnet", properties = { addressPrefix = "10.100.0.128/26" } },
            { name = "snet-hub-dns-in", properties = { addressPrefixes = ["10.100.0.224/28"] } },
          ]
        }
      }
    }
  }
}

mock_provider "azuread" {
  mock_data "azuread_group" {
    defaults = {
      object_id = "c3c3c3c3-0000-4000-8000-000000000001"
    }
  }
}

mock_provider "azuredevops" {
  mock_data "azuredevops_project" {
    defaults = {
      id = "d4d4d4d4-0000-4000-8000-000000000001"
    }
  }

  mock_data "azuredevops_identity_user" {
    defaults = {
      id = "e5e5e5e5-0000-4000-8000-000000000001"
    }
  }
}

mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

variables {
  environment        = "prod"
  tenant_id          = "00000000-0000-4000-8000-00000000aaaa"
  landing_zones_path = "tests/fixtures/valid"
  azure_devops = {
    organization_name = "zava-test"
    approvers         = ["approver@example.com"]
  }
  cost_alert_emails = ["finops@example.com"]
  enable_telemetry  = false
}

run "lookups_by_name_and_definition_loading" {
  command = plan

  assert {
    condition     = toset(keys(module.landing_zone)) == toset(["aigw-dev", "portal"])
    error_message = "Expected one module instance per definition file."
  }

  assert {
    condition     = output.platform_network.hub_subscription_id == "b2b2b2b2-0000-4000-8000-000000000001"
    error_message = "Hub subscription must be found by its display name (sub-platform)."
  }

  assert {
    condition     = output.platform_network.hub_virtual_network_id == "/subscriptions/b2b2b2b2-0000-4000-8000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/virtualNetworks/vnet-hub-eus2-001"
    error_message = "Hub VNet ID is wrong: ${output.platform_network.hub_virtual_network_id}"
  }

  assert {
    condition     = output.platform_network.firewall_private_ip == "10.100.0.4" && output.platform_network.dns_servers == tolist(["10.100.0.228"])
    error_message = "Firewall and resolver IPs must be the 4th address of their subnets."
  }

  assert {
    condition = output.platform_network.ip_pool_ids == {
      non-prod = "/subscriptions/b2b2b2b2-0000-4000-8000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/networkManagers/vnm-hub-eus2-001/ipamPools/ipam-nonprod-eus2"
      prod     = "/subscriptions/b2b2b2b2-0000-4000-8000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Network/networkManagers/vnm-hub-eus2-001/ipamPools/ipam-prod-eus2"
    }
    error_message = "Only the pools the definitions use are looked up, by name."
  }

  assert {
    condition     = local.group_names == toset(["AI-Platform-Ops", "FinOps-Readers"])
    error_message = "Groups to look up must come from every definition."
  }

  assert {
    condition     = length(data.azuredevops_identity_user.approver) == 1
    error_message = "Approvers are resolved from their user principal names."
  }

  assert {
    condition     = output.landing_zones["portal"].resource_groups["workload-prod"] == "rg-portal-prod-eus2-001" && output.landing_zones["aigw-dev"].spokes["dev"].virtual_network_name == "vnet-aigw-dev-eus2-001"
    error_message = "Definitions must reach the landing-zone module."
  }
}

run "hub_overrides" {
  command = plan

  variables {
    hub = {
      firewall_private_ip = "10.100.0.5"
      dns_servers         = ["10.100.0.228", "10.100.0.229"]
    }
  }

  assert {
    condition     = output.platform_network.firewall_private_ip == "10.100.0.5" && length(output.platform_network.dns_servers) == 2
    error_message = "Explicit hub values must win over derived ones."
  }
}

# The committed definitions fit the module schema and every cross-file rule; only the placeholder
# subscription IDs (until the owner confirms them) stop the plan.
run "committed_prod_definitions_wait_only_for_subscription_ids" {
  command = plan

  variables {
    landing_zones_path = null
  }

  assert {
    condition     = toset(keys(local.definitions)) == toset(["aigw-dev", "aigw-prod", "ska-dev", "ska-prod", "portal"])
    error_message = "Prod must define the five landing zones of platform ADR-0019 / ADR-0120."
  }

  assert {
    condition     = local.used_ip_pools == toset(["non-prod", "prod"])
    error_message = "Prod uses both pools."
  }

  assert {
    condition     = output.landing_zones["portal"].spokes["prod"].virtual_network_name == "vnet-portal-prod-eus2-001" && output.landing_zones["ska-prod"].azure_devops["prod"].approval
    error_message = "Committed definitions must reach the module."
  }

  expect_failures = [terraform_data.definition_checks]
}

run "committed_canary_definitions_wait_only_for_subscription_ids" {
  command = plan

  variables {
    environment        = "canary"
    landing_zones_path = null
    azure_devops = {
      organization_name = "zava-test"
    }
  }

  assert {
    condition     = keys(local.definitions) == ["canary"] && output.landing_zones["canary"].spokes["canary"].virtual_network_name == "vnet-ska-canary-eus2-001"
    error_message = "Canary must define the one canary landing zone."
  }

  expect_failures = [terraform_data.definition_checks]
}

run "rejects_name_that_differs_from_file_name" {
  command = plan

  variables {
    landing_zones_path = "tests/fixtures/name-mismatch"
  }

  expect_failures = [terraform_data.definition_checks]
}

run "rejects_two_definitions_for_the_same_workload_environment" {
  command = plan

  variables {
    landing_zones_path = "tests/fixtures/duplicate"
  }

  expect_failures = [terraform_data.definition_checks]
}

run "rejects_unknown_keys" {
  command = plan

  variables {
    landing_zones_path = "tests/fixtures/unknown-key"
  }

  expect_failures = [terraform_data.definition_checks]
}

run "rejects_prod_definitions_in_the_canary_environment" {
  command = plan

  variables {
    environment = "canary"
  }

  expect_failures = [terraform_data.definition_checks]
}

run "rejects_unknown_ip_pool" {
  command = plan

  variables {
    landing_zones_path = "tests/fixtures/unknown-pool"
  }

  expect_failures = [data.azapi_resource.ip_pool]
}

run "rejects_missing_hub_subscription" {
  command = plan

  variables {
    hub = {
      subscription_name = "sub-hub"
    }
  }

  expect_failures = [data.azapi_resource.hub_virtual_network]
}

run "rejects_missing_cost_alert_email" {
  command = plan

  variables {
    cost_alert_emails = []
  }

  expect_failures = [var.cost_alert_emails]
}

run "rejects_placeholder_organization" {
  command = plan

  variables {
    azure_devops = {
      organization_name = "<azure-devops-organization>"
    }
  }

  expect_failures = [var.azure_devops]
}

run "cross_landing_zone_access" {
  command = plan

  variables {
    landing_zones_path = "tests/fixtures/access"
  }

  assert {
    condition     = toset(keys(azapi_resource.hub_ampls_access)) == toset(["aigw-dev/dev-apply", "aigw-dev/dev-plan", "ska-dev/dev-apply", "ska-dev/dev-plan"])
    error_message = "Landing zones with access.hub_ampls get the AMPLS role (apply) and Reader (plan)."
  }

  assert {
    condition     = azapi_resource.hub_ampls_access["ska-dev/dev-apply"].parent_id == "/subscriptions/b2b2b2b2-0000-4000-8000-000000000001/resourceGroups/rg-hub-eus2-001/providers/Microsoft.Insights/privateLinkScopes/ampls-hub-eus2-001"
    error_message = "AMPLS grants must target the hub AMPLS found by name."
  }

  assert {
    condition = (
      endswith(azapi_resource.hub_ampls_access["ska-dev/dev-apply"].body.properties.roleDefinitionId, module.names.custom_roles.ampls_scoped_resource_contributor.guid) &&
      endswith(azapi_resource.hub_ampls_access["ska-dev/dev-plan"].body.properties.roleDefinitionId, "acdd72a7-3385-48ef-bd42-f606fba81ae7")
    )
    error_message = "Apply gets the AMPLS scoped-resource role, plan gets Reader — the two roles connectivity lets vending assign."
  }

  assert {
    condition     = toset(keys(azapi_resource.trace_workspace_access)) == toset(["ska-dev/dev-apply", "ska-dev/dev-plan"])
    error_message = "Only access.trace_workspace landing zones get rights on the gateway's resource group."
  }

  assert {
    condition = (
      azapi_resource.trace_workspace_access["ska-dev/dev-apply"].parent_id == "/subscriptions/a1a1a1a1-0000-4000-8000-000000000001/resourceGroups/rg-aigw-dev-eus2-001" &&
      endswith(azapi_resource.trace_workspace_access["ska-dev/dev-apply"].body.properties.roleDefinitionId, "73c42c96-874c-492b-b04d-ab87d138a893")
    )
    error_message = "ska dev apply gets Log Analytics Reader on the dev gateway's workload resource group."
  }
}

run "rejects_unknown_trace_workspace" {
  command = plan

  variables {
    landing_zones_path = "tests/fixtures/bad-trace"
  }

  expect_failures = [terraform_data.definition_checks]
}
