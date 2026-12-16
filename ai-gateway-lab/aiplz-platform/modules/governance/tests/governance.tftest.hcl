# modules/governance: ADR-036 assignments and the ADR-021 budget.
#   terraform init -backend=false && terraform test

mock_provider "azurerm" {
  override_during = plan
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000002"
  platform_ai_resource_group_ids = [
    "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-dev-eus2",
    "/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-aiplz-ai-prod-eus2",
  ]
  budget = {
    name   = "budget-aiplz-subscription"
    amount = 150
  }
}

# Apply (mocked): the start date is read at apply time, so a plan only knows it as "known after apply".
run "budget_starts_in_the_month_it_is_created" {
  command = apply

  override_resource {
    target = azurerm_policy_definition.foundry_only_outside_platform
    values = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000002/providers/Microsoft.Authorization/policyDefinitions/aiplz-foundry-only-outside-platform"
    }
  }

  assert {
    condition     = azurerm_consumption_budget_subscription.this.time_period[0].start_date == formatdate("YYYY-MM-01'T'00:00:00Z", timestamp())
    error_message = "The budget starts on the first day of the month it is created in (Azure refuses an earlier month)."
  }
}

run "adr_036_assignments" {
  command = plan

  assert {
    condition = { for k, a in azurerm_subscription_policy_assignment.this : k => element(split("/", a.policy_definition_id), 4) if k != "aiplz-deny-ai-accounts-outside-platform" } == {
      "aiplz-deny-ai-public-access"   = "037eea7a-bd0a-46c5-9a66-03aea78705d3"
      "aiplz-deny-ai-key-access"      = "71ef260a-8f18-47b7-abcb-62d0673d94dc"
      "aiplz-allowed-locations"       = "e56962a6-4747-49cd-b67b-bf8b01975c4c"
      "aiplz-audit-apim-private-link" = "37ccbf90-57ed-4a86-b246-cece8ed746fe"
      "aiplz-deny-model-deployments"  = "6c112d4e-5bc7-47ae-a041-ea2d9dccd749"
      "aiplz-deny-ml-workspaces"      = "6c112d4e-5bc7-47ae-a041-ea2d9dccd749"
    }
    error_message = "The built-in definitions of ADR-036 (Not allowed resource types twice: deployments outside the platform, ML workspaces)."
  }

  assert {
    condition = (
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-deny-ai-public-access"].parameters).effect.value == "Deny" &&
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-deny-ai-key-access"].parameters).effect.value == "Deny" &&
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-audit-apim-private-link"].parameters).effect.value == "Audit" &&
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-allowed-locations"].parameters).listOfAllowedLocations.value == ["eastus2"]
    )
    error_message = "Deny for AI Services public and key access, Audit for APIM private link, eastus2 only."
  }

  assert {
    condition     = alltrue([for a in azurerm_subscription_policy_assignment.this : a.enforce && length(a.non_compliance_message) == 1 && a.subscription_id == "/subscriptions/00000000-0000-0000-0000-000000000002"])
    error_message = "Every assignment is enforced at subscription scope and explains itself."
  }
}

# Models only through the gateway (ADR-036, ADR-050).
run "models_only_through_the_gateway" {
  command = plan

  assert {
    condition = (
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-deny-model-deployments"].parameters).listOfResourceTypesNotAllowed.value == ["Microsoft.CognitiveServices/accounts/deployments"] &&
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-deny-model-deployments"].parameters).effect.value == "Deny" &&
      toset(azurerm_subscription_policy_assignment.this["aiplz-deny-model-deployments"].not_scopes) == toset(var.platform_ai_resource_group_ids)
    )
    error_message = "Model deployments are denied everywhere but the platform's AI services resource groups."
  }
  assert {
    condition = (
      jsondecode(azurerm_policy_definition.foundry_only_outside_platform.policy_rule).if.allOf[0] == { field = "type", equals = "Microsoft.CognitiveServices/accounts" } &&
      jsondecode(azurerm_policy_definition.foundry_only_outside_platform.policy_rule).if.allOf[1] == { field = "kind", notEquals = "AIServices" } &&
      jsondecode(azurerm_policy_definition.foundry_only_outside_platform.policy_rule).then.effect == "Deny" &&
      azurerm_subscription_policy_assignment.this["aiplz-deny-ai-accounts-outside-platform"].parameters == null &&
      toset(azurerm_subscription_policy_assignment.this["aiplz-deny-ai-accounts-outside-platform"].not_scopes) == toset(var.platform_ai_resource_group_ids)
    )
    error_message = "Outside the platform's AI services resource groups only Foundry resources (kind AIServices) may exist (custom definition)."
  }
  assert {
    condition = (
      jsondecode(azurerm_subscription_policy_assignment.this["aiplz-deny-ml-workspaces"].parameters).listOfResourceTypesNotAllowed.value == ["Microsoft.MachineLearningServices/workspaces"] &&
      length(azurerm_subscription_policy_assignment.this["aiplz-deny-ml-workspaces"].not_scopes) == 0
    )
    error_message = "No Azure Machine Learning workspace (classic hub or project) anywhere: new Microsoft Foundry only."
  }
}

run "rejects_a_resource_group_that_is_not_the_platform_ai_one" {
  command = plan

  variables {
    platform_ai_resource_group_ids = ["/subscriptions/00000000-0000-0000-0000-000000000002/resourceGroups/rg-agent-sta-dev-eus2"]
  }

  expect_failures = [var.platform_ai_resource_group_ids]
}

run "budget_alerts_go_to_owners" {
  command = plan

  assert {
    condition = (
      azurerm_consumption_budget_subscription.this.amount == 150 &&
      length([for n in azurerm_consumption_budget_subscription.this.notification : n if n.threshold_type == "Actual"]) == 3 &&
      length([for n in azurerm_consumption_budget_subscription.this.notification : n if n.threshold_type == "Forecasted" && n.threshold == 100]) == 1
    )
    error_message = "$150 with Actual 50/80/100 % and Forecasted 100 %."
  }

  assert {
    condition     = alltrue([for n in azurerm_consumption_budget_subscription.this.notification : n.contact_roles == tolist(["Owner"]) && length(coalesce(n.contact_emails, [])) == 0])
    error_message = "Notifications go to the Owner role only, never to an e-mail address in code."
  }
}

run "what_if_mode" {
  command = plan

  variables {
    policy_enforcement = false
  }

  assert {
    condition     = alltrue([for a in azurerm_subscription_policy_assignment.this : !a.enforce])
    error_message = "policy_enforcement = false sets DoNotEnforce."
  }
}
