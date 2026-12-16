# Plan-only tests with mocked providers: no Azure access. The ALZ Library itself is not read (the alz
# provider is mocked); the architecture data source returns a small, realistic subset instead.

# Terraform's mocks can't fill the alz data source's nested lists, so the architecture lookups return
# no management groups here; the rollout logic is tested through ./modules/policy-rollout below.
mock_provider "alz" {}

mock_provider "azapi" {
  mock_data "azapi_client_config" {
    defaults = {
      tenant_id       = "00000000-0000-0000-0000-00000000aaaa"
      subscription_id = "00000000-0000-0000-0000-000000000001"
    }
  }
}

mock_provider "azurerm" {
  mock_data "azurerm_user_assigned_identity" {
    defaults = {
      principal_id = "44444444-4444-4444-4444-444444444444"
    }
  }
}

mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

variables {
  environment = "prod"
  subscription_ids = {
    platform = "00000000-0000-0000-0000-000000000001"
  }
  subscription_placement_enabled = true
  hierarchy_settings             = { default_management_group_key = "landingzones" }
  alert_email_addresses          = ["platform-alerts@example.com"]
  enable_telemetry               = false
}

run "prod_tree_matches_the_architecture_file" {
  command = plan

  assert {
    condition     = output.architecture_management_group_ids == toset(values(output.management_groups))
    error_message = "lib/architecture_definitions/zava.alz_architecture_definition.yaml and local.management_groups disagree."
  }

  assert {
    condition     = output.management_groups.root == "zava" && output.management_groups.corp_phi == "zava-corp-phi" && output.management_groups.ai_platform == "zava-ai-platform"
    error_message = "Management group IDs do not follow platform ADR-0029."
  }

  assert {
    condition     = length(output.management_groups) == 9 && length(setintersection(toset(values(output.management_groups)), toset(["zava-local", "zava-management", "zava-connectivity", "zava-identity", "zava-security"]))) == 0
    error_message = "ALZ lite layout: 9 management groups, no Local and no Management/Connectivity/Identity/Security groups (platform ADR-0120)."
  }
}

run "everything_audit_only_by_default" {
  command = plan

  module {
    source = "./modules/policy-rollout"
  }

  variables {
    assignment_names = {
      "zava"              = ["Deploy-SvcHealth-BuiltIn", "Enforce-HC-Tags", "Deploy-AzActivity-Log"]
      "zava-platform"     = ["Enable-DDoS-VNET", "Deny-Subnet-Without-Nsg"]
      "zava-landingzones" = ["Enable-DDoS-VNET", "Deploy-Private-DNS-Zones", "Enforce-GR-OpenAI0"]
      "zava-ai-platform"  = ["Enforce-GR-OpenAI0", "Deny-Public-Endpoints"]
      "zava-corp-phi"     = ["Enforce-GR-Storage0", "Enforce-PHI-Tag"]
    }
    enforcement_mode = "DoNotEnforce"
    tailored_scopes  = ["zava-ai-platform", "zava-corp-phi"]
    parameter_mods = {
      "zava-platform" = { "Enable-DDoS-VNET" = { effect = "{\"value\":\"Audit\"}" } }
      "zava-online"   = { "Not-Assigned-Here" = { effect = "{\"value\":\"Audit\"}" } }
    }
  }

  assert {
    condition = alltrue(flatten([
      for mg, v in output.policy_assignments_to_modify : [for name, a in v.policy_assignments : a.enforcement_mode == "DoNotEnforce"]
    ]))
    error_message = "With the rollout switch off every assignment must be DoNotEnforce (platform ADR-0030)."
  }

  assert {
    condition     = length(output.policy_assignments_to_modify["zava"].policy_assignments) == 3
    error_message = "Every assignment in the tree must be addressed by the rollout switch."
  }

  assert {
    condition     = !contains(keys(output.policy_assignments_to_modify), "zava-online")
    error_message = "Modifications of assignments that don't exist must be dropped."
  }
}

