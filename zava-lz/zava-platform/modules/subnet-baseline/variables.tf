variable "name" {
  type        = string
  description = "Subnet name, e.g. snet-aigw-dev-eus2-001-apim (platform ADR-0020)."
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,78}[A-Za-z0-9_]$", var.name))
    error_message = "name must be 2-80 characters: letters, digits, '.', '-', '_'; start with a letter or digit."
  }
}

variable "virtual_network_id" {
  type        = string
  description = "Resource ID of the virtual network, usually the spoke created by subscription vending (platform ADR-0055)."
  nullable    = false

  validation {
    condition     = can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft.Network/virtualNetworks/[^/]+$", var.virtual_network_id))
    error_message = "virtual_network_id must be a virtual network resource ID."
  }
}

variable "address_prefix" {
  type        = string
  description = "Subnet range inside the VNet, e.g. 10.100.64.0/24 (standard sizes: platform ADR-0082)."
  nullable    = false

  validation {
    condition     = can(cidrhost(var.address_prefix, 0)) && can(regex("^[0-9.]+/[0-9]+$", var.address_prefix))
    error_message = "address_prefix must be an IPv4 CIDR."
  }
}

variable "location" {
  type        = string
  description = "Region of the network security group; must match the VNet."
  nullable    = false
}

variable "network_security_group" {
  type = object({
    name              = optional(string)
    resource_group_id = optional(string)
    security_rules = optional(map(object({
      name                                       = string
      priority                                   = number
      direction                                  = string
      access                                     = string
      protocol                                   = string
      description                                = optional(string)
      source_address_prefix                      = optional(string)
      source_address_prefixes                    = optional(set(string))
      source_application_security_group_ids      = optional(set(string))
      source_port_range                          = optional(string)
      source_port_ranges                         = optional(set(string))
      destination_address_prefix                 = optional(string)
      destination_address_prefixes               = optional(set(string))
      destination_application_security_group_ids = optional(set(string))
      destination_port_range                     = optional(string)
      destination_port_ranges                    = optional(set(string))
    })), {})
  })
  description = <<-EOT
    Network security group created for this subnet (every subnet gets one).
    - `name`: defaults to the subnet name with `snet-` replaced by `nsg-` (or `nsg-<name>`).
    - `resource_group_id`: defaults to the VNet's resource group. Landing zones whose apply identity only
      holds Network Contributor on the vended VNet pass one of their own resource groups.
    - `security_rules`: AVM network security group rule objects; Azure's default rules apply otherwise.
  EOT
  default     = {}
  nullable    = false

  validation {
    condition = alltrue([
      for r in values(var.network_security_group.security_rules) :
      r.priority >= 100 && r.priority <= 4096 && contains(["Inbound", "Outbound"], r.direction) && contains(["Allow", "Deny"], r.access)
    ])
    error_message = "Rules need priority 100-4096, direction Inbound/Outbound and access Allow/Deny."
  }
}

variable "route_table_id" {
  type        = string
  description = "Route table to associate, normally the vended route table that sends 0.0.0.0/0 to the hub firewall (platform ADR-0037, ADR-0055). Null for no association."
  default     = null

  validation {
    condition     = var.route_table_id == null || can(regex("(?i)^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft.Network/routeTables/[^/]+$", coalesce(var.route_table_id, "x")))
    error_message = "route_table_id must be a route table resource ID."
  }
}

variable "delegation" {
  type        = string
  description = "Service delegation, e.g. Microsoft.App/environments or Microsoft.Web/serverFarms. Null for none."
  default     = null
}

variable "service_endpoints" {
  type        = set(string)
  description = "Service endpoints on the subnet (prefer private endpoints)."
  default     = null
}

variable "private_endpoint_network_policies" {
  type        = string
  description = "Whether NSGs and route tables apply to private endpoints in the subnet. Enabled keeps traffic to private endpoints inspectable."
  default     = "Enabled"
  nullable    = false

  validation {
    condition     = contains(["Enabled", "Disabled", "NetworkSecurityGroupEnabled", "RouteTableEnabled"], var.private_endpoint_network_policies)
    error_message = "private_endpoint_network_policies must be Enabled, Disabled, NetworkSecurityGroupEnabled or RouteTableEnabled."
  }
}

variable "default_outbound_access_enabled" {
  type        = bool
  description = "Azure default outbound internet access. Off: spokes leave through the hub firewall (platform ADR-0037)."
  default     = false
  nullable    = false
}

variable "tags" {
  type        = map(string)
  description = "Tags for the network security group (use the tags module)."
  default     = null
}

variable "enable_telemetry" {
  type        = bool
  description = "Azure Verified Modules usage telemetry (sent to Microsoft)."
  default     = true
  nullable    = false
}
