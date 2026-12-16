variable "landing_zone" {
  type = object({
    name       = string
    workload   = string
    repository = string

    subscription = object({
      id                  = string
      display_name        = string
      management_group_id = string
    })

    tags = object({
      owner               = string
      cost_center         = string
      application         = string
      data_classification = string
      criticality         = string
    })

    budget = object({
      amount              = number
      actual_thresholds   = optional(list(number), [50, 80, 100])
      forecast_thresholds = optional(list(number), [])
    })

    resource_providers = optional(set(string), [])

    role_assignments = optional(list(object({
      group = string
      role  = string
    })), [])

    # Rights outside the landing zone's subscription; the vending root grants them (platform ADR-0123).
    access = optional(object({
      hub_ampls       = optional(bool, false)
      trace_workspace = optional(string)
    }), {})

    environments = map(object({
      criticality = optional(string)
      spoke = optional(object({
        ip_pool       = optional(string)
        address_space = optional(string)
        prefix_length = optional(number, 22)
      }))
      role_assignments = optional(list(object({
        group = string
        role  = string
      })), [])
    }))
  })
  description = <<-EOT
    One landing zone = one manually created subscription (platform ADR-0054, ADR-0087), read from
    `environments/<env>/landing-zones/<name>.yaml` (platform ADR-0251). See the vending README for the schema.
  EOT
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9]+(-[a-z0-9]+)*$", var.landing_zone.name))
    error_message = "name must be lower-case letters/digits separated by single hyphens."
  }

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,9}$", var.landing_zone.workload))
    error_message = "workload must be a short code (2-10 lower-case letters/digits), e.g. aigw, ska, portal (platform ADR-0058)."
  }

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.landing_zone.subscription.id))
    error_message = "subscription.id must be a lower-case GUID."
  }

  validation {
    condition     = can(regex("^sub-[a-z0-9]+(-[a-z0-9]+)*$", var.landing_zone.subscription.display_name))
    error_message = "subscription.display_name must follow sub-<workload>[-<env>] (platform ADR-0058, ADR-0081)."
  }

  validation {
    condition     = can(regex("^[A-Za-z0-9._()-]{1,90}$", var.landing_zone.subscription.management_group_id))
    error_message = "subscription.management_group_id must be a management group ID (not a resource ID)."
  }

  validation {
    condition     = var.landing_zone.budget.amount > 0
    error_message = "budget.amount must be greater than zero (amounts: platform ADR-0078)."
  }

  validation {
    condition     = length(var.landing_zone.environments) > 0 && alltrue([for env in keys(var.landing_zone.environments) : contains(["dev", "prod", "canary"], env)])
    error_message = "environments needs at least one of dev, prod, canary."
  }

  validation {
    condition = alltrue([
      for e in values(var.landing_zone.environments) :
      e.spoke == null || ((try(e.spoke.ip_pool, null) == null) != (try(e.spoke.address_space, null) == null))
    ])
    error_message = "Each spoke needs exactly one of ip_pool (AVNM IPAM pool key) or address_space (static CIDR)."
  }

  validation {
    condition = alltrue([
      for e in values(var.landing_zone.environments) :
      e.spoke == null || (try(e.spoke.prefix_length, 22) >= 20 && try(e.spoke.prefix_length, 22) <= 26)
    ])
    error_message = "spoke.prefix_length must be between /20 and /26 (standard spokes are /22, platform ADR-0035)."
  }

  validation {
    condition = alltrue([
      for e in values(var.landing_zone.environments) :
      try(e.spoke.ip_pool, null) == null || contains(keys(var.network.ip_pool_ids), try(e.spoke.ip_pool, ""))
    ])
    error_message = "spoke.ip_pool must be one of the IP pools in var.network.ip_pool_ids (non-prod, prod)."
  }

  validation {
    condition = alltrue([
      for r in concat(var.landing_zone.role_assignments, flatten([for e in values(var.landing_zone.environments) : e.role_assignments])) :
      contains(keys(var.group_object_ids), r.group)
    ])
    error_message = "Every role assignment group must be resolved in var.group_object_ids."
  }

  validation {
    # Single-environment landing zones assign environment roles at subscription scope too; a pair listed in
    # both places would create the same role assignment twice.
    condition = length(var.landing_zone.environments) > 1 || length(distinct(concat(
      [for r in var.landing_zone.role_assignments : "${r.group}/${r.role}"],
      flatten([for e in values(var.landing_zone.environments) : [for r in e.role_assignments : "${r.group}/${r.role}"]]),
      ))) == length(concat(
      var.landing_zone.role_assignments,
      flatten([for e in values(var.landing_zone.environments) : e.role_assignments]),
    ))
    error_message = "A group/role pair is listed twice for the same scope."
  }
}

variable "tenant_id" {
  type        = string
  description = "Entra tenant ID (service connections, variable groups)."
  nullable    = false
}

variable "location" {
  type        = string
  description = "Region for landing-zone resources (platform ADR-0022)."
  default     = "eastus2"
  nullable    = false
}

variable "network" {
  type = object({
    hub_virtual_network_id = string
    firewall_private_ip    = string
    dns_servers            = list(string)
    ip_pool_ids            = map(string)
  })
  description = "Platform network values resolved by the vending root from deterministic names (platform ADR-0080)."
  nullable    = false

  validation {
    condition     = can(cidrhost("${var.network.firewall_private_ip}/32", 0)) && alltrue([for ip in var.network.dns_servers : can(cidrhost("${ip}/32", 0))])
    error_message = "firewall_private_ip and dns_servers must be IPv4 addresses."
  }
}

variable "group_object_ids" {
  type        = map(string)
  description = "Entra group display name => object ID, looked up by the root (groups from identity/)."
  default     = {}
  nullable    = false
}

variable "azure_devops" {
  type = object({
    project_id   = string
    approver_ids = list(string)
  })
  description = "Azure DevOps project and the identity IDs that approve prod applies (platform ADR-0099)."
  nullable    = false
}

variable "cost_alert_emails" {
  type        = list(string)
  description = "Recipients of budget and cost anomaly alerts besides subscription Owners (platform ADR-0062, ADR-0256)."
  nullable    = false
}

variable "resource_providers" {
  type        = set(string)
  description = "Resource providers registered in every landing-zone subscription; the definition adds its own."
  default     = []
  nullable    = false
}

variable "managed_by" {
  type        = string
  description = "ManagedBy tag value."
  default     = "zava-platform/vending"
  nullable    = false
}

variable "state_soft_delete_days" {
  type        = number
  description = "Blob and container soft-delete retention for the state account."
  default     = 30
  nullable    = false
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
  nullable    = false
}

variable "plan_reader_role_guid" {
  type        = string
  description = "GUID of the landing-zone plan reader custom role from platform/governance (platform ADR-0123). null = built-in Reader."
  default     = null
}
