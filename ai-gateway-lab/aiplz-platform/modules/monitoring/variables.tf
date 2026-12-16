variable "resource_group_name" {
  description = "Existing monitoring resource group (created by bootstrap)."
  type        = string
  nullable    = false
}

variable "location" {
  description = "Azure region."
  type        = string
  nullable    = false
}

variable "log_analytics_workspace_name" {
  description = "Name of the Log Analytics workspace (modules/naming: platform.log_analytics_workspace)."
  type        = string
  nullable    = false
}

variable "application_insights_name" {
  description = "Name of the workspace-based App Insights component (modules/naming: platform.application_insights)."
  type        = string
  nullable    = false
}

variable "retention_in_days" {
  description = "Log Analytics retention (30 days is included in the PerGB2018 price)."
  type        = number
  default     = 30
  nullable    = false

  validation {
    condition     = var.retention_in_days >= 30 && var.retention_in_days <= 730 && floor(var.retention_in_days) == var.retention_in_days
    error_message = "retention_in_days must be a whole number from 30 to 730."
  }
}

variable "action_group" {
  description = "Optional action group that notifies the subscription Owners by Azure role (no e-mail addresses in code). null = none."
  type = object({
    name       = string
    short_name = string
  })
  default = null

  validation {
    condition     = var.action_group == null || try(length(var.action_group.short_name) >= 1 && length(var.action_group.short_name) <= 12, false)
    error_message = "action_group.short_name must be 1-12 characters."
  }
}

variable "showback_workbook" {
  description = "The FinOps showback workbook over App Insights (guide page 10). null = none."
  type = object({
    display_name = string
  })
  default = {
    display_name = "AI gateway showback"
  }
}

variable "usage_ledger_table" {
  description = "The usage pipeline's ledger table in this workspace (AiplzUsage_CL, ADR-051): the showback workbook gets a \"Per-request usage\" tab over it. null = the pipeline is off, no tab."
  type        = string
  default     = null

  validation {
    condition     = var.usage_ledger_table == null || can(regex("^[A-Za-z][A-Za-z0-9_]*_CL$", coalesce(var.usage_ledger_table, "x")))
    error_message = "usage_ledger_table must be a custom table name (<name>_CL)."
  }
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}
