# Plan-only tests with mocked providers: no Azure, Entra or Azure DevOps access needed.

mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      object_id = "11111111-1111-1111-1111-111111111111"
    }
  }
}

mock_provider "azapi" {}

# The build agents' subscription (platform ADR-0126).
mock_provider "azurerm" {
  alias = "pool"
}

mock_provider "azapi" {
  alias = "pool"
}

mock_provider "modtm" {}
mock_provider "random" {}
mock_provider "time" {}

mock_provider "azuread" {
  mock_data "azuread_application_published_app_ids" {
    defaults = {
      result = { MicrosoftGraph = "00000003-0000-0000-c000-000000000000" }
    }
  }

  mock_data "azuread_service_principal" {
    defaults = {
      object_id = "22222222-2222-2222-2222-222222222222"
      app_role_ids = {
        "Application.ReadWrite.OwnedBy" = "18a4783c-866b-4cc7-a460-3d5e5662c884"
        "Application.Read.All"          = "9a5d68dd-52b0-4cc2-bd40-abcf44ac3a30"
        "Group.Create"                  = "bf7b1a76-6e77-406b-b258-bf5c7720e98f"
        "Group.Read.All"                = "5b567255-7703-4780-807c-7be8301ae99b"
        "User.ReadBasic.All"            = "97235f07-e226-4f63-ace3-39588e11d3a1"
      }
    }
  }
}

mock_provider "azuredevops" {
  mock_data "azuredevops_identity_user" {
    defaults = {
      id = "33333333-3333-3333-3333-333333333333"
    }
  }
}

variables {
  tenant_id = "00000000-0000-0000-0000-00000000aaaa"
  subscription_ids = {
    platform = "00000000-0000-0000-0000-000000000001"
    canary   = "00000000-0000-0000-0000-000000000005"
  }
  azure_devops_organization_name = "zava-test"
  approver_principal_name        = "approver@example.com"
  enable_telemetry               = false
}

run "layers_environments_and_identities" {
  command = plan

  assert {
    condition     = length(module.identity) == 10
    error_message = "Expected 10 identities (identity prod, platform canary/prod, vending canary/prod; plan + apply each)."
  }

  assert {
    condition     = length(azuredevops_serviceendpoint_azurerm.layer) == 10 && length(azurerm_federated_identity_credential.azure_devops) == 10
    error_message = "Every identity needs one service connection and one federated credential."
  }

  assert {
    condition     = toset(keys(azuredevops_environment.layer)) == toset(["identity-prod", "platform-canary", "platform-prod", "vending-canary", "vending-prod"])
    error_message = "Unexpected Azure DevOps environments."
  }

  assert {
    condition     = toset(keys(azuredevops_check_approval.prod)) == toset(["identity-prod", "platform-prod", "vending-prod"])
    error_message = "Only prod environments require approval."
  }
}

run "state_accounts_one_per_layer" {
  command = plan

  assert {
    condition     = toset(keys(module.state_storage)) == toset(["bootstrap", "identity", "platform", "vending"])
    error_message = "Expected one state account per layer plus bootstrap."
  }

  assert {
    condition     = azurerm_resource_group.state["platform"].name == "rg-tfstate-platform-eus2-001"
    error_message = "State resource group naming does not follow ADR-0092."
  }

  assert {
    condition     = alltrue([for k, m in module.naming_state_account : length(m.storage_account) <= 24])
    error_message = "State storage account names exceed 24 characters."
  }
}

run "rights_follow_the_platform_rights_decision" {
  command = plan

  assert {
    condition     = toset(keys(azurerm_role_assignment.mg_contributor)) == toset(["platform-canary-apply", "platform-prod-apply"])
    error_message = "Only platform apply identities get management group contributor at the tenant root."
  }

  assert {
    condition     = toset(keys(azurerm_role_assignment.subscription_owner)) == toset(["platform-prod-apply/platform", "platform-canary-apply/canary"])
    error_message = "Platform prod owns sub-platform, platform canary owns sub-canary (ADR-0120)."
  }

  assert {
    condition     = toset(keys(azurerm_role_assignment.reader)) == toset(["platform-canary-plan", "platform-prod-plan", "vending-canary-plan", "vending-prod-plan"])
    error_message = "Reader at tenant root is for platform and vending plan identities only."
  }

  assert {
    condition     = length(azuread_app_role_assignment.graph) == 8
    error_message = "Expected 3 Graph permissions for identity apply, 3 for identity plan and Group.Read.All for each vending plan identity."
  }

  assert {
    condition = alltrue([
      contains(keys(azuread_app_role_assignment.graph), "vending-canary-plan/Group.Read.All"),
      contains(keys(azuread_app_role_assignment.graph), "vending-prod-plan/Group.Read.All"),
    ])
    error_message = "Vending plan identities read groups by name (ADR-0261)."
  }

  assert {
    condition     = toset(keys(azuredevops_service_principal_entitlement.vending)) == toset(["vending-canary-apply", "vending-prod-apply"])
    error_message = "Only vending apply identities are project administrators."
  }

  assert {
    condition     = toset(keys(azuredevops_service_principal_entitlement.vending_plan)) == toset(["vending-canary-plan", "vending-prod-plan"])
    error_message = "Vending plan identities join Azure DevOps as project readers (ADR-0261)."
  }

  assert {
    condition     = contains(azurerm_role_definition.mg_contributor.permissions[0].actions, "Microsoft.Network/register/action")
    error_message = "Platform apply registers Microsoft.Network at the AVNM management groups (ADR-0214)."
  }
}

