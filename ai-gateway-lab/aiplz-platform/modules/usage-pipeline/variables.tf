variable "names" {
  description = "Names of the pipeline's resources (modules/naming: platform.usage_pipeline)."
  type = object({
    event_hubs_namespace     = string
    event_hub                = string
    consumer_group           = string
    private_endpoint         = string
    identity                 = string
    storage_account          = string
    deployment_container     = string
    service_plan             = string
    function_app             = string
    data_collection_endpoint = string
    data_collection_rule     = string
    table                    = string
    stream                   = string
  })
  nullable = false

  validation {
    condition     = can(regex("^[a-zA-Z][a-zA-Z0-9-]{4,48}[a-zA-Z0-9]$", var.names.event_hubs_namespace))
    error_message = "names.event_hubs_namespace must be 6-50 letters, digits or hyphens, starting with a letter and ending with a letter or digit."
  }

  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.names.storage_account))
    error_message = "names.storage_account must be 3-24 lowercase letters or digits."
  }

  validation {
    condition     = endswith(var.names.table, "_CL") && var.names.stream == "Custom-${trimsuffix(var.names.table, "_CL")}"
    error_message = "names.table must be a custom table (<name>_CL) and names.stream Custom-<name>."
  }
}

variable "resource_group_name" {
  description = "The monitoring resource group (created by bootstrap), next to the workspace the ledger lives in."
  type        = string
  nullable    = false
}

variable "location" {
  description = "Azure region (the workspace's: the DCE and DCR must be in its region)."
  type        = string
  nullable    = false
}

variable "log_analytics_workspace_id" {
  description = "The central workspace (log-aiplz-<env>-eus2): AiplzUsage_CL is created in it."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.OperationalInsights/workspaces/[^/]+$", var.log_analytics_workspace_id))
    error_message = "log_analytics_workspace_id must be the resource ID of a Log Analytics workspace."
  }
}

variable "application_insights" {
  description = "The platform App Insights (local auth off): the function's own telemetry, sent with its identity."
  type = object({
    id                = string
    connection_string = string
  })
  sensitive = true
  nullable  = false
}

variable "private_endpoint" {
  description = "The namespace's private endpoint in the hub's snet-pe, its zone (privatelink.servicebus.windows.net) and the ASG nsg-pe rules 130-140 target."
  type = object({
    subnet_id                     = string
    private_dns_zone_id           = string
    application_security_group_id = string
  })
  nullable = false

  validation {
    condition     = endswith(lower(var.private_endpoint.private_dns_zone_id), "/providers/microsoft.network/privatednszones/privatelink.servicebus.windows.net")
    error_message = "private_endpoint.private_dns_zone_id must be the privatelink.servicebus.windows.net zone."
  }

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.Network/applicationSecurityGroups/[^/]+$", var.private_endpoint.application_security_group_id))
    error_message = "private_endpoint.application_security_group_id must be the resource ID of an application security group."
  }
}

variable "functions_subnet_id" {
  description = "snet-func (delegated Microsoft.App/environments): the function's VNet integration; its storage account admits only this subnet."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.Network/virtualNetworks/[^/]+/subnets/[^/]+$", var.functions_subnet_id))
    error_message = "functions_subnet_id must be a subnet resource ID."
  }
}

variable "partition_count" {
  description = "Partitions of the event hub (2 in the lab: the function reads with at most as many instances). Cannot change on Standard."
  type        = number
  default     = 2
  nullable    = false

  validation {
    condition     = var.partition_count >= 1 && var.partition_count <= 32 && floor(var.partition_count) == var.partition_count
    error_message = "partition_count must be a whole number from 1 to 32 (Standard)."
  }
}

variable "event_retention_days" {
  description = "How long the event hub keeps events the function has not read yet (Standard: 1-7 days, included in the price)."
  type        = number
  default     = 7
  nullable    = false

  validation {
    condition     = var.event_retention_days >= 1 && var.event_retention_days <= 7 && floor(var.event_retention_days) == var.event_retention_days
    error_message = "event_retention_days must be a whole number from 1 to 7 (Event Hubs Standard)."
  }
}

variable "table_retention_days" {
  description = "Retention of AiplzUsage_CL (interactive, the whole period): 365 for a year of department charging."
  type        = number
  default     = 365
  nullable    = false

  validation {
    condition     = var.table_retention_days >= 30 && var.table_retention_days <= 730 && floor(var.table_retention_days) == var.table_retention_days
    error_message = "table_retention_days must be a whole number from 30 to 730."
  }
}

variable "tags" {
  description = "Tags for every taggable resource."
  type        = map(string)
  default     = {}
  nullable    = false
}
