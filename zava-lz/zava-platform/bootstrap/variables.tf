variable "tenant_id" {
  type        = string
  description = "Entra tenant ID of Zava. Also the ID of the Tenant Root Group."
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "location" {
  type        = string
  description = "Region for bootstrap resources (platform ADR-0022)."
  default     = "eastus2"
}

variable "subscription_ids" {
  type = object({
    platform = string # sub-platform: management, connectivity, identity, security (platform ADR-0120)
    canary   = string # sub-canary
  })
  description = "Platform subscriptions (platform ADR-0019, ADR-0120). sub-platform is the free-trial subscription; sub-canary is created by hand."
  nullable    = false

  validation {
    condition = alltrue([
      for id in values(var.subscription_ids) :
      can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", id))
    ])
    error_message = "Every subscription ID must be a GUID."
  }
}

variable "azure_devops_organization_name" {
  type        = string
  description = "Name of the existing Azure DevOps organization (https://dev.azure.com/<name>)."
  nullable    = false
}

variable "azure_devops_project_name" {
  type        = string
  description = "Azure DevOps project created by bootstrap."
  default     = "zava"
}

variable "repositories" {
  type        = set(string)
  description = "Azure Repos repositories created by bootstrap (platform ADR-0090)."
  default = [
    "zava-platform",
    "zava-ai-platform",
    "zava-ai-gateway-config",
    "zava-agent-portal",
    "zava-staff-knowledge-assistant",
  ]
}

variable "approver_principal_name" {
  type        = string
  description = "User principal name of the person approving prod applies until Platform-Owners exists (platform ADR-0099). Keep it in the local, gitignored tfvars."
  nullable    = false
}

variable "devops_network" {
  type = object({
    address_space        = string
    agents_subnet_prefix = string
    pe_subnet_prefix     = string
  })
  description = "DevOps spoke addressing (platform ADR-0096, ADR-0082)."
  default = {
    address_space        = "10.100.4.0/22"
    agents_subnet_prefix = "10.100.4.0/24"
    pe_subnet_prefix     = "10.100.5.0/26"
  }

  validation {
    condition = (
      can(cidrhost(var.devops_network.address_space, 0)) &&
      endswith(var.devops_network.address_space, "/22") &&
      endswith(var.devops_network.agents_subnet_prefix, "/24") &&
      endswith(var.devops_network.pe_subnet_prefix, "/26")
    )
    error_message = "DevOps spoke must be a /22 with a /24 agent subnet and a /26 private endpoint subnet."
  }
}

variable "managed_devops_pool" {
  type = object({
    sku_name            = optional(string, "Standard_D2ads_v5")
    maximum_concurrency = optional(number, 2)
    image               = optional(string, "ubuntu-24.04/latest")
    subscription        = optional(string, "canary")
  })
  description = <<-EOT
    Managed DevOps Pool sizing (platform ADR-0095); standby agents are off.
    subscription: which of subscription_ids holds the pool, its Dev Center and project (platform ADR-0126). "canary"
    while sub-platform is a free trial: a trial gets no Managed DevOps Pools quota and can't request any. Set
    "platform" once sub-platform is pay-as-you-go and has quota; the next apply moves the pool back.
  EOT
  default     = {}

  validation {
    condition     = var.managed_devops_pool.maximum_concurrency >= 1 && var.managed_devops_pool.maximum_concurrency <= 10
    error_message = "maximum_concurrency must be between 1 and 10."
  }

  validation {
    condition     = contains(["platform", "canary"], var.managed_devops_pool.subscription)
    error_message = "managed_devops_pool.subscription must be platform or canary."
  }
}

variable "graph_permissions" {
  type = object({
    identity_apply = set(string)
    identity_plan  = set(string)
    vending_plan   = set(string)
  })
  description = "Microsoft Graph application permissions: identity layer (platform ADR-0098); vending's plan identities read groups by name (platform ADR-0261)."
  default = {
    identity_apply = ["Application.ReadWrite.OwnedBy", "Group.Create", "User.ReadBasic.All"]
    identity_plan  = ["Application.Read.All", "Group.Read.All", "User.ReadBasic.All"]
    vending_plan   = ["Group.Read.All"]
  }
}

variable "state_soft_delete_days" {
  type        = number
  description = "Blob and container soft-delete retention for state accounts."
  default     = 30
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
}

variable "enable_branch_policies" {
  type        = bool
  description = "Create build-validation and reviewer policies on main and develop of zava-platform. Set to true once both branches have been pushed (platform ADR-0116)."
  default     = false
}
