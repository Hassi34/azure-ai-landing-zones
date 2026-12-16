variable "workload" {
  type        = string
  description = "Workload code, e.g. `hub`, `mgmt`, `devops`, `aigw`, `ska`, `portal`, `tfstate-platform`."
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9]+(-[a-z0-9]+)*$", var.workload))
    error_message = "workload must be lower-case letters/digits, optionally separated by single hyphens."
  }
}

variable "environment" {
  type        = string
  description = "Environment code (`dev`, `prod`, `canary`). Null for single-purpose resources (platform ADR-0081)."
  default     = null

  validation {
    condition     = var.environment == null || contains(["dev", "prod", "canary"], coalesce(var.environment, "x"))
    error_message = "environment must be dev, prod, canary or null."
  }
}

variable "location" {
  type        = string
  description = "Azure region name. Only regions with an agreed code are allowed (platform ADR-0058)."
  nullable    = false

  validation {
    condition     = contains(["eastus2", "centralus"], var.location)
    error_message = "location must be eastus2 or centralus."
  }
}

variable "instance" {
  type        = number
  description = "Instance number, rendered as three digits."
  default     = 1

  validation {
    condition     = var.instance >= 1 && var.instance <= 999 && floor(var.instance) == var.instance
    error_message = "instance must be a whole number between 1 and 999."
  }
}

variable "unique_seed" {
  type        = string
  description = "Seed for the deterministic suffix of globally unique names (use the subscription ID)."
  default     = ""
}