run "enforcing_restores_library_defaults_and_enforces_tailored_guardrails" {
  command = plan

  module {
    source = "./modules/policy-rollout"
  }

  variables {
    assignment_names = {
      "zava"              = ["Deploy-SvcHealth-BuiltIn", "Enforce-HC-Tags", "Deploy-AzActivity-Log"]
      "zava-platform"     = ["Enable-DDoS-VNET", "Deny-Subnet-Without-Nsg"]
      "zava-landingzones" = ["Enable-DDoS-VNET", "Deploy-Private-DNS-Zones", "Enforce-GR-OpenAI0"]
      "zava-ai-platform"  = ["Enforce-GR-OpenAI0", "Deny-Public-Endpoints"]
      "zava-corp-phi"     = ["Enforce-GR-Storage0", "Enforce-PHI-Tag"]
    }
    enforcement_mode = "Default"
    tailored_scopes  = ["zava-ai-platform", "zava-corp-phi"]
    parameter_mods = {
      "zava-platform" = { "Enable-DDoS-VNET" = { effect = "{\"value\":\"Audit\"}" } }
    }
  }

  assert {
    condition     = output.policy_assignments_to_modify["zava-ai-platform"].policy_assignments["Enforce-GR-OpenAI0"].enforcement_mode == "Default"
    error_message = "ai-platform guardrails must be enforced once the switch is on (platform ADR-0076)."
  }

  assert {
    condition     = output.policy_assignments_to_modify["zava-corp-phi"].policy_assignments["Enforce-GR-Storage0"].enforcement_mode == "Default"
    error_message = "corp-phi guardrails must be enforced once the switch is on (platform ADR-0076)."
  }

  assert {
    condition     = !contains(keys(output.policy_assignments_to_modify["zava-landingzones"].policy_assignments), "Enforce-GR-OpenAI0")
    error_message = "Guardrails outside the tailored scopes keep their library enforcement mode."
  }

  assert {
    condition     = length(output.policy_assignments_to_modify["zava"].policy_assignments) == 0
    error_message = "Unmodified assignments must not be listed once enforcement is on."
  }

  assert {
    condition     = output.policy_assignments_to_modify["zava-platform"].policy_assignments["Enable-DDoS-VNET"].enforcement_mode == null
    error_message = "Parameter-only changes keep the library enforcement mode."
  }
}

run "lab_parameters" {
  command = plan

  assert {
    condition     = jsondecode(output.policy_parameter_mods["zava-platform"]["Enable-DDoS-VNET"].effect).value == "Audit"
    error_message = "DDoS policy must audit only (platform ADR-0042)."
  }

  assert {
    condition     = contains(jsondecode(output.policy_parameter_mods["zava-platform"]["Deny-Subnet-Without-Nsg"].excludedSubnets).value, "AzureBastionSubnet") && contains(jsondecode(output.policy_parameter_mods["zava-platform"]["Deny-Subnet-Without-Nsg"].excludedSubnets).value, "snet-hub-dns-in")
    error_message = "Hub subnets the module creates without an NSG must be excluded at Platform (platform ADR-0216)."
  }

  assert {
    condition     = jsondecode(output.policy_parameter_mods["zava-platform"]["Deploy-VM-Backup"].exclusionTagName).value == "Backup"
    error_message = "The jumpbox opts out of VM backup by tag."
  }

  assert {
    condition     = output.policy_override_mods["zava-landingzones"]["Deploy-Private-DNS-Zones"][0].override_selectors[0].in == ["DINE-Private-DNS-Azure-CognitiveServices"]
    error_message = "The single-zone ALZ Cognitive Services DNS rule must be disabled (platform ADR-0073)."
  }

  assert {
    condition     = jsondecode(output.policy_parameter_mods["zava-ai-platform"]["Deploy-AIC-Pvt-DNS"].dnsZoneResourceGroupName).value == "rg-hub-dns-eus2-001"
    error_message = "Custom DNS policies must point at the central zones."
  }

  assert {
    condition     = contains(jsondecode(output.policy_parameter_mods["zava"]["Enforce-HC-Tags"].excludedResourceGroupNamePatterns).value, "rg-svchealth-eus2-001")
    error_message = "Policy-created service health groups must be excluded from the tag deny."
  }

  assert {
    condition     = jsondecode(output.policy_parameter_mods["zava"]["Deploy-SvcHealth-BuiltIn"].actionGroupResources).value.actionGroupEmail == ["platform-alerts@example.com"]
    error_message = "Service health alerts go to the configured mailbox."
  }

  assert {
    condition     = jsondecode(output.policy_default_values.log_analytics_workspace_id).value == "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-mgmt-eus2-001/providers/Microsoft.OperationalInsights/workspaces/log-mgmt-eus2-001"
    error_message = "Policies must send logs to the central workspace created by ../management."
  }
}

