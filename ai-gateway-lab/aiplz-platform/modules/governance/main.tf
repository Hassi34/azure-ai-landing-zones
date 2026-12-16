# =============================================================================
# governance: subscription-wide guardrails (ADR-036) and the budget (ADR-021). Built-in policy definitions wherever
# one fits exactly, one custom definition where none does (Learn, "Built-in policy definitions for Foundry Tools":
# nothing restricts where deployments live or which account kinds exist).
# Azure Policy cannot deny public access on an APIM gateway (no built-in, and v2 must be created open), so the
# two-pass close (ADR-035) and test T9 carry that; the APIM private-link policy only audits.
#
# Models only through the gateway (ADR-036, ADR-050): no model deployment and no AI account other than a Foundry
# resource outside the platform's AI services resource groups, and no Azure Machine Learning workspace (classic
# Foundry hubs and projects, online endpoints) anywhere: new Microsoft Foundry only. A landing zone's Foundry resource
# can host prompt agents and nothing that answers a model call itself.
# =============================================================================

locals {
  subscription_scope = "/subscriptions/${var.subscription_id}"
  builtin            = "/providers/Microsoft.Authorization/policyDefinitions"
  not_allowed_types  = "${local.builtin}/6c112d4e-5bc7-47ae-a041-ea2d9dccd749" # Not allowed resource types (mode All)

  policy_assignments = {
    "aiplz-deny-ai-public-access" = {
      display_name   = "AI Services must not allow public network access (ADR-036)"
      definition_id  = "${local.builtin}/037eea7a-bd0a-46c5-9a66-03aea78705d3" # Azure AI Services resources should restrict network access
      parameters     = { effect = { value = "Deny" } }
      not_scopes     = []
      non_compliance = "AI Services accounts must disable public network access and be reached through a private endpoint (ADR-036, test T10)."
    }
    "aiplz-deny-ai-key-access" = {
      display_name   = "AI Services must disable key access (ADR-036)"
      definition_id  = "${local.builtin}/71ef260a-8f18-47b7-abcb-62d0673d94dc" # Azure AI Services resources should have key access disabled
      parameters     = { effect = { value = "Deny" } }
      not_scopes     = []
      non_compliance = "AI Services accounts must disable local (key) authentication: callers use Entra ID (ADR-008, ADR-036)."
    }
    "aiplz-allowed-locations" = {
      display_name   = "Allowed locations: ${join(", ", var.allowed_locations)} (ADR-036)"
      definition_id  = "${local.builtin}/e56962a6-4747-49cd-b67b-bf8b01975c4c" # Allowed locations
      parameters     = { listOfAllowedLocations = { value = var.allowed_locations } }
      not_scopes     = []
      non_compliance = "Resources must be created in ${join(", ", var.allowed_locations)} (ADR-036)."
    }
    "aiplz-audit-apim-private-link" = {
      display_name   = "Audit: API Management should use private link (ADR-036)"
      definition_id  = "${local.builtin}/37ccbf90-57ed-4a86-b246-cece8ed746fe" # [Preview] API Management services should use private link
      parameters     = { effect = { value = "Audit" } }
      not_scopes     = []
      non_compliance = "API Management services should be reached through a private endpoint (ADR-006); public access stays closed unless the Foundry entrance needs it (foundry_agents_enabled, ADR-035, ADR-050, test T9)."
    }
    # 1. Model deployments only in the platform: a deployment (Azure OpenAI, serverless or marketplace models) anywhere
    # else would answer model calls without the gateway. Child resources are evaluated in mode All (test T10).
    "aiplz-deny-model-deployments" = {
      display_name   = "Model deployments only in the platform's AI services resource groups (ADR-036)"
      definition_id  = local.not_allowed_types
      parameters     = { listOfResourceTypesNotAllowed = { value = ["Microsoft.CognitiveServices/accounts/deployments"] }, effect = { value = "Deny" } }
      not_scopes     = var.platform_ai_resource_group_ids
      non_compliance = "Model deployments belong to the platform's Foundry account (rg-aiplz-ai-<env>): apps and agents reach models through the AI gateway only (ADR-036, ADR-050, test T10)."
    }
    # 2. No other AI account outside the platform: an agent landing zone may have one Foundry resource (kind
    # AIServices) for its prompt agents, which rule 1 keeps model-free; never an OpenAI, Language, Vision or other kind.
    "aiplz-deny-ai-accounts-outside-platform" = {
      display_name   = "Outside the platform only Foundry resources (kind AIServices) may exist (ADR-036)"
      definition_id  = azurerm_policy_definition.foundry_only_outside_platform.id
      parameters     = {}
      not_scopes     = var.platform_ai_resource_group_ids
      non_compliance = "Outside rg-aiplz-ai-<env> the only allowed AI account is a Foundry resource (kind AIServices) for prompt agents, which calls models through the gateway (ADR-036, ADR-050)."
    }
    # 3. New Microsoft Foundry only: no Azure Machine Learning workspace (classic Foundry hubs and hub-based projects,
    # managed online endpoints) anywhere in the subscription.
    "aiplz-deny-ml-workspaces" = {
      display_name   = "No Azure Machine Learning workspaces: new Microsoft Foundry only (ADR-036)"
      definition_id  = local.not_allowed_types
      parameters     = { listOfResourceTypesNotAllowed = { value = ["Microsoft.MachineLearningServices/workspaces"] }, effect = { value = "Deny" } }
      not_scopes     = []
      non_compliance = "Classic Foundry hubs, hub-based projects and Azure Machine Learning workspaces are not allowed: use a Foundry resource and Foundry projects (ADR-036, ADR-050)."
    }
  }
}

