# Not environment-scoped (brief §5.11): no `environment`. Pipelines also export TF_VAR_environment, which Terraform
# ignores for an undeclared variable.

variable "subscription_id" {
  description = "Subscription the guardrails and budget apply to (sub-platform)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "tenant_id" {
  description = "Entra tenant of the subscription."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "location" {
  description = "The lab's region; allowed_locations defaults to it."
  type        = string
  default     = "eastus2"
  nullable    = false
}

variable "name_suffix" {
  description = "Override of the global-name suffix (passed by every pipeline; the governance names do not use it)."
  type        = string
  default     = null
}

variable "allowed_locations" {
  description = "Regions the Allowed locations policy permits. Empty = [location]."
  type        = list(string)
  default     = []
  nullable    = false
}

variable "policy_enforcement" {
  description = "false = DoNotEnforce (what-if) for every assignment."
  type        = bool
  default     = true
  nullable    = false
}

variable "budget_amount" {
  description = "Monthly subscription budget in the billing currency (ADR-021: 150)."
  type        = number
  nullable    = false
}

variable "budget_actual_thresholds" {
  description = "Percentages of actual cost that notify (ADR-021: 50, 80, 100)."
  type        = list(number)
  default     = [50, 80, 100]
  nullable    = false
}

variable "budget_forecast_thresholds" {
  description = "Percentages of forecast cost that notify (ADR-021: 100)."
  type        = list(number)
  default     = [100]
  nullable    = false
}
