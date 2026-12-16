variable "subscription_id" {
  type        = string
  description = "Subscription the budget and the anomaly alert apply to (GUID, not the resource ID)."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.subscription_id))
    error_message = "subscription_id must be a lower-case GUID."
  }
}

variable "amount" {
  type        = number
  description = "Budget amount per time grain, in the billing currency (USD for Zava; amounts in platform ADR-0078)."
  nullable    = false

  validation {
    condition     = var.amount > 0
    error_message = "amount must be greater than zero."
  }
}

variable "name" {
  type        = string
  description = "Budget name, unique within the subscription."
  default     = "budget-monthly"
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_-]{1,63}$", var.name))
    error_message = "name may contain letters, digits, '-' and '_' (max 63 characters)."
  }
}

variable "time_grain" {
  type        = string
  description = "Budget reset period."
  default     = "Monthly"
  nullable    = false

  validation {
    condition     = contains(["Monthly", "Quarterly", "Annually"], var.time_grain)
    error_message = "time_grain must be Monthly, Quarterly or Annually."
  }
}

variable "start_date" {
  type        = string
  description = "First day of the budget (YYYY-MM-01). Null: the first day of the month in which the budget is created (fixed afterwards)."
  default     = null

  validation {
    condition     = var.start_date == null || can(regex("^[0-9]{4}-[0-9]{2}-01$", coalesce(var.start_date, "x")))
    error_message = "start_date must be the first day of a month, formatted YYYY-MM-01."
  }
}

variable "end_date" {
  type        = string
  description = "Last day of the budget (YYYY-MM-DD). Null: Azure's default of ten years after the start date."
  default     = null

  validation {
    condition     = var.end_date == null || can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}$", coalesce(var.end_date, "x")))
    error_message = "end_date must be formatted YYYY-MM-DD."
  }
}

variable "actual_thresholds" {
  type        = list(number)
  description = "Percentages of the budget at which actual cost triggers an alert (platform ADR-0062)."
  default     = [50, 80, 100]
  nullable    = false

  validation {
    condition     = alltrue([for t in var.actual_thresholds : t > 0 && t <= 1000])
    error_message = "Thresholds must be between 0 and 1000 percent."
  }
}

variable "forecast_thresholds" {
  type        = list(number)
  description = "Percentages of the budget at which forecast cost triggers an alert."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for t in var.forecast_thresholds : t > 0 && t <= 1000])
    error_message = "Thresholds must be between 0 and 1000 percent."
  }

  validation {
    condition     = length(distinct(var.actual_thresholds)) + length(distinct(var.forecast_thresholds)) <= 5
    error_message = "Azure allows at most five notifications per budget (actual and forecast together)."
  }
}

variable "contact_emails" {
  type        = list(string)
  description = "Email addresses notified by the budget and the anomaly alert."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for e in var.contact_emails : can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", e))])
    error_message = "contact_emails must contain email addresses."
  }
}

variable "contact_roles" {
  type        = list(string)
  description = "Azure roles on the subscription whose holders are notified (the ALZ Deploy-Budget policy uses Owner and Contributor)."
  default     = ["Owner"]
  nullable    = false
}

variable "contact_groups" {
  type        = list(string)
  description = "Resource IDs of action groups notified by the budget."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for g in var.contact_groups : can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft.Insights/actionGroups/[^/]+$", g))])
    error_message = "contact_groups must be action group resource IDs."
  }

  validation {
    condition     = length(var.contact_emails) + length(var.contact_roles) + length(var.contact_groups) > 0
    error_message = "The budget needs at least one recipient: contact_emails, contact_roles or contact_groups."
  }
}

variable "anomaly_alert" {
  type = object({
    enabled      = optional(bool, true)
    name         = optional(string, "anomaly-daily")
    display_name = optional(string)
    emails       = optional(list(string))
    end_date     = optional(string)
  })
  description = <<-EOT
    Daily cost anomaly alert on the subscription (Cost Management InsightAlert).
    - `emails`: recipients; defaults to `contact_emails`. Anomaly alerts only support email.
    - `end_date`: YYYY-MM-DD; defaults to five years after the alert is created.
  EOT
  default     = {}
  nullable    = false

  validation {
    condition     = !var.anomaly_alert.enabled || length(var.anomaly_alert.emails != null ? var.anomaly_alert.emails : var.contact_emails) > 0
    error_message = "The anomaly alert needs at least one email address (anomaly_alert.emails or contact_emails)."
  }

  validation {
    condition     = can(regex("^[A-Za-z0-9_-]{1,63}$", var.anomaly_alert.name))
    error_message = "anomaly_alert.name may contain letters, digits, '-' and '_' (max 63 characters)."
  }

  validation {
    condition     = var.anomaly_alert.end_date == null || can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}$", coalesce(var.anomaly_alert.end_date, "x")))
    error_message = "anomaly_alert.end_date must be formatted YYYY-MM-DD."
  }
}
