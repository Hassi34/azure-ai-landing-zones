variable "workload" {
  description = "Short workload code used in every resource name (2-8 lowercase letters or digits); Zava: aigw (platform ADR-0058)."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{2,8}$", var.workload))
    error_message = "workload must be 2-8 lowercase letters or digits."
  }
}

variable "environment" {
  description = "Environment code used in every resource name: dev or prod (canary is accepted by the shared naming module)."
  type        = string

  validation {
    condition     = contains(["dev", "prod", "canary"], var.environment)
    error_message = "environment must be dev, prod or canary (zava-platform/modules/naming)."
  }
}

variable "location" {
  description = "Azure region of the gateway; only regions with an agreed short code (eastus2 = eus2, centralus = cus)."
  type        = string

  validation {
    condition     = contains(["eastus2", "centralus"], var.location)
    error_message = "location must be eastus2 or centralus (platform ADR-0022, ADR-0058)."
  }
}

variable "instance" {
  description = "Instance number of the non-unique names (001)."
  type        = number
  default     = 1
}

variable "subscription_id" {
  description = "Workload subscription ID; seeds the deterministic suffix of globally unique names."
  type        = string
}

variable "unique_seed" {
  description = "Suffix for globally unique names (4 lowercase letters or digits). null = the shared naming module's suffix (derived from subscription_id, workload, environment and location)."
  type        = string
  default     = null

  validation {
    condition     = var.unique_seed == null || can(regex("^[a-z0-9]{4}$", coalesce(var.unique_seed, "-")))
    error_message = "unique_seed must be 4 lowercase letters or digits."
  }
}

variable "foundry_instance_names" {
  description = "Explicit Foundry account names, one per instance (\"\" = generate aif-<workload>-<env>-<region>-<seed>[-<index>])."
  type        = list(string)
  default     = []
}

variable "name_overrides" {
  description = "Logical role => explicit name. Non-empty overrides win over generated names (keys: see the names output)."
  type        = map(string)
  default     = {}
}
