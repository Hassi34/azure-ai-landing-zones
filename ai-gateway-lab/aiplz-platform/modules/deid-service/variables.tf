variable "name" {
  description = "Name of the de-identification service (modules/naming: platform.deid_service)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-zA-Z0-9-]{3,24}$", var.name))
    error_message = "name must be 3-24 letters, digits or hyphens (the ARM rule of deidServices)."
  }
}

variable "resource_group_name" {
  description = "The AI services resource group (created by bootstrap): the service and its private endpoint."
  type        = string
  nullable    = false
}

variable "resource_group_id" {
  description = "Resource ID of that resource group (the azapi parent of the service)."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+$", var.resource_group_id))
    error_message = "resource_group_id must be the resource ID of a resource group."
  }
}

variable "location" {
  description = "Azure region of the service and its private endpoint."
  type        = string
  nullable    = false
}

variable "private_endpoint" {
  description = "The service's private endpoint in the hub's snet-pe and the ASG nsg-pe rule 120 targets (asg-aiplz-deid-pe-<env>-eus2)."
  type = object({
    name                          = string
    subnet_id                     = string
    application_security_group_id = string
  })
  nullable = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.Network/applicationSecurityGroups/[^/]+$", var.private_endpoint.application_security_group_id))
    error_message = "application_security_group_id must be the resource ID of an application security group."
  }
}

variable "private_dns_zone_resource_group_name" {
  description = "The network resource group, where the environment's other privatelink.* zones are (ADR-014)."
  type        = string
  nullable    = false
}

variable "hub_virtual_network_id" {
  description = "Resource ID of the hub VNet: the only VNet linked to the service's zone."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.Network/virtualNetworks/[^/]+$", var.hub_virtual_network_id))
    error_message = "hub_virtual_network_id must be the resource ID of a VNet."
  }
}

variable "hub_dns_link_name" {
  description = "Name of the zone's link to the hub (modules/naming: platform.hub_dns_link, the name every hub link uses)."
  type        = string
  nullable    = false
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}
