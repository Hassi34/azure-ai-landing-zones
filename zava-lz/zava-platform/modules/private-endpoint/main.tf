# Private endpoint (platform ADR-0039, ADR-0073, ADR-0088).
#
# Default: no private DNS zone group. In landing zones the zone group is written by Azure Policy
# (DeployIfNotExists), so Terraform must ignore it or it would remove the policy's work on every apply.
# Platform resources outside the policy scope (e.g. the hub AMPLS) pass `private_dns_zone_ids` and get a
# zone group managed here instead.

terraform {
  required_version = "~> 1.14"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 4.81.0, < 5.0.0"
    }
  }
}

variable "name" {
  type        = string
  description = "Private endpoint name, e.g. pep-ampls-hub-eus2-001."
  nullable    = false
}

variable "location" {
  type        = string
  description = "Region of the private endpoint (the subnet's region)."
  nullable    = false
}

variable "resource_group_name" {
  type        = string
  description = "Resource group of the private endpoint."
  nullable    = false
}

variable "subnet_id" {
  type        = string
  description = "Subnet the private endpoint's NIC is placed in."
  nullable    = false
}

variable "private_connection_resource_id" {
  type        = string
  description = "Resource ID of the service the endpoint connects to."
  nullable    = false
}

variable "subresource_names" {
  type        = list(string)
  description = "Group IDs (sub-resources), e.g. [\"blob\"], [\"azuremonitor\"], [\"account\"]."
  nullable    = false

  validation {
    condition     = length(var.subresource_names) >= 1
    error_message = "At least one sub-resource (group ID) is required."
  }
}

variable "private_dns_zone_ids" {
  type        = list(string)
  description = "Zones for a Terraform-managed zone group. Empty (default) = DNS is written by Azure Policy and ignored here."
  default     = []
  nullable    = false
}

variable "private_dns_zone_group_name" {
  type        = string
  description = "Name of the Terraform-managed zone group (same name the ALZ policies use)."
  default     = "deployedByPolicy"
}

variable "custom_network_interface_name" {
  type        = string
  description = "NIC name; defaults to <name>-nic."
  default     = null
}

variable "tags" {
  type        = map(string)
  description = "Tags (use ../tags)."
  default     = {}
}

locals {
  nic_name    = coalesce(var.custom_network_interface_name, "${var.name}-nic")
  policy_dns  = length(var.private_dns_zone_ids) == 0
  connection  = "${var.name}-connection"
  endpoint_id = local.policy_dns ? azurerm_private_endpoint.policy_dns[0].id : azurerm_private_endpoint.managed_dns[0].id
}

# DNS from policy: the zone group is created by DeployIfNotExists and must not be touched here.
resource "azurerm_private_endpoint" "policy_dns" {
  count = local.policy_dns ? 1 : 0

  name                          = var.name
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = var.subnet_id
  custom_network_interface_name = local.nic_name
  tags                          = var.tags

  private_service_connection {
    name                           = local.connection
    private_connection_resource_id = var.private_connection_resource_id
    subresource_names              = var.subresource_names
    is_manual_connection           = false
  }

  lifecycle {
    ignore_changes = [private_dns_zone_group, tags]
  }
}

# DNS managed here (platform-owned endpoints outside the DNS policy scope).
resource "azurerm_private_endpoint" "managed_dns" {
  count = local.policy_dns ? 0 : 1

  name                          = var.name
  location                      = var.location
  resource_group_name           = var.resource_group_name
  subnet_id                     = var.subnet_id
  custom_network_interface_name = local.nic_name
  tags                          = var.tags

  private_service_connection {
    name                           = local.connection
    private_connection_resource_id = var.private_connection_resource_id
    subresource_names              = var.subresource_names
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = var.private_dns_zone_group_name
    private_dns_zone_ids = var.private_dns_zone_ids
  }
}

output "resource_id" {
  description = "Private endpoint resource ID."
  value       = local.endpoint_id
}

output "name" {
  description = "Private endpoint name."
  value       = var.name
}

output "dns_managed_by_policy" {
  description = "True when the zone group is left to Azure Policy."
  value       = local.policy_dns
}
