variable "name" {
  description = "Name of the hub VNet (modules/naming: platform.hub_virtual_network)."
  type        = string
  nullable    = false
}

variable "resource_group_name" {
  description = "Existing network resource group (created by bootstrap)."
  type        = string
  nullable    = false
}

variable "location" {
  description = "Azure region."
  type        = string
  nullable    = false
}

variable "address_space" {
  description = "Address space of the hub VNet, for example 10.60.0.0/22 (ADR-019)."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.address_space, 0)) && cidrhost(var.address_space, 0) == split("/", var.address_space)[0] && try(tonumber(split("/", var.address_space)[1]) <= 24, false)
    error_message = "address_space must be a /24 or larger, given by its network address."
  }
}

variable "app_address_range" {
  description = "The environment's whole block (10.60.0.0/20 dev, 10.60.16.0/20 prod): source of nsg-pe rule 100, so every app VNet of the environment may reach the gateway's private endpoint."
  type        = string
  nullable    = false

  validation {
    condition     = can(cidrhost(var.app_address_range, 0)) && cidrhost(var.app_address_range, 0) == split("/", var.app_address_range)[0]
    error_message = "app_address_range must be a CIDR given by its network address."
  }
}

variable "subnets" {
  description = <<-EOT
    The hub subnets:
      apim_outbound      APIM Standard v2 outbound VNet integration (delegated Microsoft.Web/serverFarms; Microsoft: /27 minimum, /24 recommended).
      private_endpoints  the gateway's inbound private endpoint and Foundry's private endpoint.
      functions          optional (usage pipeline, ADR-051): the usage ledger function's Flex Consumption VNet integration
                         (delegated Microsoft.App/environments, /27 or larger, no private endpoints). null = none.
  EOT
  type = object({
    apim_outbound     = object({ name = string, address_prefix = string })
    private_endpoints = object({ name = string, address_prefix = string })
    functions         = optional(object({ name = string, address_prefix = string }))
  })
  nullable = false

  validation {
    condition = alltrue([for s in values(var.subnets) : s == null || (
      can(cidrhost(s.address_prefix, 0)) &&
      try(cidrhost("${split("/", s.address_prefix)[0]}/${split("/", var.address_space)[1]}", 0) == cidrhost(var.address_space, 0), false) &&
      try(tonumber(split("/", s.address_prefix)[1]) >= tonumber(split("/", var.address_space)[1]), false)
    )])
    error_message = "Every subnet must lie inside address_space."
  }

  validation {
    condition     = try(tonumber(split("/", var.subnets.apim_outbound.address_prefix)[1]) <= 27, false)
    error_message = "subnets.apim_outbound must be a /27 or larger (Microsoft's minimum for v2 VNet integration)."
  }

  validation {
    condition     = var.subnets.functions == null || try(tonumber(split("/", var.subnets.functions.address_prefix)[1]) <= 27, false)
    error_message = "subnets.functions must be a /27 or larger (Flex Consumption VNet integration)."
  }

  validation {
    # Pairwise: the smaller network of two never lies inside the larger one.
    condition = alltrue(flatten([for i, ka in keys(var.subnets) : [for j, kb in keys(var.subnets) : j <= i || var.subnets[ka] == null || var.subnets[kb] == null || try(!(
      (tonumber(split("/", var.subnets[ka].address_prefix)[1]) >= tonumber(split("/", var.subnets[kb].address_prefix)[1]) &&
      cidrhost("${split("/", var.subnets[ka].address_prefix)[0]}/${split("/", var.subnets[kb].address_prefix)[1]}", 0) == cidrhost(var.subnets[kb].address_prefix, 0)) ||
      (tonumber(split("/", var.subnets[kb].address_prefix)[1]) >= tonumber(split("/", var.subnets[ka].address_prefix)[1]) &&
      cidrhost("${split("/", var.subnets[kb].address_prefix)[0]}/${split("/", var.subnets[ka].address_prefix)[1]}", 0) == cidrhost(var.subnets[ka].address_prefix, 0))
    ), false)]]))
    error_message = "The subnets must not overlap (the integration subnets are dedicated to one APIM instance and one function app)."
  }
}

variable "network_security_group_names" {
  description = "NSG names (modules/naming: platform.network_security_groups). functions is used only with subnets.functions."
  type        = object({ apim_outbound = string, private_endpoints = string, functions = optional(string) })
  nullable    = false

  validation {
    condition     = var.network_security_group_names.functions != null || var.subnets.functions == null
    error_message = "subnets.functions needs network_security_group_names.functions."
  }
}

variable "application_security_group_names" {
  description = "ASG names (modules/naming: platform.application_security_groups). The gateway stack joins the APIM private endpoint to the first, ai-services the Foundry private endpoint to the second and, when the optional de-identification service is on (ADR-048), its private endpoint to deid_private_endpoint; the monitoring stack joins the usage pipeline's Event Hubs private endpoint to eventhub_private_endpoint (ADR-051). null: no ASG and no rule."
  type        = object({ apim_private_endpoint = string, foundry_private_endpoint = string, deid_private_endpoint = optional(string), eventhub_private_endpoint = optional(string) })
  nullable    = false

  validation {
    condition     = (var.application_security_group_names.eventhub_private_endpoint == null) == (var.subnets.functions == null)
    error_message = "The usage pipeline needs both subnets.functions and application_security_group_names.eventhub_private_endpoint, or neither."
  }
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}
