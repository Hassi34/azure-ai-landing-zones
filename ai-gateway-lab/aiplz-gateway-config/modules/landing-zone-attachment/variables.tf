variable "landing_zone" {
  description = "The landing zone's workload code (onboarding/<env>/landing-zones/<landing_zone>.yaml, aiplz-platform modules/naming workload code): names the peerings and the DNS link."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,5}$", var.landing_zone))
    error_message = "landing_zone must be a workload code: 2-6 lowercase letters or digits, starting with a letter."
  }
}

variable "hub_virtual_network" {
  description = "The environment's AI hub VNet (aiplz-platform network stack): ID, name, resource group and address space."
  type = object({
    id                  = string
    name                = string
    resource_group_name = string
    address_space       = optional(list(string), [])
  })
  nullable = false
}

variable "landing_zone_virtual_network" {
  description = "The landing zone's VNet (the landing-zone file's network.vnet_id) and its address space; its name and resource group are read from the ID."
  type = object({
    id            = string
    address_space = optional(list(string), [])
  })
  nullable = false

  validation {
    condition     = can(regex("^/subscriptions/[0-9a-fA-F-]{36}/resourceGroups/[^/]+/providers/Microsoft\\.Network/virtualNetworks/[^/]+$", var.landing_zone_virtual_network.id))
    error_message = "landing_zone_virtual_network.id must be the ARM ID of a virtual network."
  }
}

variable "private_dns_zone_id" {
  description = "Resource ID of the environment's privatelink.azure-api.net zone (hub network resource group)."
  type        = string
  nullable    = false

  validation {
    condition     = endswith(lower(var.private_dns_zone_id), "/providers/microsoft.network/privatednszones/privatelink.azure-api.net")
    error_message = "private_dns_zone_id must be the ID of a privatelink.azure-api.net zone."
  }
}

variable "key_vault" {
  description = "The landing zone's Key Vault (aiplz-platform modules/agent-landing-zone, ADR-053): its name, the IP of its private endpoint in the landing zone's snet-pe, and the ID of the environment's privatelink.vaultcore.azure.net zone (hub network resource group)."
  type = object({
    name                = string
    private_ip_address  = string
    private_dns_zone_id = string
  })
  nullable = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{2,23}$", var.key_vault.name))
    error_message = "key_vault.name must be a landing zone Key Vault name (kvagent<code><env><suffix>, 3-24 lowercase letters or digits)."
  }
  validation {
    condition     = can(cidrhost("${var.key_vault.private_ip_address}/32", 0))
    error_message = "key_vault.private_ip_address must be an IPv4 address."
  }
  validation {
    condition     = can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.Network/privateDnsZones/privatelink\\.vaultcore\\.azure\\.net$", var.key_vault.private_dns_zone_id))
    error_message = "key_vault.private_dns_zone_id must be the ID of a privatelink.vaultcore.azure.net zone."
  }
}

variable "tags" {
  description = "Tags of the taggable resources (the DNS zone links and the Key Vault record)."
  type        = map(string)
  default     = {}
  nullable    = false
}
