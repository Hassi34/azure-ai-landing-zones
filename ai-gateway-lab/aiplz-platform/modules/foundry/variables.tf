variable "name" {
  description = "Name of the Foundry (AIServices) account (modules/naming: platform.foundry_account; globally unique)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$", var.name))
    error_message = "name must be 3-64 lowercase letters, digits or hyphens (it is also the custom subdomain)."
  }
}

variable "resource_group_name" {
  description = "Existing AI services resource group (created by bootstrap)."
  type        = string
  nullable    = false
}

variable "location" {
  description = "Azure region of the account and its private endpoint."
  type        = string
  nullable    = false
}

variable "deployments" {
  description = <<-EOT
    Deployment name => model deployment. capacity is in thousands of tokens per minute (100 = 100K TPM) and must fit
    the subscription's quota (data.py QUOTA). The deployment name is what callers put in the URL.
  EOT
  type = map(object({
    model_name             = string
    model_version          = string
    model_format           = optional(string, "OpenAI")
    sku_name               = string
    capacity               = number
    rai_policy_name        = optional(string, "Microsoft.DefaultV2")
    version_upgrade_option = optional(string, "OnceCurrentVersionExpired")
  }))
  nullable = false

  validation {
    condition     = length(var.deployments) > 0
    error_message = "At least one deployment is needed."
  }

  validation {
    condition     = alltrue([for d in values(var.deployments) : contains(["GlobalStandard", "DataZoneStandard", "Standard"], d.sku_name)])
    error_message = "sku_name must be GlobalStandard, DataZoneStandard or Standard (no provisioned or batch deployments in the lab)."
  }

  validation {
    condition     = alltrue([for d in values(var.deployments) : d.capacity >= 1 && floor(d.capacity) == d.capacity])
    error_message = "capacity must be a positive whole number (thousands of TPM)."
  }

  validation {
    condition     = alltrue([for d in values(var.deployments) : contains(["OnceCurrentVersionExpired", "OnceNewDefaultVersionAvailable", "NoAutoUpgrade"], d.version_upgrade_option)])
    error_message = "version_upgrade_option must be OnceCurrentVersionExpired, OnceNewDefaultVersionAvailable or NoAutoUpgrade."
  }
}

variable "private_endpoint" {
  description = <<-EOT
    The account's private endpoint in the hub's snet-pe (subresource "account"): name, subnet, the three Foundry DNS
    zones (cognitiveservices, openai, services.ai) in one zone group, and the ASG nsg-pe rule 110 targets.
  EOT
  type = object({
    name                          = string
    subnet_id                     = string
    private_dns_zone_ids          = list(string)
    application_security_group_id = string
  })
  nullable = false

  validation {
    condition = toset([for id in var.private_endpoint.private_dns_zone_ids : lower(element(split("/", id), length(split("/", id)) - 1))]) == toset([
      "privatelink.cognitiveservices.azure.com", "privatelink.openai.azure.com", "privatelink.services.ai.azure.com",
    ])
    error_message = "private_dns_zone_ids must be exactly the three Foundry zones: privatelink.cognitiveservices.azure.com, privatelink.openai.azure.com, privatelink.services.ai.azure.com."
  }

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.Network/applicationSecurityGroups/[^/]+$", var.private_endpoint.application_security_group_id))
    error_message = "application_security_group_id must be the resource ID of an application security group."
  }
}

variable "log_analytics_workspace_id" {
  description = "Workspace for the account's diagnostic setting."
  type        = string
  nullable    = false
}

variable "diagnostic_log_category_groups" {
  description = "Log category groups sent to Log Analytics. Azure OpenAI RequestResponse logs (in allLogs) carry request metadata, not prompts."
  type        = list(string)
  default     = ["allLogs"]
  nullable    = false

  validation {
    condition     = alltrue([for g in var.diagnostic_log_category_groups : contains(["allLogs", "audit"], g)])
    error_message = "diagnostic_log_category_groups may hold allLogs and audit."
  }
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}
