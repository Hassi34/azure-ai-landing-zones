# stacks/governance: composition from the shared tfvars values (mocked, plan only).
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000002"
  tenant_id       = "00000000-0000-0000-0000-000000000001"
  budget_amount   = 150
}

run "shared_guardrails" {
  command = plan

  assert {
    condition = sort(keys(module.governance.policy_assignment_ids)) == tolist([
      "aiplz-allowed-locations", "aiplz-audit-apim-private-link", "aiplz-deny-ai-accounts-outside-platform", "aiplz-deny-ai-key-access",
      "aiplz-deny-ai-public-access", "aiplz-deny-ml-workspaces", "aiplz-deny-model-deployments",
    ])
    error_message = "The seven ADR-036 assignments."
  }

  assert {
    condition = local.platform_ai_resource_group_ids == [
      "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2",
      "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-prod-eus2",
    ]
    error_message = "The platform AI services resource groups of dev and prod come from the naming module."
  }

  assert {
    condition     = module.naming.shared.governance_budget == "budget-aiplz-subscription"
    error_message = "The budget is named by the naming contract."
  }

  assert {
    condition     = local.allowed_locations == tolist(["eastus2"])
    error_message = "Allowed locations default to the lab's region."
  }
}

run "explicit_allowed_locations" {
  command = plan

  variables {
    allowed_locations = ["eastus2", "centralus"]
  }

  assert {
    condition     = local.allowed_locations == tolist(["eastus2", "centralus"])
    error_message = "allowed_locations overrides the default."
  }
}
