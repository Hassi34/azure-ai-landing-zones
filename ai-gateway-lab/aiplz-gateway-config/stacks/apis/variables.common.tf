# =============================================================================
# Common inputs: IDENTICAL in every environment-scoped root of the lab (brief 5.11; AI Citadel's
# check-common-vars rule, enforced here by scripts/check_repo_rules.sh). Pipelines always pass them as
# TF_VAR_* from the variable groups vg-aiplz-common and vg-aiplz-<env>.
# =============================================================================

variable "subscription_id" {
  description = "Subscription of the lab (sub-platform). Also seeds the naming suffix."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "tenant_id" {
  description = "Entra tenant of the lab."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "environment" {
  description = "dev or prod."
  type        = string
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  description = "Azure region (programmatic name)."
  type        = string
  default     = "eastus2"
  nullable    = false
}

variable "name_suffix" {
  description = "Override of the naming suffix of globally unique names. Null = derived from subscription_id (naming module)."
  type        = string
  default     = null

  validation {
    condition     = var.name_suffix == null || can(regex("^[a-z0-9]{4,6}$", coalesce(var.name_suffix, "x")))
    error_message = "name_suffix must be 4-6 lowercase letters or digits, or null."
  }
}

variable "extra_tags" {
  description = "Tags added to every taggable resource. The lab's required tags (workload, env, owner, repo, managed_by, data_classification, cost_center) cannot be overridden."
  type        = map(string)
  default     = {}
  nullable    = false
}
