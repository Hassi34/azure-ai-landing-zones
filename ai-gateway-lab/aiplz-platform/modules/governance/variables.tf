variable "subscription_id" {
  description = "Subscription the guardrails and the budget apply to (sub-platform)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "allowed_locations" {
  description = "Regions resources may be created in (Allowed locations policy; resources in the 'global' region are excluded by the definition)."
  type        = list(string)
  default     = ["eastus2"]
  nullable    = false

  validation {
    condition     = length(var.allowed_locations) > 0 && alltrue([for l in var.allowed_locations : can(regex("^[a-z0-9]+$", l))])
    error_message = "allowed_locations must hold programmatic region names (for example eastus2)."
  }
}

variable "platform_ai_resource_group_ids" {
  description = "The platform's AI services resource groups of every environment (rg-aiplz-ai-<env>-eus2, modules/naming): the only places where model deployments and AI accounts other than Foundry resources may exist (notScopes of those two assignments, ADR-036)."
  type        = list(string)
  nullable    = false

  validation {
    condition     = length(var.platform_ai_resource_group_ids) >= 1 && alltrue([for id in var.platform_ai_resource_group_ids : can(regex("^/subscriptions/[0-9a-fA-F-]{36}/resourceGroups/rg-aiplz-ai-[a-z]+-[a-z0-9]+$", id))])
    error_message = "platform_ai_resource_group_ids must be resource group IDs of rg-aiplz-ai-<env>-<region>."
  }
}

variable "policy_enforcement" {
  description = "Enforce the policy effects (true). false = DoNotEnforce, for a what-if run without denying anything."
  type        = bool
  default     = true
  nullable    = false
}

variable "budget" {
  description = <<-EOT
    Subscription budget (ADR-021). Alerts go to the subscription's Owner role (contact_roles): no e-mail addresses in
    code. There is no start date to set: the budget starts on the first day of the month Azure creates it in (main.tf).
  EOT
  type = object({
    name                = string
    amount              = number
    actual_thresholds   = optional(list(number), [50, 80, 100])
    forecast_thresholds = optional(list(number), [100])
    contact_roles       = optional(list(string), ["Owner"])
  })
  nullable = false

  validation {
    condition     = var.budget.amount > 0
    error_message = "budget.amount must be positive."
  }

  validation {
    condition     = alltrue([for t in concat(var.budget.actual_thresholds, var.budget.forecast_thresholds) : t > 0 && t <= 1000])
    error_message = "Thresholds are percentages from 1 to 1000."
  }

  validation {
    condition     = length(var.budget.contact_roles) > 0
    error_message = "At least one contact role is needed (no e-mail addresses in code)."
  }
}