# No built-in restricts the kinds of Cognitive Services accounts (Learn, "Built-in policy definitions for Foundry
# Tools"), so this one is custom, at subscription scope (Resource Policy Contributor covers definitions too, ADR-030).
resource "azurerm_policy_definition" "foundry_only_outside_platform" {
  name         = "aiplz-deny-ai-accounts-other-than-foundry"
  display_name = "Deny Cognitive Services accounts other than Foundry resources (kind AIServices)"
  description  = "AI gateway lab guardrail (ADR-036, ADR-050): assigned outside the platform's AI services resource groups, so a landing zone's only AI account is its Foundry resource for prompt agents."
  policy_type  = "Custom"
  mode         = "All"

  metadata = jsonencode({ category = "Cognitive Services", version = "1.0.0" })

  policy_rule = jsonencode({
    "if" = {
      allOf = [
        { field = "type", equals = "Microsoft.CognitiveServices/accounts" },
        { field = "kind", notEquals = "AIServices" },
      ]
    }
    "then" = { effect = "Deny" }
  })
}

resource "azurerm_subscription_policy_assignment" "this" {
  for_each = local.policy_assignments

  name                 = each.key
  display_name         = each.value.display_name
  description          = "AI gateway lab guardrail, assigned by aiplz-platform/stacks/governance."
  subscription_id      = local.subscription_scope
  policy_definition_id = each.value.definition_id
  parameters           = length(each.value.parameters) > 0 ? jsonencode(each.value.parameters) : null
  not_scopes           = each.value.not_scopes
  enforce              = var.policy_enforcement

  non_compliance_message {
    content = each.value.non_compliance
  }
}

resource "azurerm_consumption_budget_subscription" "this" {
  name            = var.budget.name
  subscription_id = local.subscription_scope
  amount          = var.budget.amount
  time_grain      = "Monthly"

  # Azure refuses a monthly budget that starts before the current month, so the start is never a fixed date: it is
  # the first day of the month in which the apply creates (or re-creates) the budget. timestamp() is read at apply
  # time, so a plan saved on the last day of a month and approved after midnight still starts in the right month.
  # scripts/tests/test_no_fixed_dates.py keeps fixed timestamps out of the Terraform code.
  time_period {
    start_date = formatdate("YYYY-MM-01'T'00:00:00Z", timestamp())
  }

  # Alerts notify; they never stop anything (guide page 10).
  dynamic "notification" {
    for_each = toset(var.budget.actual_thresholds)
    content {
      enabled        = true
      threshold      = notification.value
      threshold_type = "Actual"
      operator       = "GreaterThanOrEqualTo"
      contact_roles  = var.budget.contact_roles
    }
  }

  dynamic "notification" {
    for_each = toset(var.budget.forecast_thresholds)
    content {
      enabled        = true
      threshold      = notification.value
      threshold_type = "Forecasted"
      operator       = "GreaterThanOrEqualTo"
      contact_roles  = var.budget.contact_roles
    }
  }

  # The start date counts only at creation (later plans must not update or replace the budget), and Azure sets the end
  # date (ten years on), which a later plan must not try to clear.
  lifecycle {
    ignore_changes = [time_period]
  }
}
