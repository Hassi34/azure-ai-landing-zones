# Mandatory healthcare tag set (platform ADR-0021). Policy denies subscriptions and resource groups
# without these tags and inherits them onto resources.

terraform {
  required_version = "~> 1.14"
}

variable "owner" {
  type        = string
  description = "Owning group name (no personal data), e.g. Platform-Owners."
  nullable    = false
}

variable "cost_center" {
  type        = string
  description = "Cost center code (platform, ai-platform, clinical-apps)."
  nullable    = false

  validation {
    condition     = contains(["platform", "ai-platform", "clinical-apps"], var.cost_center)
    error_message = "cost_center must be platform, ai-platform or clinical-apps."
  }
}

variable "environment" {
  type        = string
  description = "Environment (dev, prod, canary, shared)."
  nullable    = false

  validation {
    condition     = contains(["dev", "prod", "canary", "shared"], var.environment)
    error_message = "environment must be dev, prod, canary or shared."
  }
}

variable "application" {
  type        = string
  description = "Application or layer name."
  nullable    = false
}

variable "data_classification" {
  type        = string
  description = "Public, Internal, Confidential or PHI."
  nullable    = false

  validation {
    condition     = contains(["Public", "Internal", "Confidential", "PHI"], var.data_classification)
    error_message = "data_classification must be Public, Internal, Confidential or PHI."
  }
}

variable "criticality" {
  type        = string
  description = "Tier0 to Tier3 (platform ADR-0063)."
  nullable    = false

  validation {
    condition     = contains(["Tier0", "Tier1", "Tier2", "Tier3"], var.criticality)
    error_message = "criticality must be Tier0, Tier1, Tier2 or Tier3."
  }
}

variable "compliance_scope" {
  type        = string
  description = "Compliance scope."
  default     = "HIPAA"
}

variable "managed_by" {
  type        = string
  description = "Repository and folder that manages the resource, e.g. zava-platform/bootstrap."
  nullable    = false
}

variable "additional_tags" {
  type        = map(string)
  description = "Extra tags merged after the mandatory set (cannot override it)."
  default     = {}
}

output "tags" {
  description = "Tag map to apply to every resource."
  value = merge(var.additional_tags, {
    Owner              = var.owner
    CostCenter         = var.cost_center
    Environment        = var.environment
    Application        = var.application
    DataClassification = var.data_classification
    Criticality        = var.criticality
    ComplianceScope    = var.compliance_scope
    ManagedBy          = var.managed_by
  })
}