run "sub_platform_sits_in_the_platform_group" {
  command = plan

  assert {
    condition     = length(output.subscription_placement) == 1 && output.subscription_placement.platform.subscription_id == "00000000-0000-0000-0000-000000000001" && output.subscription_placement.platform.management_group_name == "zava-platform"
    error_message = "sub-platform belongs directly in zava-platform (platform ADR-0120)."
  }
}

run "canary_tree" {
  command = plan

  variables {
    environment                    = "canary"
    subscription_placement_enabled = false
    hierarchy_settings             = null
  }

  assert {
    condition     = output.architecture_management_group_ids == toset(values(output.management_groups)) && output.management_groups.root == "zava-canary"
    error_message = "Canary tree must mirror prod with -canary suffixes (platform ADR-0068)."
  }

  assert {
    condition     = length(output.subscription_placement) == 0
    error_message = "Canary must not place subscriptions; vending places sub-canary."
  }

  assert {
    condition     = azurerm_role_definition.landing_zone_owner.name == "Zava Landing Zone Owner (canary)"
    error_message = "Canary role definition needs its own tenant-unique name."
  }
}

run "vending_gets_landing_zone_owner_on_two_groups" {
  command = plan

  assert {
    condition = toset([for a in azurerm_role_assignment.vending_landing_zone_owner : a.scope]) == toset([
      "/providers/Microsoft.Management/managementGroups/zava-landingzones",
      "/providers/Microsoft.Management/managementGroups/zava-ai-platform",
    ])
    error_message = "Vending's rights are limited to landingzones and ai-platform (platform ADR-0103)."
  }

  assert {
    condition     = contains(azurerm_role_definition.landing_zone_owner.permissions[0].not_actions, "Microsoft.Authorization/policyAssignments/write")
    error_message = "Vending must not change policy."
  }
}

run "personas_only_for_known_groups" {
  command = plan

  variables {
    persona_group_object_ids = {
      "Platform-Owners" = "55555555-5555-5555-5555-555555555555"
      "Auditors"        = "66666666-6666-6666-6666-666666666666"
    }
  }

  assert {
    condition     = toset(keys(azurerm_role_assignment.persona)) == toset(["platform-owners", "auditors"])
    error_message = "Only groups with known object IDs get assignments."
  }

  assert {
    condition     = azurerm_role_assignment.persona["platform-owners"].scope == "/providers/Microsoft.Management/managementGroups/zava" && azurerm_role_assignment.persona["platform-owners"].role_definition_name == "Owner"
    error_message = "Platform-Owners are Owner on the intermediate root."
  }
}

run "exemption_requires_expiry_for_waivers" {
  command = plan

  variables {
    policy_exemptions = {
      apim-sku = {
        scope                  = "/subscriptions/00000000-0000-0000-0000-000000000009/resourceGroups/rg-aigw-prod-eus2-001"
        management_group_key   = "ai_platform"
        policy_assignment_name = "Enforce-GR-APIM0"
        category               = "Waiver"
        description            = "APIM StandardV2"
        owner                  = "AI-Platform-Ops"
      }
    }
  }

  expect_failures = [var.policy_exemptions]
}

