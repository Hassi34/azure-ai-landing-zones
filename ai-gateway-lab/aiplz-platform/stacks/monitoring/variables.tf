variable "log_analytics_retention_days" {
  description = "Retention of log-aiplz-<env>-eus2 (30 days is included in the price)."
  type        = number
  default     = 30
  nullable    = false
}

variable "action_group_enabled" {
  description = "Create ag-aiplz-<env>-eus2, notifying the subscription Owners by role. The lab's alerts are the budget's (off by default)."
  type        = bool
  default     = false
  nullable    = false
}

variable "showback_workbook_enabled" {
  description = "Create the FinOps showback workbook over App Insights (guide page 10)."
  type        = bool
  default     = true
  nullable    = false
}

variable "usage_pipeline_enabled" {
  description = <<-EOT
    Run the optional per-request usage pipeline (ADR-051): the Event Hubs namespace and its private endpoint, the usage
    ledger function (Flex Consumption) and AiplzUsage_CL in this workspace, plus the workbook's "Per-request usage"
    tab. Off in the lab (about $30 a month while on); the same value in this environment's network.tfvars and
    gateway.tfvars, and in aiplz-gateway-config's environments/<env>.
  EOT
  type        = bool
  default     = false
  nullable    = false
}

variable "usage_event_retention_days" {
  description = "How long the event hub keeps usage events the function has not read yet (1-7 days, included in Standard)."
  type        = number
  default     = 7
  nullable    = false
}

variable "usage_table_retention_days" {
  description = "Retention of AiplzUsage_CL (the ledger), interactive: 365 for a year of department charging."
  type        = number
  default     = 365
  nullable    = false
}
