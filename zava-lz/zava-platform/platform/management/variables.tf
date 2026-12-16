# --- Common platform variables (../environments/<env>/platform.tfvars) -----------------------------

variable "environment" {
  type        = string
  description = "Platform environment. Management resources exist once and serve both trees (platform ADR-0202), so only prod is valid."
  nullable    = false

  validation {
    condition     = var.environment == "prod"
    error_message = "The management root is deployed in prod only; canary landing zones use the shared workspace (platform ADR-0202)."
  }
}

variable "location" {
  type        = string
  description = "Primary region (platform ADR-0022)."
  default     = "eastus2"
}

variable "subscription_ids" {
  type = object({
    platform = string # sub-platform: management, connectivity and identity together (platform ADR-0120)
  })
  description = "Platform subscription (ALZ single-platform-subscription pattern, platform ADR-0120)."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.subscription_ids.platform))
    error_message = "subscription_ids.platform must be a lower-case GUID — fill in platform/environments/<env>/platform.tfvars."
  }
}

# --- Log Analytics -----------------------------------------------------------------------------------

variable "log_analytics" {
  type = object({
    retention_in_days          = optional(number, 90)   # platform ADR-0045
    daily_quota_gb             = optional(number, 1)    # lab cost guard (platform ADR-0210); -1 = no cap
    internet_ingestion_enabled = optional(bool, true)   # Open until every resource joins the AMPLS (ADR-0071)
    internet_query_enabled     = optional(bool, true)   # stays Open: gateway usage export (ADR-0046)
    audit_total_retention_days = optional(number, 2191) # six years (platform ADR-0072)
  })
  description = "Central workspace settings."
  default     = {}

  validation {
    condition     = var.log_analytics.retention_in_days >= 30 && var.log_analytics.retention_in_days <= 730
    error_message = "Interactive retention must be 30–730 days."
  }

  validation {
    condition     = contains([1095, 1460, 1826, 2191, 2556, 2922, 3288, 3653, 4018, 4383], var.log_analytics.audit_total_retention_days)
    error_message = "Long-term retention must be a whole number of years (1095, 1460, 1826, 2191, ... days)."
  }
}

variable "audit_tables" {
  type        = set(string)
  description = "Tables kept for the audit period (platform ADR-0072): activity log, Entra audit log, Key Vault audit, APIM gateway logs, firewall logs. The gateway's custom usage table is added here when it exists."
  default = [
    "AzureActivity",
    "AuditLogs",
    "AKVAuditLogs",
    "AzureDiagnostics",
    "ApiManagementGatewayLogs",
    "AZFWApplicationRule",
    "AZFWNetworkRule",
    "AZFWNatRule",
    "AZFWThreatIntel",
  ]
}

variable "enable_entra_audit_export" {
  type        = bool
  description = "Send Entra ID AuditLogs to the central workspace (tenant diagnostic setting). Only set true if the apply identity has the Entra Security Administrator role; otherwise an administrator creates the setting by hand and Terraform leaves it alone (platform ADR-0211)."
  default     = false
}

# --- Alerts and budgets ------------------------------------------------------------------------------

variable "alert_email_addresses" {
  type        = list(string)
  description = "Shared mailboxes for platform alerts, budget and cost anomaly mails (no personal addresses)."
  default     = []
}

variable "budget_amount" {
  type        = number
  description = "Monthly budget in USD for sub-platform (platform ADR-0062, ADR-0078, ADR-0120: the four former platform budgets added up)."
  default     = 420
}

variable "budget_start_date" {
  type        = string
  description = "First day of the first budget month (RFC 3339)."
  default     = "2026-12-01T00:00:00Z"
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
}