run "rejects_placeholder_subscription_ids" {
  command = plan

  variables {
    subscription_ids = {
      platform = "<sub-platform-id>"
    }
  }

  expect_failures = [var.subscription_ids]
}

run "landing_zone_plan_reader_role" {
  command = plan

  assert {
    condition = (
      azurerm_role_definition.landing_zone_plan_reader.role_definition_id == module.names.custom_roles.landing_zone_plan_reader.prod.guid &&
      contains(azurerm_role_definition.landing_zone_plan_reader.permissions[0].actions, "*/read") &&
      contains(azurerm_role_definition.landing_zone_plan_reader.permissions[0].actions, "Microsoft.Storage/storageAccounts/listKeys/action")
    )
    error_message = "The plan reader role uses the shared GUID vending assigns, and adds the refresh list actions to */read (platform ADR-0123)."
  }
}

run "canary_plan_reader_role_has_its_own_guid" {
  command = plan

  variables {
    environment = "canary"
  }

  assert {
    condition     = azurerm_role_definition.landing_zone_plan_reader.role_definition_id == module.names.custom_roles.landing_zone_plan_reader.canary.guid && endswith(azurerm_role_definition.landing_zone_plan_reader.name, "(canary)")
    error_message = "Role names and GUIDs are unique per tenant, so canary gets its own."
  }
}

run "gateway_exemptions_as_committed_plan" {
  command = plan

  # The commented entries of environments/prod/governance.tfvars with test subscription IDs.
  variables {
    policy_exemptions = {
      aigw-prod-apim-sku = {
        scope                           = "/subscriptions/a1a1a1a1-0000-4000-8000-000000000002/resourceGroups/rg-aigw-prod-eus2-001"
        management_group_key            = "ai_platform"
        policy_assignment_name          = "Enforce-GR-APIM0"
        policy_definition_reference_ids = ["Deny-Apim-Sku-Vnet"]
        category                        = "Mitigated"
        description                     = "APIM StandardV2 with VNet integration + private endpoint."
        owner                           = "AI-Platform-Ops"
      }
      aigw-dev-usage-storage-shared-key = {
        scope                           = "/subscriptions/a1a1a1a1-0000-4000-8000-000000000001/resourceGroups/rg-aigw-dev-eus2-001"
        management_group_key            = "ai_platform"
        policy_assignment_name          = "Enforce-GR-Storage0"
        policy_definition_reference_ids = ["Deny-Storage-Shared-Key"]
        category                        = "Waiver"
        expires_on                      = "2027-02-14T00:00:00Z"
        description                     = "Logic App Standard storage needs shared key."
        owner                           = "AI-Platform-Ops"
      }
    }
  }

  assert {
    condition     = length(keys(azapi_resource.policy_exemption)) == 3
    error_message = "Both gateway exemptions plan, next to the platform's own."
  }
}

run "apim_llm_logs_stay_out_of_the_central_workspace" {
  command = plan

  assert {
    condition = (
      azapi_resource.policy_exemption["apim-diag-without-llm-logs"].parent_id == "/providers/Microsoft.Management/managementGroups/zava-ai-platform" &&
      jsonencode(azapi_resource.policy_exemption["apim-diag-without-llm-logs"].body.properties.policyDefinitionReferenceIds) == jsonencode(["apimanagement-service"]) &&
      endswith(azapi_resource.policy_exemption["apim-diag-without-llm-logs"].body.properties.policyAssignmentId, "/managementGroups/zava/providers/Microsoft.Authorization/policyAssignments/Deploy-Diag-LogsCat")
    )
    error_message = "APIM under ai-platform is exempt from the root's allLogs diagnostics (platform ADR-0124)."
  }

  assert {
    condition     = jsondecode(local.policy_parameter_mods["zava-ai-platform"]["Deploy-AIC-Diag-Apim"].logAnalytics).value == module.names.management.log_analytics_workspace_id
    error_message = "The replacement policy sends APIM logs to the central workspace."
  }
}
