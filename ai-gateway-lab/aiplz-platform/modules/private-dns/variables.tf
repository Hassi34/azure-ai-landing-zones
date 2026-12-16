variable "resource_group_name" {
  description = "Existing resource group that holds the zones (the environment's network resource group, ADR-014)."
  type        = string
  nullable    = false
}

variable "zones" {
  description = "Zone key => private DNS zone name (modules/naming: private_dns_zones)."
  type        = map(string)
  nullable    = false

  validation {
    condition     = length(var.zones) > 0 && alltrue([for z in values(var.zones) : can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,}$", z))])
    error_message = "zones must hold at least one lowercase DNS zone name."
  }
}

variable "virtual_network_links" {
  description = <<-EOT
    Link key => VNet link. zone_keys limits the link to some zones (null = every zone). Link names need be unique only
    within a zone, so one name (for example link-vnet-aiplz-hub-dev) is used in every zone it links.
  EOT
  type = map(object({
    name               = string
    virtual_network_id = string
    zone_keys          = optional(list(string))
  }))
  default  = {}
  nullable = false

  validation {
    condition     = alltrue([for l in values(var.virtual_network_links) : can(regex("(?i)^/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.Network/virtualNetworks/[^/]+$", l.virtual_network_id))])
    error_message = "virtual_network_id must be the resource ID of a VNet."
  }

  validation {
    condition     = alltrue([for l in values(var.virtual_network_links) : l.zone_keys == null || alltrue([for k in coalesce(l.zone_keys, []) : contains(keys(var.zones), k)])])
    error_message = "zone_keys must name keys of zones."
  }
}

variable "tags" {
  description = "Tags for the zones and links."
  type        = map(string)
  default     = {}
  nullable    = false
}