run "pool_without_vnet_in_phase_1" {
  command = plan

  assert {
    condition     = azurerm_resource_group.devops.name == "rg-devops-eus2-001"
    error_message = "DevOps resource group naming is wrong."
  }

  assert {
    condition     = output.managed_devops_pool_name == "mdp-devops-eus2-001"
    error_message = "Unexpected pool name."
  }
}

# platform ADR-0126: the pool, its Dev Center and project live in sub-canary while sub-platform is a free trial; the
# DevOps spoke stays in sub-platform.
run "pool_lives_in_sub_canary_by_default" {
  command = plan

  assert {
    condition     = azurerm_resource_group.devops_pool.name == "rg-devops-pool-eus2-001" && azurerm_dev_center.this.resource_group_name == "rg-devops-pool-eus2-001"
    error_message = "The pool, Dev Center and project belong in rg-devops-pool-eus2-001."
  }

  assert {
    condition     = local.pool_subscription_id == var.subscription_ids.canary && azapi_resource_action.register_provider["Microsoft.DevOpsInfrastructure"].resource_id == "/subscriptions/${var.subscription_ids.canary}/providers/Microsoft.DevOpsInfrastructure"
    error_message = "By default the pool's providers are registered in sub-canary."
  }

  assert {
    condition     = azurerm_resource_group.devops.name == "rg-devops-eus2-001" && output.managed_devops_pool_name == "mdp-devops-eus2-001"
    error_message = "The DevOps spoke's resource group stays in sub-platform; the pool keeps its name (pipelines use it)."
  }
}

run "pool_moves_back_to_sub_platform_with_one_setting" {
  command = plan

  variables {
    managed_devops_pool = { subscription = "platform" }
  }

  assert {
    condition     = local.pool_subscription_id == var.subscription_ids.platform
    error_message = "subscription = platform puts the pool back in sub-platform."
  }
}

run "rejects_unknown_pool_subscription" {
  command = plan

  variables {
    managed_devops_pool = { subscription = "prod" }
  }

  expect_failures = [var.managed_devops_pool]
}

run "rejects_wrong_devops_spoke_size" {
  command = plan

  variables {
    devops_network = {
      address_space        = "10.100.4.0/24"
      agents_subnet_prefix = "10.100.4.0/25"
      pe_subnet_prefix     = "10.100.4.128/26"
    }
  }

  expect_failures = [var.devops_network]
}

run "pipelines_and_authorizations" {
  command = plan

  assert {
    condition     = toset(keys(azuredevops_build_definition.platform)) == toset(["zava-platform-ci", "identity", "platform", "vending", "drift"])
    error_message = "Expected the CI, identity, platform, vending and drift pipelines."
  }

  assert {
    condition     = length(azuredevops_variable_group.layer) == 5
    error_message = "Expected one variable group per layer environment."
  }

  assert {
    condition = toset(keys(azuredevops_pipeline_authorization.endpoint)) == toset([
      "identity/identity-prod-plan", "identity/identity-prod-apply",
      "platform/platform-canary-plan", "platform/platform-canary-apply", "platform/platform-prod-plan", "platform/platform-prod-apply",
      "vending/vending-canary-plan", "vending/vending-canary-apply", "vending/vending-prod-plan", "vending/vending-prod-apply",
      "drift/identity-prod-plan", "drift/platform-canary-plan", "drift/platform-prod-plan", "drift/vending-canary-plan", "drift/vending-prod-plan",
    ])
    error_message = "Pipelines must be authorized for exactly their service connections (drift: plan only)."
  }

  assert {
    condition     = toset(keys(azuredevops_pipeline_authorization.environment)) == toset(["identity/identity-prod", "platform/platform-canary", "platform/platform-prod", "vending/vending-canary", "vending/vending-prod"])
    error_message = "Only applying pipelines get environment access."
  }

  assert {
    condition     = length(azuredevops_branch_policy_build_validation.platform) == 0 && length(azuredevops_branch_policy_min_reviewers.platform) == 0
    error_message = "Branch policies stay off until the branches exist."
  }
}

run "branch_policies_when_enabled" {
  command = plan

  variables {
    enable_branch_policies = true
  }

  assert {
    condition     = length(azuredevops_branch_policy_build_validation.platform) == 8 && length(azuredevops_branch_policy_min_reviewers.platform) == 2
    error_message = "main and develop each get CI, identity, platform and vending validation and a reviewer policy."
  }
}
